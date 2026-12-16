"""
Board definitions and pin capabilities for STM32 Nucleo-L476RG and ESP32 DevKit V1.
Contains hardware capabilities, pin multiplexing, and visual low-poly coordinates.
"""

from typing import Dict, List, Any, Optional

class Pin:
    def __init__(
        self,
        name: str,
        label: str,
        capabilities: List[str],
        default_function: str = "GPIO",
        notes: str = "",
        voltage: str = "3.3V",
        x: int = 0,
        y: int = 0,
        header: str = "",
        header_pin: int = 0,
        is_input_only: bool = False,
        is_onboard_led: bool = False,
        is_onboard_button: bool = False,
        is_comm: bool = False,
    ):
        self.name = name                      # e.g. "PA5", "GPIO2"
        self.label = label                    # e.g. "D13 / LD2 (Green LED)"
        self.capabilities = capabilities      # ["GPIO_OUT", "GPIO_IN", "SPI_SCK", "ADC", "PWM", ...]
        self.default_function = default_function
        self.notes = notes
        self.voltage = voltage
        self.x = x                            # Visual coordinate on canvas
        self.y = y
        self.header = header                  # e.g. "CN5", "LEFT", "RIGHT"
        self.header_pin = header_pin
        self.is_input_only = is_input_only
        self.is_onboard_led = is_onboard_led
        self.is_onboard_button = is_onboard_button
        self.is_comm = is_comm

    def can_do(self, capability: str) -> bool:
        cap_upper = capability.upper()
        return any(cap_upper in c.upper() for c in self.capabilities)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "label": self.label,
            "capabilities": self.capabilities,
            "default_function": self.default_function,
            "notes": self.notes,
            "voltage": self.voltage,
            "header": self.header,
            "header_pin": self.header_pin,
            "is_input_only": self.is_input_only,
            "is_onboard_led": self.is_onboard_led,
            "is_onboard_button": self.is_onboard_button,
        }


class BoardDefinition:
    def __init__(
        self,
        board_id: str,
        name: str,
        chip: str,
        flash: str,
        ram: str,
        pins: Dict[str, Pin],
        onboard_led_pin: str,
        onboard_button_pin: Optional[str] = None,
        default_i2c_scl: Optional[str] = None,
        default_i2c_sda: Optional[str] = None,
        default_uart_tx: Optional[str] = None,
        default_uart_rx: Optional[str] = None,
        default_spi_sck: Optional[str] = None,
        default_spi_miso: Optional[str] = None,
        default_spi_mosi: Optional[str] = None,
    ):
        self.board_id = board_id
        self.name = name
        self.chip = chip
        self.flash = flash
        self.ram = ram
        self.pins = pins
        self.onboard_led_pin = onboard_led_pin
        self.onboard_button_pin = onboard_button_pin
        self.default_i2c_scl = default_i2c_scl
        self.default_i2c_sda = default_i2c_sda
        self.default_uart_tx = default_uart_tx
        self.default_uart_rx = default_uart_rx
        self.default_spi_sck = default_spi_sck
        self.default_spi_miso = default_spi_miso
        self.default_spi_mosi = default_spi_mosi

    def get_pin(self, pin_name: str) -> Optional[Pin]:
        normalized = pin_name.upper().strip()
        if normalized in self.pins:
            return self.pins[normalized]
        # Try matching by name
        for k, p in self.pins.items():
            if p.name.upper() == normalized or k == normalized:
                return p
        return None

    def find_available_pin(self, capability: str, exclude_pins: List[str]) -> Optional[Pin]:
        exclude_upper = [p.upper() for p in exclude_pins]
        for name, pin in self.pins.items():
            if name.upper() in exclude_upper:
                continue
            if pin.can_do(capability):
                # Prefer pins that are not dedicated to comms if looking for simple GPIO
                if capability.startswith("GPIO") and pin.is_comm:
                    continue
                return pin
        # Fallback to any pin that can do it
        for name, pin in self.pins.items():
            if name.upper() in exclude_upper:
                continue
            if pin.can_do(capability):
                return pin
        return None


