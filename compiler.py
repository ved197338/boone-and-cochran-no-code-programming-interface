"""
Boone and Cochran No-Code Programming Interface - Root Compiler Bridge
Re-exports the complete, robust BuildManager from backend.compiler.
"""
from backend.compiler import (
    BuildManager,
    GCC_PATH,
    OBJCOPY_PATH,
    STM32_PROG_PATH,
    ESPTOOL_PATH,
    PIO_PATH,
    BUILD_STM32_DIR,
    BUILD_ESP32_DIR
)

__all__ = [
    "BuildManager",
    "GCC_PATH",
    "OBJCOPY_PATH",
    "STM32_PROG_PATH",
    "ESPTOOL_PATH",
    "PIO_PATH",
    "BUILD_STM32_DIR",
    "BUILD_ESP32_DIR"
]
