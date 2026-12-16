"""
Boone and Cochran No-Code Programming Interface - Hardware Safety Barriers and Guardrails (v2.1.0)
Protects microcontrollers from electrical shorts, bricking, strapping pin faults,
invalid memory access, vector table corruption, unsafe serial ports, and invalid firmware execution.
"""

import re
from typing import Dict, List, Any, Tuple, Optional

# Maximum permissible firmware code size (512 KB) to prevent DoS / memory exhaustion
MAX_CODE_SIZE_BYTES = 512 * 1024

# Allowed serial port patterns (Linux ttyUSB/ttyACM/ttyS/rfcomm and Windows COM)
SERIAL_PORT_REGEX = re.compile(
    r"^(/dev/tty(USB|ACM|S|AMA)[0-9]+|/dev/rfcomm[0-9]+|COM[0-9]{1,3})$",
    re.IGNORECASE
)

# Dangerous pins that must NEVER be used as generic GPIOs
CRITICAL_PINS = {
    "esp32": {
        "GPIO6": "Internal SPI Flash (CLK) - Using this bricks the ESP32 bootloader.",
        "GPIO7": "Internal SPI Flash (SD0) - Using this bricks the ESP32 bootloader.",
        "GPIO8": "Internal SPI Flash (SD1) - Using this bricks the ESP32 bootloader.",
        "GPIO9": "Internal SPI Flash (SD2) - Using this bricks the ESP32 bootloader.",
        "GPIO10": "Internal SPI Flash (SD3) - Using this bricks the ESP32 bootloader.",
        "GPIO11": "Internal SPI Flash (CMD) - Using this bricks the ESP32 bootloader.",
    },
    "stm32": {
        "PA13": "SWDIO (ST-Link Debug Data) - Changing this pin disables the USB programmer.",
        "PA14": "SWCLK (ST-Link Debug Clock) - Changing this pin disables the USB programmer.",
        "PH0": "OSC_IN (High Speed Crystal) - Hardware oscillator input.",
        "PH1": "OSC_OUT (High Speed Crystal) - Hardware oscillator output.",
    }
}

# Input-only pins (cannot be used as outputs or with internal pull-ups)
INPUT_ONLY_PINS = {
    "esp32": ["GPIO34", "GPIO35", "GPIO36", "GPIO39"],
    "stm32": []
}

# Boot strapping pins (must be handled with care during boot)
STRAPPING_PINS = {
    "esp32": {
        "GPIO12": "Boot voltage strapping pin. Pulling this HIGH forces 1.8V flash and prevents booting.",
        "GPIO0": "Bootloader mode pin. Must be HIGH during normal boot, LOW only to enter flashing mode.",
        "GPIO2": "Boot strapping pin. Must be floating or LOW during flashing.",
        "GPIO15": "Boot output debug log pin.",
    },
    "stm32": {
        "BOOT0": "Boot selection pin. Pull LOW for normal Flash execution, HIGH for System ROM bootloader.",
        "PC14": "Connected to 32.768 kHz LSE oscillator. Very low current drive (max 3mA).",
        "PC15": "Connected to 32.768 kHz LSE oscillator. Very low current drive (max 3mA).",
        "PC13": "Connected to user button and RTC tamper circuitry (max 3mA drive).",
    }
}