# -------------------------------------------------------------
# STM32 NUCLEO-L476RG DEFINITION
# -------------------------------------------------------------
STM32_PINS: Dict[str, Pin] = {
    # Arduino Header CN5 & CN9 (Right Digital Pins D0-D15)
    "PA3": Pin("PA3", "D0 / RX", ["GPIO_IN", "GPIO_OUT", "UART_RX", "ADC"], notes="USART2 RX (ST-Link)", is_comm=True, header="CN9", header_pin=1),
    "PA2": Pin("PA2", "D1 / TX", ["GPIO_IN", "GPIO_OUT", "UART_TX", "ADC"], notes="USART2 TX (ST-Link)", is_comm=True, header="CN9", header_pin=2),
    "PA10": Pin("PA10", "D2", ["GPIO_IN", "GPIO_OUT", "TIM1_CH3", "EXTI10"], notes="Digital I/O", header="CN9", header_pin=3),
    "PB3": Pin("PB3", "D3 / PWM", ["GPIO_IN", "GPIO_OUT", "PWM", "TIM2_CH2"], notes="PWM output capable", header="CN9", header_pin=4),
    "PB5": Pin("PB5", "D4", ["GPIO_IN", "GPIO_OUT", "SPI1_MOSI", "TIM3_CH2"], notes="Digital I/O", header="CN9", header_pin=5),
    "PB4": Pin("PB4", "D5 / PWM", ["GPIO_IN", "GPIO_OUT", "PWM", "TIM3_CH1"], notes="PWM output capable", header="CN9", header_pin=6),
    "PB10": Pin("PB10", "D6 / PWM", ["GPIO_IN", "GPIO_OUT", "PWM", "TIM2_CH3"], notes="PWM output capable", header="CN9", header_pin=7),
    "PA8": Pin("PA8", "D7", ["GPIO_IN", "GPIO_OUT", "TIM1_CH1"], notes="Digital I/O", header="CN9", header_pin=8),

    "PA9": Pin("PA9", "D8", ["GPIO_IN", "GPIO_OUT", "TIM1_CH2"], notes="Digital I/O", header="CN5", header_pin=1),
    "PC7": Pin("PC7", "D9 / PWM", ["GPIO_IN", "GPIO_OUT", "PWM", "TIM3_CH2", "TIM8_CH2"], notes="PWM output capable", header="CN5", header_pin=2),
    "PB6": Pin("PB6", "D10 / PWM", ["GPIO_IN", "GPIO_OUT", "PWM", "TIM4_CH1", "SPI1_CS"], notes="PWM or Chip Select", header="CN5", header_pin=3),
    "PA7": Pin("PA7", "D11 / MOSI", ["GPIO_IN", "GPIO_OUT", "SPI1_MOSI", "PWM", "ADC"], notes="SPI1 MOSI or PWM", header="CN5", header_pin=4),
    "PA6": Pin("PA6", "D12 / MISO", ["GPIO_IN", "GPIO_OUT", "SPI1_MISO", "ADC"], notes="SPI1 MISO", header="CN5", header_pin=5),
    "PA5": Pin("PA5", "D13 / LD2", ["GPIO_IN", "GPIO_OUT", "SPI1_SCK", "ADC"], notes="Green User LED (LD2)", is_onboard_led=True, header="CN5", header_pin=6),
    "PB9": Pin("PB9", "D14 / SDA", ["GPIO_IN", "GPIO_OUT", "I2C1_SDA"], notes="I2C1 Data line", is_comm=True, header="CN5", header_pin=9),
    "PB8": Pin("PB8", "D15 / SCL", ["GPIO_IN", "GPIO_OUT", "I2C1_SCL"], notes="I2C1 Clock line", is_comm=True, header="CN5", header_pin=10),

    # Arduino Header CN8 (Analog Pins A0-A5)
    "PA0": Pin("PA0", "A0", ["GPIO_IN", "GPIO_OUT", "ADC", "PWM", "TIM2_CH1"], notes="ADC1_IN5 12-bit analog input", header="CN8", header_pin=1),
    "PA1": Pin("PA1", "A1", ["GPIO_IN", "GPIO_OUT", "ADC", "PWM", "TIM2_CH2"], notes="ADC1_IN6 12-bit analog input", header="CN8", header_pin=2),
    "PA4": Pin("PA4", "A2", ["GPIO_IN", "GPIO_OUT", "ADC", "DAC1_OUT1"], notes="ADC1_IN9 or DAC output", header="CN8", header_pin=3),
    "PB0": Pin("PB0", "A3", ["GPIO_IN", "GPIO_OUT", "ADC", "PWM", "TIM3_CH3"], notes="ADC1_IN15 analog input", header="CN8", header_pin=4),
    "PC1": Pin("PC1", "A4", ["GPIO_IN", "GPIO_OUT", "ADC", "I2C3_SDA"], notes="ADC1_IN2 analog input", header="CN8", header_pin=5),
    "PC0": Pin("PC0", "A5", ["GPIO_IN", "GPIO_OUT", "ADC", "I2C3_SCL"], notes="ADC1_IN1 analog input", header="CN8", header_pin=6),

    # User Button B1 (Blue)
    "PC13": Pin("PC13", "B1 User Button", ["GPIO_IN", "EXTI13"], notes="Blue User Button (Active Low)", is_onboard_button=True, header="CN7", header_pin=23),
}

