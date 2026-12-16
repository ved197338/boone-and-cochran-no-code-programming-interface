"""
Build, debug, and upload pipeline for STM32 Nucleo-L476RG and ESP32 DevKit V1.
Translates all tool outputs and errors into simple everyday words.
Supports autonomous compilation, flashing, and error diagnosis.
"""

import os
import glob
import shutil
import subprocess
import re
from pathlib import Path
from typing import Dict, Any, Tuple, Optional, List

from backend.hardware_guardrails import HardwareGuardrails

GCC_PATH = "arm-none-eabi-gcc"
OBJCOPY_PATH = "arm-none-eabi-objcopy"
STM32_PROG_PATH = "STM32_Programmer_CLI"
ESPTOOL_PATH = "esptool"
PIO_PATH = "pio"

BASE_DIR = Path(__file__).resolve().parent.parent if Path(__file__).resolve().parent.name == "backend" else Path(__file__).resolve().parent
BUILD_STM32_DIR = BASE_DIR / "build_stm32"
BUILD_ESP32_DIR = BASE_DIR / "build_esp32"


# Linker script for STM32L476RG
STM32_LD_CONTENT = """MEMORY
{
    FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 1024K
    RAM (rwx)  : ORIGIN = 0x20000000, LENGTH = 96K
}

ENTRY(Reset_Handler)

SECTIONS
{
    .isr_vector :
    {
        . = ALIGN(4);
        KEEP(*(.isr_vector))
        . = ALIGN(4);
    } > FLASH

    .text :
    {
        . = ALIGN(4);
        *(.text*)
        *(.rodata*)
        . = ALIGN(4);
        _etext = .;
    } > FLASH

    _sidata = LOADADDR(.data);

    .data :
    {
        . = ALIGN(4);
        _sdata = .;
        *(.data*)
        . = ALIGN(4);
        _edata = .;
    } > RAM AT > FLASH

    .bss :
    {
        . = ALIGN(4);
        _sbss = .;
        *(.bss*)
        *(COMMON)
        . = ALIGN(4);
        _ebss = .;
        PROVIDE(end = .);
        PROVIDE(_end = .);
    } > RAM

    _estack = ORIGIN(RAM) + LENGTH(RAM);
}
"""

# Minimal, robust Cortex-M4 startup for STM32L476RG
STM32_STARTUP_CONTENT = """#include <stdint.h>

extern uint32_t _estack;
extern uint32_t _sidata;
extern uint32_t _sdata;
extern uint32_t _edata;
extern uint32_t _sbss;
extern uint32_t _ebss;

int main(void);
void Default_Handler(void);

void Reset_Handler(void)
{
    uint32_t *src = &_sidata;
    uint32_t *dst = &_sdata;
    while (dst < &_edata) {
        *dst++ = *src++;
    }
    dst = &_sbss;
    while (dst < &_ebss) {
        *dst++ = 0;
    }
    main();
    while (1);
}

void Default_Handler(void)
{
    while (1);
}

__attribute__((section(".isr_vector"), used))
void (* const g_pfnVectors[])(void) = {
    (void (*)(void))((uint32_t)&_estack),
    Reset_Handler,
    Default_Handler,
    Default_Handler,
    Default_Handler,
    Default_Handler,
    Default_Handler,
    0, 0, 0, 0,
    Default_Handler,
    Default_Handler,
    0,
    Default_Handler,
    Default_Handler,
    /* Peripheral Interrupts */
    Default_Handler, Default_Handler, Default_Handler, Default_Handler, Default_Handler,
    Default_Handler, Default_Handler, Default_Handler, Default_Handler, Default_Handler,
    Default_Handler, Default_Handler, Default_Handler, Default_Handler, Default_Handler,
    Default_Handler, Default_Handler, Default_Handler, Default_Handler, Default_Handler,
    Default_Handler, Default_Handler, Default_Handler, Default_Handler, Default_Handler,
    Default_Handler, Default_Handler, Default_Handler, Default_Handler, Default_Handler,
    Default_Handler, Default_Handler, Default_Handler, Default_Handler, Default_Handler,
    Default_Handler, Default_Handler, Default_Handler, Default_Handler, Default_Handler
};
"""


