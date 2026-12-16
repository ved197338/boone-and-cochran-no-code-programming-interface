"""
Boone and Cochran No-Code Programming Interface - Root Boards Bridge
Re-exports board models and registry from backend.boards.
"""
from backend.boards import (
    PinDefinition,
    BoardDefinition,
    PinMode,
    VoltageLevel,
    STM32_L476RG,
    ESP32_DEVKIT_V1,
    BOARD_REGISTRY,
    get_board
)

__all__ = [
    "PinDefinition",
    "BoardDefinition",
    "PinMode",
    "VoltageLevel",
    "STM32_L476RG",
    "ESP32_DEVKIT_V1",
    "BOARD_REGISTRY",
    "get_board"
]