STM32_BOARD = BoardDefinition(
    board_id="stm32_l476rg",
    name="STM32 Nucleo-L476RG",
    chip="STM32L476RGT6 (ARM Cortex-M4 @ 80 MHz)",
    flash="1024 KB Flash",
    ram="128 KB SRAM",
    pins=STM32_PINS,
    onboard_led_pin="PA5",
    onboard_button_pin="PC13",
    default_i2c_scl="PB8",
    default_i2c_sda="PB9",
    default_uart_tx="PA2",
    default_uart_rx="PA3",
    default_spi_sck="PA5",
    default_spi_miso="PA6",
    default_spi_mosi="PA7",
)


# -------------------------------------------------------------
# ESP32 DEVKIT V1 DEFINITION (30-pin WROOM-32)
# -------------------------------------------------------------
ESP32_PINS: Dict[str, Pin] = {
    # Left Header (Top to Bottom)
    "GPIO36": Pin("GPIO36", "VP / G36", ["GPIO_IN", "ADC"], notes="ADC1_CH0 (Input only, no pullup)", is_input_only=True, header="LEFT", header_pin=3),
    "GPIO39": Pin("GPIO39", "VN / G39", ["GPIO_IN", "ADC"], notes="ADC1_CH3 (Input only, no pullup)", is_input_only=True, header="LEFT", header_pin=4),
    "GPIO34": Pin("GPIO34", "D34", ["GPIO_IN", "ADC"], notes="ADC1_CH6 (Input only, no pullup)", is_input_only=True, header="LEFT", header_pin=5),
    "GPIO35": Pin("GPIO35", "D35", ["GPIO_IN", "ADC"], notes="ADC1_CH7 (Input only, no pullup)", is_input_only=True, header="LEFT", header_pin=6),
    "GPIO32": Pin("GPIO32", "D32", ["GPIO_IN", "GPIO_OUT", "ADC", "PWM", "TOUCH"], notes="ADC1_CH4, Touch Pin 9", header="LEFT", header_pin=7),
    "GPIO33": Pin("GPIO33", "D33", ["GPIO_IN", "GPIO_OUT", "ADC", "PWM", "TOUCH"], notes="ADC1_CH5, Touch Pin 8", header="LEFT", header_pin=8),
    "GPIO25": Pin("GPIO25", "D25 / DAC1", ["GPIO_IN", "GPIO_OUT", "ADC", "DAC", "PWM"], notes="DAC Channel 1 output", header="LEFT", header_pin=9),
    "GPIO26": Pin("GPIO26", "D26 / DAC2", ["GPIO_IN", "GPIO_OUT", "ADC", "DAC", "PWM"], notes="DAC Channel 2 output", header="LEFT", header_pin=10),
    "GPIO27": Pin("GPIO27", "D27", ["GPIO_IN", "GPIO_OUT", "ADC", "PWM", "TOUCH"], notes="ADC2_CH7, Touch Pin 7", header="LEFT", header_pin=11),
    "GPIO14": Pin("GPIO14", "D14 / CLK", ["GPIO_IN", "GPIO_OUT", "SPI_SCK", "PWM", "ADC"], notes="HSPI CLK", header="LEFT", header_pin=12),
    "GPIO12": Pin("GPIO12", "D12 / MISO", ["GPIO_IN", "GPIO_OUT", "SPI_MISO", "PWM", "ADC"], notes="HSPI MISO (boot strap pin)", header="LEFT", header_pin=13),
    "GPIO13": Pin("GPIO13", "D13 / MOSI", ["GPIO_IN", "GPIO_OUT", "SPI_MOSI", "PWM", "ADC"], notes="HSPI MOSI", header="LEFT", header_pin=15),

    # Right Header (Top to Bottom)
    "GPIO23": Pin("GPIO23", "D23 / MOSI", ["GPIO_IN", "GPIO_OUT", "SPI_MOSI", "PWM"], notes="VSPI MOSI", header="RIGHT", header_pin=1),
    "GPIO22": Pin("GPIO22", "D22 / SCL", ["GPIO_IN", "GPIO_OUT", "I2C_SCL", "PWM"], notes="Wire I2C Clock", is_comm=True, header="RIGHT", header_pin=2),
    "GPIO1": Pin("GPIO1", "TX0", ["GPIO_IN", "GPIO_OUT", "UART_TX"], notes="UART0 TX (USB Serial)", is_comm=True, header="RIGHT", header_pin=3),
    "GPIO3": Pin("GPIO3", "RX0", ["GPIO_IN", "GPIO_OUT", "UART_RX"], notes="UART0 RX (USB Serial)", is_comm=True, header="RIGHT", header_pin=4),
    "GPIO21": Pin("GPIO21", "D21 / SDA", ["GPIO_IN", "GPIO_OUT", "I2C_SDA", "PWM"], notes="Wire I2C Data", is_comm=True, header="RIGHT", header_pin=5),
    "GPIO19": Pin("GPIO19", "D19 / MISO", ["GPIO_IN", "GPIO_OUT", "SPI_MISO", "PWM"], notes="VSPI MISO", header="RIGHT", header_pin=6),
    "GPIO18": Pin("GPIO18", "D18 / SCK", ["GPIO_IN", "GPIO_OUT", "SPI_SCK", "PWM"], notes="VSPI Clock", header="RIGHT", header_pin=7),
    "GPIO5": Pin("GPIO5", "D5 / CS", ["GPIO_IN", "GPIO_OUT", "SPI_CS", "PWM"], notes="VSPI CS (boot strap)", header="RIGHT", header_pin=8),
    "GPIO17": Pin("GPIO17", "TX2", ["GPIO_IN", "GPIO_OUT", "UART_TX", "PWM"], notes="UART2 TX", header="RIGHT", header_pin=9),
    "GPIO16": Pin("GPIO16", "RX2", ["GPIO_IN", "GPIO_OUT", "UART_RX", "PWM"], notes="UART2 RX", header="RIGHT", header_pin=10),
    "GPIO4": Pin("GPIO4", "D4", ["GPIO_IN", "GPIO_OUT", "ADC", "PWM", "TOUCH"], notes="ADC2_CH0, Touch Pin 0", header="RIGHT", header_pin=11),
    "GPIO2": Pin("GPIO2", "D2 / LED", ["GPIO_IN", "GPIO_OUT", "ADC", "PWM"], notes="Blue Onboard LED (Active High)", is_onboard_led=True, header="RIGHT", header_pin=12),
    "GPIO15": Pin("GPIO15", "D15", ["GPIO_IN", "GPIO_OUT", "ADC", "PWM"], notes="ADC2_CH3, boot strap", header="RIGHT", header_pin=13),
    "GPIO0": Pin("GPIO0", "BOOT", ["GPIO_IN", "GPIO_OUT", "ADC"], notes="Onboard BOOT Button (Active Low)", is_onboard_button=True, header="RIGHT", header_pin=14),
}

ESP32_BOARD = BoardDefinition(
    board_id="esp32_devkit",
    name="ESP32 DevKit V1 (30-Pin)",
    chip="ESP32-D0WDQ6 (Xtensa Dual-Core @ 240 MHz)",
    flash="4 MB SPI Flash",
    ram="520 KB SRAM",
    pins=ESP32_PINS,
    onboard_led_pin="GPIO2",
    onboard_button_pin="GPIO0",
    default_i2c_scl="GPIO22",
    default_i2c_sda="GPIO21",
    default_uart_tx="GPIO1",
    default_uart_rx="GPIO3",
    default_spi_sck="GPIO18",
    default_spi_miso="GPIO19",
    default_spi_mosi="GPIO23",
)

BOARDS: Dict[str, BoardDefinition] = {
    "stm32_l476rg": STM32_BOARD,
    "esp32_devkit": ESP32_BOARD,
}

def get_board(board_id: str) -> BoardDefinition:
    if board_id in BOARDS:
        return BOARDS[board_id]
    return STM32_BOARD