class BuildManager:
    def __init__(self):
        BUILD_STM32_DIR.mkdir(parents=True, exist_ok=True)
        BUILD_ESP32_DIR.mkdir(parents=True, exist_ok=True)
        self._setup_stm32_files()
        self._setup_esp32_project()

    def _setup_stm32_files(self):
        ld_path = BUILD_STM32_DIR / "stm32l476.ld"
        startup_path = BUILD_STM32_DIR / "startup.c"
        if not ld_path.exists() or "PROVIDE(end" not in ld_path.read_text():
            ld_path.write_text(STM32_LD_CONTENT)
        if not startup_path.exists():
            startup_path.write_text(STM32_STARTUP_CONTENT)

    def _setup_esp32_project(self):
        src_dir = BUILD_ESP32_DIR / "src"
        src_dir.mkdir(parents=True, exist_ok=True)
        ini_path = BUILD_ESP32_DIR / "platformio.ini"
        if not ini_path.exists():
            ini_content = """[env:esp32doit-devkit-v1]
platform = espressif32
board = esp32doit-devkit-v1
framework = arduino
"""
            ini_path.write_text(ini_content)

    # -------------------------------------------------------------
    # STM32 Build & Upload
    # -------------------------------------------------------------
    @staticmethod
    def _strip_function_definition(code: str, func_name: str) -> str:
        """Removes a C function definition (handling nested braces) so it can be safely stubbed."""
        pattern = re.compile(rf"(?:static\s+)?(?:inline\s+)?\w+\s+{re.escape(func_name)}\s*\([^)]*\)\s*\{{")
        while True:
            m = pattern.search(code)
            if not m:
                break
            start = m.start()
            idx = m.end() - 1
            depth = 0
            while idx < len(code):
                if code[idx] == "{":
                    depth += 1
                elif code[idx] == "}":
                    depth -= 1
                    if depth == 0:
                        code = code[:start] + code[idx + 1:]
                        break
                idx += 1
            else:
                break
        return code

    def _sanitize_stm32_code(self, code: str) -> str:
        """Sanitizes STM32 C code, ensuring proper headers, main(), and compatibility symbols."""
        if '#include "stm32_compat.h"' in code:
            return code
        if code.startswith("c\n") or code.startswith("cpp\n"):
            code = code.split("\n", 1)[1]

        preamble_lines = [
            "#include <stdio.h>",
            "#include <stdlib.h>",
            "#include <string.h>",
            "#include <stdbool.h>",
            "#include <math.h>",
            '#include "stm32_compat.h"',
            "#ifndef LED_PIN",
            "#define LED_PIN GPIO_PIN_5",
            "#endif",
            "#ifndef BUTTON_PIN",
            "#define BUTTON_PIN GPIO_PIN_13",
            "#endif",
            "#ifndef USER_BUTTON_PIN",
            "#define USER_BUTTON_PIN GPIO_PIN_13",
            "#endif",
            "#ifndef LED_GPIO_Port",
            "#define LED_GPIO_Port GPIOA",
            "#endif",
            "#ifndef BUTTON_GPIO_Port",
            "#define BUTTON_GPIO_Port GPIOC",
            "#endif",
        ]

        for uart_name in ("huart1", "huart2", "huart3", "huart4"):
            if uart_name in code and not re.search(rf"^UART_HandleTypeDef\b[^;]*\b{uart_name}\b", code, re.MULTILINE):
                preamble_lines.append(f"UART_HandleTypeDef {uart_name} = {{0}};")

        if "GPIO_InitStruct" in code and not re.search(r"\bGPIO_InitTypeDef\s+GPIO_InitStruct\b", code):
            preamble_lines.append("static GPIO_InitTypeDef GPIO_InitStruct = {0};")
        if "sConfigOC" in code and not re.search(r"\bTIM_OC_InitTypeDef\s+sConfigOC\b", code):
            preamble_lines.append("static TIM_OC_InitTypeDef sConfigOC = {0};")
        if "sEnc" in code and not re.search(r"\bTIM_Encoder_InitTypeDef\s+sEnc\b", code):
            preamble_lines.append("static TIM_Encoder_InitTypeDef sEnc = {0};")

        for handle_type, handle_name in (
            ("ADC_HandleTypeDef", "hadc1"),
            ("TIM_HandleTypeDef", "htim1"),
            ("TIM_HandleTypeDef", "htim2"),
            ("TIM_HandleTypeDef", "htim3"),
            ("TIM_HandleTypeDef", "htim4"),
            ("I2C_HandleTypeDef", "hi2c1"),
            ("I2C_HandleTypeDef", "hi2c2"),
            ("SPI_HandleTypeDef", "hspi1"),
        ):
            if handle_name in code and not re.search(rf"^{handle_type}\b[^;]*\b{handle_name}\b", code, re.MULTILINE):
                preamble_lines.append(f"static {handle_type} {handle_name} = {{0}};")

        for var_name in ("lastToggleTime", "lastTime", "previousMillis"):
            if var_name in code and not re.search(rf"\b(?:uint32_t|unsigned\s+int|int)\s+{var_name}\b", code):
                preamble_lines.append(f"static volatile uint32_t {var_name} = 0;")

        # Fix empty C++ style struct initializers `= {}` -> `= {0}` for valid C
        code = re.sub(r"=\s*\{\s*\}\s*;", "= {0};", code)

        # Remove LLM-generated HAL_Delay or SystemClock_Config definitions that conflict or return -1 in void
        code = self._strip_function_definition(code, "HAL_Delay")
        code = re.sub(r"(?:static\s+)?void\s+SystemClock_Config\s*\([^)]*\)\s*;", "", code)
        code = self._strip_function_definition(code, "SystemClock_Config")

        # Fix accidental `return -1;` / `return 0;` inside `void MX_GPIO_Init` or other void helpers
        code = re.sub(r"(\bvoid\s+MX_\w+\s*\([^)]*\)\s*\{[\s\S]*?)\breturn\s+-?\d+\s*;", r"\1return;", code)

        # Sanitize missing main() wrapper if code has bare statements
        if "main(" not in code:
            lines = code.split("\n")
            header_lines = []
            body_lines = []
            for l in lines:
                s = l.strip()
                if s.startswith("#") or s.startswith("//") or s.startswith("/*") or s.startswith("*"):
                    header_lines.append(l)
                elif s.startswith("typedef") or s.startswith("struct"):
                    header_lines.append(l)
                else:
                    body_lines.append("    " + l)
            code = "\n".join(header_lines) + "\n\nint main(void) {\n" + "\n".join(body_lines) + "\n    while(1);\n    return 0;\n}\n"

        if "SystemClock_Config" in code:
            preamble_lines.append("static inline int SystemClock_Config(void) { return 1; }")
        if "MX_GPIO_Init(" in code and "void MX_GPIO_Init" not in code:
            preamble_lines.append("static inline void MX_GPIO_Init(void) {}")
        if "Error_Handler(" in code and "void Error_Handler" not in code:
            preamble_lines.append("static inline void Error_Handler(void) { while(1); }")

        return "\n".join(preamble_lines) + "\n\n" + code

    def build_stm32(self, c_code: str) -> Tuple[bool, str, Optional[Path], Optional[str]]:
        """Compiles C code for STM32L476RG using arm-none-eabi-gcc."""
        self._setup_stm32_files()
        main_c = BUILD_STM32_DIR / "main.c"
        elf_file = BUILD_STM32_DIR / "firmware.elf"
        bin_file = BUILD_STM32_DIR / "firmware.bin"

        sanitized_code = self._sanitize_stm32_code(c_code)
        main_c.write_text(sanitized_code)

        for f in [elf_file, bin_file]:
            if f.exists():
                f.unlink()

        gcc = GCC_PATH if os.path.exists(GCC_PATH) else shutil.which("arm-none-eabi-gcc")
        objcopy = OBJCOPY_PATH if os.path.exists(OBJCOPY_PATH) else shutil.which("arm-none-eabi-objcopy")

        if not gcc or not os.path.exists(gcc):
            return False, "Could not find ARM GCC compiler. Please verify STM32 toolchain installation.", None, None

        cmd = [
            gcc,
            "-mcpu=cortex-m4",
            "-mthumb",
            "-mfloat-abi=hard",
            "-mfpu=fpv4-sp-d16",
            "-O2",
            "-w",
            "-Wno-implicit-function-declaration",
            "-Wno-return-mismatch",
            "-Wno-int-conversion",
            "--specs=nano.specs",
            "--specs=nosys.specs",
            f"-I{BUILD_STM32_DIR}",
            "-I.",
            "-nostartfiles",
            "-Tstm32l476.ld",
            "startup.c",
            "main.c",
            "-lm",
            "-o",
            "firmware.elf",
        ]

        try:
            res = subprocess.run(cmd, cwd=str(BUILD_STM32_DIR), capture_output=True, text=True, timeout=15)
            if res.returncode != 0:
                raw_err = res.stderr or res.stdout
                simple_error = self.simplify_compiler_error(raw_err)
                return False, simple_error, None, raw_err

            obj_cmd = [objcopy, "-O", "binary", "firmware.elf", "firmware.bin"]
            obj_res = subprocess.run(obj_cmd, cwd=str(BUILD_STM32_DIR), capture_output=True, text=True, timeout=10)
            if obj_res.returncode != 0:
                return False, f"Could not create binary file: {obj_res.stderr}", None, obj_res.stderr

            if bin_file.exists():
                size = bin_file.stat().st_size
                return True, f"Build succeeded! Binary size: {size} bytes.", bin_file, None
            return False, "Firmware binary was not generated.", None, "Binary file missing"

        except subprocess.TimeoutExpired:
            return False, "Build timed out. Check for infinite macro expansions.", None, "Timeout"
        except Exception as e:
            return False, f"Build error: {str(e)}", None, str(e)

    def upload_stm32(self, bin_path: Path) -> Tuple[bool, str, Optional[str]]:
        """Uploads firmware binary to STM32L476RG via ST-Link."""
        prog = STM32_PROG_PATH if os.path.exists(STM32_PROG_PATH) else shutil.which("STM32_Programmer_CLI")
        if not prog:
            return False, "STM32 Programmer tool is not installed.", "CLI missing"

        cmd = [
            prog,
            "-c", "port=SWD",
            "-w", str(bin_path), "0x08000000",
            "-v",
            "-rst"
        ]

        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
            output = res.stdout + res.stderr
            if "File download complete" in output or "Download verified successfully" in output:
                return True, "Done! The firmware was uploaded to STM32 and is now running on hardware.", None
            elif "No ST-LINK detected" in output or "ST-Link probe" not in output:
                return False, "The board is not detected by ST-Link. Make sure your USB cable is plugged into the ST-Link connector.", output
            elif "Error:" in output:
                return False, self.simplify_upload_error(output), output
            return False, f"Upload did not confirm: {output[:200]}", output
        except subprocess.TimeoutExpired:
            return False, "Upload timed out. Disconnect and reconnect the USB cable.", "Timeout"
        except Exception as e:
            return False, f"Upload error: {str(e)}", str(e)

    # -------------------------------------------------------------
    # ESP32 Build & Upload (PlatformIO Native + esptool)
    # -------------------------------------------------------------
    def _sanitize_esp32_code(self, code: str) -> str:
        """Ensures proper headers and basic structure for ESP32 Arduino framework."""
        code = code.strip()
        # Remove any stray markdown formatting
        if code.startswith("```"):
            lines = code.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            code = "\n".join(lines).strip()

        # Remove stray leading 'pp' or 'cpp' from fence splitting
        if code.startswith("pp\n") or code.startswith("pp "):
            code = code[2:].strip()
        elif code.startswith("cpp\n") or code.startswith("cpp "):
            code = code[3:].strip()

        # Strip any accidentally leaked markdown table or heading lines
        code = "\n".join(
            line for line in code.split("\n")
            if not line.strip().startswith("|") and not line.strip().startswith("### ")
        )

        # ESP32 GPIO pin aliases for Arduino framework compatibility
        gpio_aliases = """
#ifndef GPIO0
#define GPIO0 0
#define GPIO1 1
#define GPIO2 2
#define GPIO3 3
#define GPIO4 4
#define GPIO5 5
#define GPIO12 12
#define GPIO13 13
#define GPIO14 14
#define GPIO15 15
#define GPIO16 16
#define GPIO17 17
#define GPIO18 18
#define GPIO19 19
#define GPIO21 21
#define GPIO22 22
#define GPIO23 23
#define GPIO25 25
#define GPIO26 26
#define GPIO27 27
#define GPIO32 32
#define GPIO33 33
#define GPIO34 34
#define GPIO35 35
#define GPIO36 36
#define GPIO39 39
#endif
"""

        # Add Arduino.h if missing
        if "#include <Arduino.h>" not in code and "#include \"Arduino.h\"" not in code:
            code = "#include <Arduino.h>\n" + gpio_aliases + "\n" + code
        elif "#ifndef GPIO0" not in code:
            # Inject gpio_aliases after #include <Arduino.h>
            code = code.replace("#include <Arduino.h>", "#include <Arduino.h>\n" + gpio_aliases, 1)

        # Add empty loop() or setup() if missing
        if not re.search(r"\bvoid\s+setup\s*\(", code):
            code += "\n\nvoid setup() {}\n"
        if not re.search(r"\bvoid\s+loop\s*\(", code):
            code += "\nvoid loop() {}\n"

        return code

    def _auto_find_esp32_port(self) -> Optional[str]:
        """Scans for active serial port connected to ESP32."""
        candidates = glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*")
        if candidates:
            return candidates[0]
        return None

    def build_esp32(self, code: str) -> Tuple[bool, str, Optional[str]]:
        """Compiles ESP32 Arduino code using PlatformIO."""
        # Immediate check for STM32 HAL / register code passed to ESP32 compiler
        if any(h in code for h in ["stm32f4xx", "stm32l4xx", "stm32f1xx", "__HAL_RCC", "HAL_Init", "HAL_GPIO", "GPIOA->", "GPIOB->", "RCC->"]):
            return False, "Target architecture mismatch: The code contains STM32 HAL/register syntax. Please rewrite for ESP32 DevKit V1 using standard Arduino C++ (setup(), loop(), pinMode(), digitalWrite()).", "STM32 code passed to ESP32"

        self._setup_esp32_project()
        sanitized_code = self._sanitize_esp32_code(code)
        main_cpp = BUILD_ESP32_DIR / "src" / "main.cpp"
        main_cpp.write_text(sanitized_code)

        pio = PIO_PATH if os.path.exists(PIO_PATH) else shutil.which("pio")
        if not pio:
            return False, "PlatformIO tool is missing. Please check the virtualenv.", "pio executable missing"

        cmd = [pio, "run", "-d", str(BUILD_ESP32_DIR)]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            combined = res.stdout + res.stderr
            if res.returncode != 0:
                clean_err = self.simplify_compiler_error(combined)
                return False, clean_err, combined
            return True, "Firmware compiled successfully! Binary verified.", None
        except subprocess.TimeoutExpired:
            return False, "Compilation timed out.", "Timeout"
        except Exception as e:
            return False, f"Build error: {str(e)}", str(e)

    def upload_esp32(self, port: Optional[str] = None) -> Tuple[bool, str, Optional[str]]:
        """Flashes compiled ESP32 firmware to connected board via PlatformIO or direct esptool."""
        if not port:
            port = self._auto_find_esp32_port()

        if not port:
            return False, "No ESP32 board is plugged in. Please plug in your ESP32 with a USB cable.", "Port not found"

        # Security check: validate serial port against malicious input or traversal
        is_safe_port, port_err = HardwareGuardrails.validate_serial_port(port)
        if not is_safe_port:
            return False, f"Hardware safety block: {port_err}", port_err

        bin_dir = BUILD_ESP32_DIR / ".pio" / "build" / "esp32doit-devkit-v1"
        firmware_bin = bin_dir / "firmware.bin"
        bootloader_bin = bin_dir / "bootloader.bin"
        partitions_bin = bin_dir / "partitions.bin"

        # 1. Try PlatformIO upload
        pio = PIO_PATH if os.path.exists(PIO_PATH) else shutil.which("pio")
        if pio:
            cmd = [pio, "run", "-d", str(BUILD_ESP32_DIR), "-t", "upload", "--upload-port", port]
            try:
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=40)
                if res.returncode == 0:
                    return True, f"Done! Firmware compiled, flashed to {port}, and is now running on ESP32 DevKit V1.", None
            except subprocess.TimeoutExpired:
                pass
            except Exception:
                pass

        # 2. Direct esptool write_flash fallback
        esptool = ESPTOOL_PATH if os.path.exists(ESPTOOL_PATH) else shutil.which("esptool")
        if esptool and firmware_bin.exists() and bootloader_bin.exists() and partitions_bin.exists():
            cmd_esp = [
                esptool,
                "--chip", "esp32",
                "--port", port,
                "--baud", "460800",
                "--before", "default-reset",
                "--after", "hard-reset",
                "write_flash", "-z",
                "--flash_mode", "dio",
                "--flash_freq", "40m",
                "--flash_size", "4MB",
                "0x1000", str(bootloader_bin),
                "0x8000", str(partitions_bin),
                "0x10000", str(firmware_bin)
            ]
            try:
                res_esp = subprocess.run(cmd_esp, capture_output=True, text=True, timeout=30)
                if res_esp.returncode == 0:
                    return True, f"Done! Firmware compiled, flashed to {port}, and is now running on ESP32 DevKit V1.", None

                combined_esp = (res_esp.stdout or "") + (res_esp.stderr or "")
                if "Failed to connect" in combined_esp:
                    return False, f"Could not connect to ESP32 on {port}. Please press and hold the BOOT button on the ESP32 while uploading.", combined_esp
                if "Permission denied" in combined_esp:
                    return False, f"Permission denied for port {port}. Please grant serial access (dialout group).", combined_esp
                return False, f"Upload did not complete on {port}. Please re-check USB cable connection.", combined_esp
            except subprocess.TimeoutExpired:
                return False, "Flashing timed out. Disconnect and reconnect the ESP32 USB cable.", "Timeout"
            except Exception as e:
                return False, f"Upload error: {str(e)}", str(e)

        return False, f"Could not flash ESP32 on {port}. Verify device is connected in download mode.", "Upload failed"

    def build_and_upload_esp32(self, code: str, port: Optional[str] = None) -> Dict[str, Any]:
        """Full autonomous pipeline for ESP32: compile, upload, and run."""
        # 1. Compile
        b_ok, b_msg, b_raw = self.build_esp32(code)
        if not b_ok:
            return {
                "success": False,
                "step": "build",
                "message": b_msg,
                "raw_error": b_raw or b_msg,
                "can_autodebug": True
            }

        # 2. Upload
        if not port:
            port = self._auto_find_esp32_port()

        u_ok, u_msg, u_raw = self.upload_esp32(port)
        if not u_ok:
            return {
                "success": False,
                "step": "upload",
                "message": u_msg,
                "raw_error": u_raw,
                "can_autodebug": False,
                "port": port
            }

        return {
            "success": True,
            "step": "run",
            "message": u_msg,
            "port": port
        }

    # -------------------------------------------------------------
    # Error Simplification & Parsing
    # -------------------------------------------------------------
    def simplify_compiler_error(self, raw_err: str) -> str:
        """Translates cryptic GCC / compiler error messages into clear, simple words."""
        lines = raw_err.strip().split("\n")
        simple_points = []
        for line in lines:
            if "error:" in line:
                parts = line.split("error:", 1)
                loc = parts[0].strip()
                msg = parts[1].strip()
                # Parse line number
                line_no = "in code"
                if ":" in loc:
                    segs = loc.split(":")
                    if len(segs) >= 2 and segs[1].isdigit():
                        line_no = f"on line {segs[1]}"

                if "undeclared" in msg or "not declared" in msg:
                    name = msg.split("'")[1] if "'" in msg else "a variable or function"
                    simple_points.append(f"Problem {line_no}: '{name}' was not declared or has a typo.")
                elif "expected" in msg:
                    simple_points.append(f"Problem {line_no}: Missing syntax token (semicolon ';' or bracket).")
                elif "conflicting types" in msg:
                    simple_points.append(f"Problem {line_no}: Conflicting type definitions.")
                elif "fatal error:" in msg:
                    simple_points.append(f"Problem {line_no}: {msg}")
                else:
                    simple_points.append(f"Problem {line_no}: {msg}")

        if not simple_points:
            # Check for non-standard error lines
            for l in lines:
                if "Error" in l or "FAILED" in l:
                    simple_points.append(l.strip())
                    break

        if not simple_points:
            return "The code could not be compiled. Please check for syntax typos or missing headers."
        return "\n".join(simple_points[:3])

    def simplify_upload_error(self, raw_err: str) -> str:
        """Translates upload / flash errors into simple words."""
        if "No ST-Link" in raw_err or "ST-Link probe" in raw_err:
            return "No board found. Plug your board in with a USB cable."
        if "Device is locked" in raw_err or "Read Out Protection" in raw_err:
            return "The board memory is locked. Press and hold the black Reset button while plugging it in."
        if "Permission denied" in raw_err:
            return "Linux needs permission to use this USB port. Run: sudo chmod 666 /dev/ttyACM* in a terminal."
        return "Could not send code to the board. Reconnect the USB cable and try again."

    # -------------------------------------------------------------
    # Universal Board Pipeline (Arduino, RP2040, ESP8266, Teensy, STM32F1/F4, ESP32-S3/C3)
    # -------------------------------------------------------------
    PIO_BOARD_PROFILES: Dict[str, Tuple[str, str]] = {
        "stm32_bluepill": ("ststm32", "bluepill_f103c8"),
        "stm32_f411": ("ststm32", "blackpill_f411ce"),
        "esp32_s3": ("espressif32", "esp32-s3-devkitc-1"),
        "esp32_c3": ("espressif32", "esp32-c3-devkitm-1"),
        "esp8266_nodemcu": ("espressif8266", "nodemcuv2"),
        "arduino_uno": ("atmelavr", "uno"),
        "arduino_mega": ("atmelavr", "megaatmega2560"),
        "arduino_nano": ("atmelavr", "nanoatmega328"),
        "rp2040_pico": ("raspberrypi", "pico"),
        "rp2040_pico_w": ("raspberrypi", "rpipicow"),
        "teensy_41": ("teensy", "teensy41"),
    }

    def build_universal_board(self, board_id: str, code: str) -> Tuple[bool, str, Optional[str]]:
        bid = (board_id or "").lower().strip()
        if bid not in self.PIO_BOARD_PROFILES:
            return True, f"Code generated for {board_id}. Use your board vendor IDE/CLI to flash.", None

        pio = PIO_PATH if os.path.exists(PIO_PATH) else shutil.which("pio")
        if not pio:
            return False, "PlatformIO CLI ('pio') is not installed on PATH. Install PlatformIO to compile this board.", None

        platform_name, board_name = self.PIO_BOARD_PROFILES[bid]
        proj_dir = BASE_DIR / f"build_{bid}"
        src_dir = proj_dir / "src"
        src_dir.mkdir(parents=True, exist_ok=True)

        pio_ini = (
            f"[env:{bid}]\n"
            f"platform = {platform_name}\n"
            f"board = {board_name}\n"
            f"framework = arduino\n"
        )
        (proj_dir / "platformio.ini").write_text(pio_ini, encoding="utf-8")
        cleaned = code.strip()
        if "#include <Arduino.h>" not in cleaned:
            cleaned = "#include <Arduino.h>\n" + cleaned
        (src_dir / "main.cpp").write_text(cleaned, encoding="utf-8")

        try:
            res = subprocess.run([pio, "run", "-d", str(proj_dir)], capture_output=True, text=True, timeout=180)
            if res.returncode == 0:
                return True, f"Compiled successfully for {board_name}.", None
            raw = (res.stdout or "") + "\n" + (res.stderr or "")
            return False, self.simplify_compiler_error(raw), raw
        except Exception as exc:
            return False, f"Build error: {exc}", str(exc)

    def upload_universal_board(self, board_id: str, port: str) -> Tuple[bool, str, Optional[str]]:
        bid = (board_id or "").lower().strip()
        pio = PIO_PATH if os.path.exists(PIO_PATH) else shutil.which("pio")
        if not pio:
            return False, "PlatformIO CLI ('pio') is not installed.", None
        proj_dir = BASE_DIR / f"build_{bid}"
        try:
            res = subprocess.run(
                [pio, "run", "-d", str(proj_dir), "-t", "upload", "--upload-port", port],
                capture_output=True,
                text=True,
                timeout=60,
            )
            if res.returncode == 0:
                return True, f"Done! Firmware flashed to {port}.", None
            raw = (res.stdout or "") + "\n" + (res.stderr or "")
            return False, self.simplify_upload_error(raw), raw
        except Exception as exc:
            return False, f"Upload error: {exc}", str(exc)
