"""
Automatic hardware detection for connected STM32 and ESP32 boards.
Scans USB devices, serial ports, and ST-Link probes.
"""

import glob
import os
import shutil
import subprocess
import threading
import time
from typing import Optional, Dict, Any, Callable

try:
    import serial.tools.list_ports
except ImportError:
    serial = None


class BoardDetector:
    def __init__(self, on_change_callback: Optional[Callable[[Dict[str, Any]], None]] = None):
        self.on_change = on_change_callback
        self.current_state: Dict[str, Any] = {
            "connected": False,
            "board_type": None,
            "board_name": "No board detected",
            "port": None,
            "details": "Plug in your STM32 or ESP32 with a USB cable.",
        }
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def scan_once(self) -> Dict[str, Any]:
        """Performs a thorough scan of all connected hardware."""
        # 1. Check for ST-Link / STM32 via USB and STLink CLI
        stlink_info = self._check_stlink()
        if stlink_info:
            return stlink_info

        # 2. Check serial ports for ESP32 and USB-Serial bridges
        serial_info = self._check_serial_ports()
        if serial_info:
            return serial_info

        # 3. Check /dev/ttyACM* and /dev/ttyUSB* fallback
        fallback_info = self._check_device_nodes()
        if fallback_info:
            return fallback_info

        return {
            "connected": False,
            "board_type": None,
            "board_name": "No board found",
            "port": None,
            "details": "Plug in your board USB cable to connect.",
        }

    def _check_stlink(self) -> Optional[Dict[str, Any]]:
        # Fast check: look for ST-Link USB vendor ID 0483
        try:
            lsusb_out = subprocess.check_output(["lsusb"], text=True, stderr=subprocess.DEVNULL)
            if "0483:" in lsusb_out:
                # Find matching ttyACM port
                acm_ports = glob.glob("/dev/ttyACM*")
                port = acm_ports[0] if acm_ports else "/dev/ttyACM0"
                return {
                    "connected": True,
                    "board_type": "stm32_l476rg",
                    "board_name": "STM32 Nucleo-L476RG",
                    "port": port,
                    "details": f"Connected through ST-Link on {port}.",
                }
        except Exception:
            pass

        # Try STM32_Programmer_CLI fast probe
        stm32_cli = shutil.which("STM32_Programmer_CLI")
        if stm32_cli and os.path.exists(stm32_cli):
            try:
                res = subprocess.run([stm32_cli, "-l", "STLINK"], capture_output=True, text=True, timeout=2)
                if ("ST-LINK Probe" in res.stdout or "ST-Link Probe" in res.stdout) and "No ST-Link detected" not in res.stdout:
                    acm_ports = glob.glob("/dev/ttyACM*")
                    port = acm_ports[0] if acm_ports else "SWD"
                    return {
                        "connected": True,
                        "board_type": "stm32_l476rg",
                        "board_name": "STM32 Nucleo-L476RG",
                        "port": port,
                        "details": f"Connected through ST-Link programmer on {port}.",
                    }
            except Exception:
                pass

        return None

    def _check_serial_ports(self) -> Optional[Dict[str, Any]]:
        if not serial:
            return None

        try:
            ports = list(serial.tools.list_ports.comports())
            for p in ports:
                vid = f"{p.vid:04x}".upper() if p.vid else ""
                pid = f"{p.pid:04x}".upper() if p.pid else ""
                desc = (p.description or "").lower()

                # ST-Link
                if vid == "0483":
                    return {
                        "connected": True,
                        "board_type": "stm32_l476rg",
                        "board_name": "STM32 Nucleo-L476RG",
                        "port": p.device,
                        "details": f"Connected on {p.device}.",
                    }

                # Silicon Labs CP210x (Standard ESP32)
                if vid == "10C4" and pid == "EA60":
                    return {
                        "connected": True,
                        "board_type": "esp32_devkit",
                        "board_name": "ESP32 DevKit (CP2102)",
                        "port": p.device,
                        "details": f"Connected on {p.device}.",
                    }

                # WCH CH340 / CH341 (Budget ESP32)
                if vid == "1A86" and pid in ["7523", "55D4", "7522"]:
                    return {
                        "connected": True,
                        "board_type": "esp32_devkit",
                        "board_name": "ESP32 DevKit (CH340)",
                        "port": p.device,
                        "details": f"Connected on {p.device}.",
                    }

                # FTDI USB Serial
                if vid == "0403" and pid == "6001":
                    return {
                        "connected": True,
                        "board_type": "esp32_devkit",
                        "board_name": "ESP32 (FTDI Serial)",
                        "port": p.device,
                        "details": f"Connected on {p.device}.",
                    }

                # Espressif native USB (ESP32-S2/S3/C3)
                if vid == "303A":
                    return {
                        "connected": True,
                        "board_type": "esp32_devkit",
                        "board_name": "ESP32 Native USB",
                        "port": p.device,
                        "details": f"Connected on {p.device}.",
                    }

                if "cp210" in desc or "ch340" in desc or "esp32" in desc:
                    return {
                        "connected": True,
                        "board_type": "esp32_devkit",
                        "board_name": "ESP32 DevKit",
                        "port": p.device,
                        "details": f"Connected on {p.device}.",
                    }
        except Exception:
            pass

        return None

    def scan_for_board(self, board_id: str) -> Dict[str, Any]:
        """Scans specifically for the requested target board."""
        bid = (board_id or "stm32_l476rg").lower().strip()
        if "esp32" in bid:
            serial_info = self._check_serial_ports()
            if serial_info and "esp32" in serial_info.get("board_type", ""):
                return serial_info
            usb_nodes = glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*")
            if usb_nodes:
                return {
                    "connected": True,
                    "board_type": bid,
                    "board_name": "ESP32 DevKit",
                    "port": usb_nodes[0],
                    "details": f"Connected on {usb_nodes[0]}.",
                }
            return {
                "connected": False,
                "board_type": bid,
                "board_name": "ESP32 DevKit V1",
                "port": None,
                "details": "Plug in your ESP32 with a USB cable.",
            }
        elif bid in ("stm32", "stm32_l476rg"):
            stlink_info = self._check_stlink()
            if stlink_info:
                return stlink_info
            serial_info = self._check_serial_ports()
            if serial_info and "stm32" in serial_info.get("board_type", ""):
                return serial_info
            return {
                "connected": False,
                "board_type": "stm32_l476rg",
                "board_name": "STM32 Nucleo-L476RG",
                "port": None,
                "details": "Plug in your STM32 Nucleo with a USB cable.",
            }
        else:
            serial_info = self._check_serial_ports()
            if serial_info and serial_info.get("connected"):
                return {**serial_info, "board_type": bid}
            usb_nodes = glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*")
            if usb_nodes:
                return {
                    "connected": True,
                    "board_type": bid,
                    "board_name": board_id,
                    "port": usb_nodes[0],
                    "details": f"Connected on {usb_nodes[0]}.",
                }
            return {
                "connected": False,
                "board_type": bid,
                "board_name": board_id,
                "port": None,
                "details": f"Plug in your {board_id} with a USB cable.",
            }

    def _check_device_nodes(self) -> Optional[Dict[str, Any]]:
        # Check /dev/ttyUSB*
        usb_nodes = glob.glob("/dev/ttyUSB*")
        if usb_nodes:
            return {
                "connected": True,
                "board_type": "esp32_devkit",
                "board_name": "ESP32 Board",
                "port": usb_nodes[0],
                "details": f"Connected on {usb_nodes[0]}.",
            }

        # Check /dev/ttyACM*
        acm_nodes = glob.glob("/dev/ttyACM*")
        if acm_nodes:
            return {
                "connected": True,
                "board_type": "stm32_l476rg",
                "board_name": "STM32 Board",
                "port": acm_nodes[0],
                "details": f"Connected on {acm_nodes[0]}.",
            }

        return None

    def start_polling(self, interval_seconds: float = 2.0):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._poll_loop, args=(interval_seconds,), daemon=True)
        self._thread.start()

    def stop_polling(self):
        self._running = False

    def _poll_loop(self, interval: float):
        while self._running:
            new_state = self.scan_once()
            if (
                new_state["connected"] != self.current_state["connected"]
                or new_state.get("port") != self.current_state.get("port")
                or new_state.get("board_type") != self.current_state.get("board_type")
            ):
                self.current_state = new_state
                if self.on_change:
                    self.on_change(new_state)
            time.sleep(interval)