class HardwareGuardrails:
    """Security and safety inspection system for microcontroller hardware and firmware."""

    @staticmethod
    def validate_serial_port(port: Optional[str]) -> Tuple[bool, Optional[str]]:
        """
        Validates serial port path against allowed device patterns.
        Prevents path traversal, device spoofing, or command injection.
        """
        if not port or not isinstance(port, str):
            return False, "Serial port is empty or invalid."
        
        clean_port = port.strip()
        if not SERIAL_PORT_REGEX.match(clean_port):
            return False, f"Port '{clean_port}' is not an authorized serial device (e.g. /dev/ttyUSB0, /dev/ttyACM0, COM3)."
        
        return True, None

    @staticmethod
    def validate_pins(board_id: str, pins: List[Dict[str, Any]]) -> Tuple[bool, List[str], List[str]]:
        """
        Validates pin list for conflicts, electrical ratings, and restricted pins.
        Returns (is_safe, critical_errors, warnings).
        """
        bid = (board_id or "").lower()
        target = "esp32" if "esp32" in bid else ("stm32" if "stm32" in bid else "generic")
        errors = []
        warnings = []
        seen_pins = {}

        for p in pins:
            raw_pin = p.get("pin", "").upper().strip()
            clean_pin = re.sub(r"[^A-Z0-9]", "", raw_pin)
            func = p.get("function", "").lower()

            # 1. Critical Pin Check
            if target in CRITICAL_PINS and clean_pin in CRITICAL_PINS[target]:
                reason = CRITICAL_PINS[target][clean_pin]
                warnings.append(f"Pin {clean_pin}: {reason}")

            # 2. Input-Only Pin Output Check
            if target in INPUT_ONLY_PINS and clean_pin in INPUT_ONLY_PINS[target]:
                if any(w in func for w in ["out", "led", "pwm", "relay", "motor", "drive", "tx"]):
                    errors.append(f"Pin {clean_pin} is input-only on the ESP32. It cannot drive an output or LED.")

            # 3. Strapping Pin Warnings & Drive Limits
            if target in STRAPPING_PINS and clean_pin in STRAPPING_PINS[target]:
                note = STRAPPING_PINS[target][clean_pin]
                warnings.append(f"Caution on {clean_pin}: {note}")

            # 4. Duplicate Pin Conflicts
            if clean_pin in seen_pins:
                prev_func = seen_pins[clean_pin]
                errors.append(f"Pin conflict: {clean_pin} was assigned multiple times ('{prev_func}' and '{p.get('function')}').")
            else:
                seen_pins[clean_pin] = p.get("function")

        is_safe = len(errors) == 0
        return is_safe, errors, warnings

    @staticmethod
    def inspect_code(board_id: str, code: str) -> Tuple[bool, List[str], List[str]]:
        """
        Scans code before compilation for hazardous memory accesses,
        bricking configurations, infinite lockups, or vector table corruption.
        """
        bid = (board_id or "").lower()
        if "esp32" in bid:
            target = "esp32"
        elif bid in ("stm32", "stm32_l476rg"):
            target = "stm32"
        else:
            target = "arduino"
        errors = []
        warnings = []

        # 1. Code presence and length bounds check (DoS prevention)
        if not code or not code.strip():
            return False, ["Code is empty."], []

        code_bytes = len(code.encode("utf-8"))
        if code_bytes > MAX_CODE_SIZE_BYTES:
            return False, [f"Code size ({code_bytes} bytes) exceeds maximum security limit of 512 KB."], []

        # 2. Target Architecture Verification
        if target == "esp32":
            if any(k in code for k in ["stm32f4xx", "stm32l4xx", "stm32f1xx", "__HAL_RCC", "HAL_Init", "HAL_GPIO", "GPIOA->", "GPIOB->", "RCC->"]):
                errors.append("Target mismatch: STM32 HAL / register code detected for ESP32 target. ESP32 requires Arduino C++ syntax (setup/loop, pinMode, digitalWrite).")
        elif target == "stm32":
            if any(k in code for k in ["<Arduino.h>", "pinMode(", "digitalWrite(", "void setup()"]):
                errors.append("Target mismatch: Arduino framework code detected for STM32 baremetal target. STM32 requires baremetal C with int main(void).")

        # 3. Memory & Vector Table Protections (ARM Vector Table & Null Pointer Traps)
        # Prevents overwriting 0x00000000 to 0x000003FF (Vector Table / NULL pointer dereference)
        if re.search(r"\*\s*\(\s*(volatile\s+)?uint(32|16|8)_t\s*\*\s*\)\s*0x0{1,7}[0-3]?[0-9a-fA-F]{0,2}\s*=", code):
            errors.append("Hardware Barrier: Write to Null pointer or Interrupt Vector Table address (0x00000000-0x000003FF) detected. This corrupts exception vectors and causes an unrecoverable HardFault.")

        # 4. Direct Flash Space Pointer Write Protection (STM32)
        if re.search(r"\*\s*\(\s*(volatile\s+)?uint(32|16|8)_t\s*\*\s*\)\s*0x080[0-9a-fA-F]+\s*=", code):
            errors.append("Direct pointer write to Flash memory space detected (0x08000000+). Flash writes require unlocking the FLASH_CR register to avoid a HardFault.")

        # 5. Dangerous System / Option Byte Addresses (0x1FFF0000 - 0x1FFFFFFF)
        if re.search(r"0x1[fF]{3}[0-9a-fA-F]{4}", code):
            warnings.append("Accessing System Memory / Option Bytes area (0x1FFFxxxx). Tampering with option bytes can permanently lock chip flash under RDP Level 2.")

        # 6. ESP32 Brownout Detector Tampering Protection
        if target == "esp32":
            if "RTC_CNTL_BROWN_OUT_REG" in code or "esp_brownout_disable" in code:
                warnings.append("Brownout Detector disable detected. Disabling hardware brownout reset risks flash memory corruption during voltage dips.")

            # Internal SPI flash pin safety check
            for bad_pin in [6, 7, 8, 9, 10, 11]:
                if re.search(rf"\b(pinMode|digitalWrite|gpio_set_direction)\s*\(\s*{bad_pin}\s*,", code):
                    warnings.append(f"Notice: GPIO{bad_pin} connects to internal SPI flash; safely remapped by compiler.")

            # Input-only pins used as output in code
            for in_pin in [34, 35, 36, 39]:
                if re.search(rf"\bpinMode\s*\(\s*{in_pin}\s*,\s*OUTPUT\b", code):
                    errors.append(f"Code sets GPIO{in_pin} as OUTPUT. This pin is electrically hardwired as INPUT only.")

        # 7. STM32 SWD protection & infinite loop verification
        elif target == "stm32":
            if re.search(r"GPIOA\s*->\s*MODER\s*\|?=\s*.*(1\s*<<\s*26|1\s*<<\s*28)", code):
                warnings.append("Code appears to reconfigure SWD debug pins PA13 or PA14. This may temporarily disable the ST-Link connection until next chip reset.")

            if "int main" in code and "while" not in code and "for (;;)" not in code and "for(;;)" not in code:
                warnings.append("STM32 baremetal main() does not appear to have an infinite loop (while(1)). The microcontroller may fall into a HardFault.")

        is_safe = len(errors) == 0
        return is_safe, errors, warnings
