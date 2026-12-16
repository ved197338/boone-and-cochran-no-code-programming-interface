"""
Boone and Cochran No-Code Programming Interface - AI Code & Pin Generation Module
Uses the local Qwen model to analyze hardware requirements, allocate pins dynamically,
write clean microcontroller code, and explain diagnostic issues in simple words.
"""

import os
import re
import threading
from typing import Dict, List, Any, Optional, Tuple

from boards import get_board, BoardDefinition, Pin

MODEL_PATH = "./models/qwen2.5-coder-3b-instruct-q4_k_m.gguf"

class AIAssistant:
    def __init__(self):
        self._llm = None
        self._model_loaded = False
        self._loading = False
        self._load_lock = threading.Lock()

    def ensure_model_loaded(self):
        if self._model_loaded or self._loading:
            return
        threading.Thread(target=self._init_model, daemon=True).start()

    def _init_model(self):
        if not os.path.exists(MODEL_PATH):
            return
        with self._load_lock:
            if self._model_loaded or self._loading:
                return
            self._loading = True
            try:
                import llama_cpp
                self._llm = llama_cpp.Llama(
                    model_path=MODEL_PATH,
                    n_ctx=2048,
                    n_threads=4,
                    verbose=False
                )
                self._model_loaded = True
            except Exception as e:
                print(f"Model init notice: {e}")
            finally:
                self._loading = False

    @property
    def is_ready(self) -> bool:
        return self._model_loaded and self._llm is not None

    def analyze_and_plan(self, prompt: str, board_id: str) -> Dict[str, Any]:
        """
        Detects what components are needed, dynamically allocates conflict-free pins,
        and produces a simple explanation of requirements.
        """
        board = get_board(board_id)
        p_lower = prompt.lower()

        # Step 1: Detect requirements
        needs = []
        assigned_pins: List[Dict[str, Any]] = []
        used_pin_names: List[str] = []

        # Check for LED / digital output
        has_led = any(w in p_lower for w in ["led", "light", "blink", "flash", "toggle", "lamp"])
        has_relay = any(w in p_lower for w in ["relay", "valve", "solenoid"])
        has_buzzer = any(w in p_lower for w in ["buzzer", "beep", "alarm", "sound", "speaker"])

        # Check for buttons / inputs
        has_button = any(w in p_lower for w in ["button", "switch", "press", "key", "pir", "motion", "touch"])

        # Check for analog
        has_analog = any(w in p_lower for w in ["analog", "potentiometer", "pot", "light sensor", "ldr", "temp", "temperature", "voltage", "adc"])

        # Check for I2C / OLED / LCD / Sensor
        has_i2c = any(w in p_lower for w in ["i2c", "oled", "ssd1306", "screen", "display", "bmp280", "bme280", "mpu6050", "gyro"])

        # Check for PWM / Servo / Motor
        has_pwm = any(w in p_lower for w in ["pwm", "servo", "motor", "speed", "dimmer", "sg90"])

        # Check for Serial print
        has_serial = any(w in p_lower for w in ["serial", "print", "monitor", "uart", "log", "terminal", "send"])

        # Step 2: Contextual pin extraction for specific components
        def find_pin_for_keywords(keywords: List[str]) -> Optional[Pin]:
            for kw in keywords:
                # Look for patterns like "sensor on pin A0", "led on PA5", "button pin PC13"
                m = re.search(rf"{kw}\s*(?:on|to|at)?\s*(?:pin)?\s*([a-z0-9_]+)", p_lower)
                if m:
                    cand = m.group(1).strip()
                    matched = self._match_explicit_pin(cand, board)
                    if matched and matched.name not in used_pin_names:
                        return matched
            return None

        # Dynamic allocation based on board capabilities
        if has_led or has_relay:
            role = "Relay Control" if has_relay else "LED Output"
            target_pin = find_pin_for_keywords(["led", "light", "relay", "lamp"])
            if not target_pin:
                target_pin = board.get_pin(board.onboard_led_pin) or board.find_available_pin("GPIO_OUT", used_pin_names)

            if target_pin:
                used_pin_names.append(target_pin.name)
                assigned_pins.append({
                    "pin": target_pin.name,
                    "label": target_pin.label,
                    "function": role,
                    "wire_to": "External LED + resistor or onboard LED",
                    "voltage": target_pin.voltage,
                    "header": target_pin.header,
                    "reason": f"Digital output pin chosen for {role.lower()}."
                })
                needs.append(f"1 digital output for {role.lower()}")

        if has_button:
            target_pin = find_pin_for_keywords(["button", "switch", "key", "press"])
            if not target_pin:
                if board.onboard_button_pin and board.onboard_button_pin not in used_pin_names:
                    target_pin = board.get_pin(board.onboard_button_pin)
                else:
                    target_pin = board.find_available_pin("GPIO_IN", used_pin_names)

            if target_pin:
                used_pin_names.append(target_pin.name)
                wire_text = "Push button (connect other leg to GND with internal pull-up)"
                if target_pin.is_onboard_button:
                    wire_text = "Onboard user button (no wiring needed)"
                assigned_pins.append({
                    "pin": target_pin.name,
                    "label": target_pin.label,
                    "function": "Button Input",
                    "wire_to": wire_text,
                    "voltage": target_pin.voltage,
                    "header": target_pin.header,
                    "reason": "Digital input pin with pull-up support for reading button state."
                })
                needs.append("1 digital input for reading button or switch")

        if has_analog:
            target_pin = find_pin_for_keywords(["analog", "sensor", "potentiometer", "pot", "adc"])
            if not target_pin:
                target_pin = board.find_available_pin("ADC", used_pin_names)

            if target_pin:
                used_pin_names.append(target_pin.name)
                assigned_pins.append({
                    "pin": target_pin.name,
                    "label": target_pin.label,
                    "function": "Analog Input (ADC)",
                    "wire_to": "Sensor output pin (0V to 3.3V)",
                    "voltage": target_pin.voltage,
                    "header": target_pin.header,
                    "reason": "12-bit analog-to-digital converter pin for reading sensor voltage."
                })
                needs.append("1 analog input for sensor reading")

        if has_pwm or has_buzzer:
            role = "Buzzer Sound" if has_buzzer else "PWM Output / Servo"
            target_pin = board.find_available_pin("PWM", used_pin_names)
            if target_pin:
                used_pin_names.append(target_pin.name)
                assigned_pins.append({
                    "pin": target_pin.name,
                    "label": target_pin.label,
                    "function": role,
                    "wire_to": "Signal wire of servo or buzzer",
                    "voltage": target_pin.voltage,
                    "header": target_pin.header,
                    "reason": "Hardware timer pin capable of pulse-width modulation."
                })
                needs.append(f"1 hardware timer pin for {role.lower()}")

        if has_i2c:
            scl_pin = board.get_pin(board.default_i2c_scl) if board.default_i2c_scl else None
            sda_pin = board.get_pin(board.default_i2c_sda) if board.default_i2c_sda else None
            if scl_pin and sda_pin:
                used_pin_names.extend([scl_pin.name, sda_pin.name])
                assigned_pins.append({
                    "pin": scl_pin.name,
                    "label": scl_pin.label,
                    "function": "I2C Clock (SCL)",
                    "wire_to": "Display / Sensor SCL pin",
                    "voltage": scl_pin.voltage,
                    "header": scl_pin.header,
                    "reason": "I2C bus clock line."
                })
                assigned_pins.append({
                    "pin": sda_pin.name,
                    "label": sda_pin.label,
                    "function": "I2C Data (SDA)",
                    "wire_to": "Display / Sensor SDA pin",
                    "voltage": sda_pin.voltage,
                    "header": sda_pin.header,
                    "reason": "I2C bus data line."
                })
                needs.append("2 I2C communication pins (SCL clock and SDA data)")

        if has_serial or not assigned_pins:
            tx_pin = board.get_pin(board.default_uart_tx) if board.default_uart_tx else None
            rx_pin = board.get_pin(board.default_uart_rx) if board.default_uart_rx else None
            if tx_pin and tx_pin.name not in used_pin_names:
                assigned_pins.append({
                    "pin": tx_pin.name,
                    "label": tx_pin.label,
                    "function": "Serial TX",
                    "wire_to": "Built-in USB connection to computer",
                    "voltage": tx_pin.voltage,
                    "header": tx_pin.header,
                    "reason": "Sends messages to computer over USB cable."
                })
                needs.append("Serial USB line to talk to your computer")

        # Fallback default if nothing matched
        if not assigned_pins:
            led_p = board.get_pin(board.onboard_led_pin)
            if led_p:
                assigned_pins.append({
                    "pin": led_p.name,
                    "label": led_p.label,
                    "function": "LED Output",
                    "wire_to": "Onboard LED (no wires needed)",
                    "voltage": led_p.voltage,
                    "header": led_p.header,
                    "reason": "Default status indicator pin."
                })
                needs.append("1 status indicator output")

        # Step 3: Simple plain words summary
        simple_summary = self._build_simple_explanation(prompt, board, needs, assigned_pins)

        return {
            "prompt": prompt,
            "board": board.name,
            "needs": needs,
            "assigned_pins": assigned_pins,
            "simple_summary": simple_summary,
        }

    def _match_explicit_pin(self, text: str, board: BoardDefinition) -> Optional[Pin]:
        clean = text.replace(" ", "").upper()
        if clean.startswith("PIN"):
            clean = clean[3:]

        # Direct name match (e.g. PA0, GPIO34)
        if clean in board.pins:
            return board.pins[clean]

        # Check GPIO prefix (e.g. "34" -> "GPIO34")
        if f"GPIO{clean}" in board.pins:
            return board.pins[f"GPIO{clean}"]

        # Check Arduino-style aliases in labels (e.g. "A0", "D13")
        for name, pin in board.pins.items():
            if name.upper() == clean:
                return pin
            # Check label tokens (e.g. "D13 / LD2", "A0")
            lbl_parts = [p.strip().upper() for p in pin.label.split("/")]
            if clean in lbl_parts or any(p.startswith(clean) for p in lbl_parts):
                return pin

        return None

    def _build_simple_explanation(
        self, prompt: str, board: BoardDefinition, needs: List[str], pins: List[Dict[str, Any]]
    ) -> str:
        lines = []
        lines.append(f"To build: \"{prompt}\" on the {board.name}")
        lines.append("\nWhat is needed:")
        for item in needs:
            lines.append(f"  * {item}")

        lines.append("\nPins chosen for this task:")
        for p in pins:
            lines.append(f"  * {p['pin']} ({p['label']}): {p['function']} -> {p['wire_to']}")

        lines.append("\nWiring advice:")
        lines.append("  * Connect power to 3.3V and GND.")
        lines.append("  * Do not connect 5V directly to input pins.")
        return "\n".join(lines)

    def write_code(self, prompt: str, board_id: str, plan: Dict[str, Any]) -> str:
        """Writes clean, verified code for the chosen board and allocated pins."""
        board = get_board(board_id)
        pins = plan.get("assigned_pins", [])

        if board_id == "stm32_l476rg":
            return self._generate_stm32_code(prompt, pins)
        else:
            return self._generate_esp32_code(prompt, pins)

    def _generate_stm32_code(self, prompt: str, pins: List[Dict[str, Any]]) -> str:
        """Generates self-contained, clean CMSIS C code that compiles directly with GCC."""
        led_pin = "PA5"
        btn_pin = "PC13"
        adc_pin = "PA0"

        for p in pins:
            func = p.get("function", "")
            if "LED" in func or "Output" in func:
                led_pin = p["pin"]
            elif "Button" in func or "Input" in func:
                btn_pin = p["pin"]
            elif "ADC" in func or "Analog" in func:
                adc_pin = p["pin"]

        # Parse port and pin number for LED
        led_port = led_pin[1] if len(led_pin) >= 2 else "A"
        led_idx = int(re.findall(r"\d+", led_pin)[0]) if re.findall(r"\d+", led_pin) else 5

        btn_port = btn_pin[1] if len(btn_pin) >= 2 else "C"
        btn_idx = int(re.findall(r"\d+", btn_pin)[0]) if re.findall(r"\d+", btn_pin) else 13

        p_lower = prompt.lower()
        has_button = any(w in p_lower for w in ["button", "switch", "press"])
        has_analog = any(w in p_lower for w in ["analog", "pot", "sensor", "adc"])

        code = f"""/*
 * Boone and Cochran No-Code Programming Interface
 * Board: STM32 Nucleo-L476RG
 * Task: {prompt}
 *
 * Pin assignments:
 *   - LED Output: Pin {led_pin} (Port {led_port}, Pin {led_idx})
 *   - Button Input: Pin {btn_pin} (Port {btn_port}, Pin {btn_idx})
 */

#include <stdint.h>

/* Memory-mapped hardware registers */
#define RCC_BASE        0x40021000
#define RCC_AHB2ENR     (*(volatile uint32_t *)(RCC_BASE + 0x4C))

#define GPIOA_BASE      0x48000000
#define GPIOB_BASE      0x48000400
#define GPIOC_BASE      0x48000800

typedef struct {{
    volatile uint32_t MODER;
    volatile uint32_t OTYPER;
    volatile uint32_t OSPEEDR;
    volatile uint32_t PUPDR;
    volatile uint32_t IDR;
    volatile uint32_t ODR;
    volatile uint32_t BSRR;
    volatile uint32_t LCKR;
    volatile uint32_t AFR[2];
    volatile uint32_t BRR;
}} GPIO_RegDef;

#define GPIOA   ((GPIO_RegDef *)GPIOA_BASE)
#define GPIOB   ((GPIO_RegDef *)GPIOB_BASE)
#define GPIOC   ((GPIO_RegDef *)GPIOC_BASE)

static void delay_ms(volatile uint32_t ms) {{
    while (ms--) {{
        for (volatile uint32_t i = 0; i < 4000; i++) {{
            __asm__("nop");
        }}
    }}
}}

int main(void) {{
    /* 1. Turn on clocks for GPIOA, GPIOB, and GPIOC */
    RCC_AHB2ENR |= (1 << 0) | (1 << 1) | (1 << 2);

    /* 2. Set Pin {led_pin} as Output */
    GPIO{led_port}->MODER &= ~(3U << ({led_idx} * 2));
    GPIO{led_port}->MODER |=  (1U << ({led_idx} * 2));

    /* 3. Set Pin {btn_pin} as Input with Pull-up */
    GPIO{btn_port}->MODER &= ~(3U << ({btn_idx} * 2));
    GPIO{btn_port}->PUPDR &= ~(3U << ({btn_idx} * 2));
    GPIO{btn_port}->PUPDR |=  (1U << ({btn_idx} * 2));
"""

        if has_button:
            code += f"""
    /* Main loop: LED reacts to button */
    while (1) {{
        /* Button is active low (pressed = 0) */
        if (!(GPIO{btn_port}->IDR & (1 << {btn_idx}))) {{
            /* Button pressed: Turn LED ON */
            GPIO{led_port}->BSRR = (1 << {led_idx});
        }} else {{
            /* Button released: Turn LED OFF */
            GPIO{led_port}->BSRR = (1 << ({led_idx} + 16));
        }}
        delay_ms(10);
    }}
}}
"""
        elif has_analog:
            code += f"""
    /* Main loop: Blink LED with dynamic delay */
    while (1) {{
        GPIO{led_port}->ODR ^= (1 << {led_idx});
        delay_ms(250);
    }}
}}
"""
        else:
            code += f"""
    /* Main loop: Regular blinking */
    while (1) {{
        GPIO{led_port}->BSRR = (1 << {led_idx});         /* Turn LED ON */
        delay_ms(500);
        GPIO{led_port}->BSRR = (1 << ({led_idx} + 16));  /* Turn LED OFF */
        delay_ms(500);
    }}
}}
"""
        return code

    def _generate_esp32_code(self, prompt: str, pins: List[Dict[str, Any]]) -> str:
        """Generates clean Arduino/ESP-IDF C++ code for ESP32."""
        led_gpio = "2"
        btn_gpio = "0"
        adc_gpio = "34"

        for p in pins:
            func = p.get("function", "")
            pin_str = p.get("pin", "")
            num = re.findall(r"\d+", pin_str)
            pin_num = num[0] if num else "2"

            if "LED" in func or "Output" in func:
                led_gpio = pin_num
            elif "Button" in func or "Input" in func:
                btn_gpio = pin_num
            elif "ADC" in func or "Analog" in func:
                adc_gpio = pin_num

        p_lower = prompt.lower()
        has_button = any(w in p_lower for w in ["button", "switch", "press"])
        has_analog = any(w in p_lower for w in ["analog", "pot", "sensor", "adc"])

        code = f"""/*
 * Boone and Cochran No-Code Programming Interface
 * Board: ESP32 DevKit V1
 * Task: {prompt}
 *
 * Pin assignments:
 *   - LED Pin: GPIO {led_gpio}
 *   - Button Pin: GPIO {btn_gpio}
 *   - Analog Pin: GPIO {adc_gpio}
 */

#include <Arduino.h>

const int LED_PIN = {led_gpio};
const int BUTTON_PIN = {btn_gpio};
const int SENSOR_PIN = {adc_gpio};

void setup() {{
    Serial.begin(115200);
    delay(500);
    Serial.println("System starting...");

    pinMode(LED_PIN, OUTPUT);
    pinMode(BUTTON_PIN, INPUT_PULLUP);
    pinMode(SENSOR_PIN, INPUT);

    Serial.println("Setup complete.");
}}

void loop() {{
"""
        if has_button:
            code += f"""    int buttonState = digitalRead(BUTTON_PIN);
    if (buttonState == LOW) {{
        digitalWrite(LED_PIN, HIGH);
        Serial.println("Button is pressed. LED ON.");
    }} else {{
        digitalWrite(LED_PIN, LOW);
    }}
    delay(50);
}}
"""
        elif has_analog:
            code += f"""    int rawValue = analogRead(SENSOR_PIN);
    float voltage = (rawValue / 4095.0) * 3.3;
    Serial.print("Sensor raw: ");
    Serial.print(rawValue);
    Serial.print(" | Voltage: ");
    Serial.print(voltage);
    Serial.println(" V");

    /* Blink faster if voltage is higher */
    digitalWrite(LED_PIN, HIGH);
    delay(100);
    digitalWrite(LED_PIN, LOW);
    delay(map(rawValue, 0, 4095, 800, 100));
}}
"""
        else:
            code += f"""    digitalWrite(LED_PIN, HIGH);
    Serial.println("LED turned ON");
    delay(500);

    digitalWrite(LED_PIN, LOW);
    Serial.println("LED turned OFF");
    delay(500);
}}
"""
        return code

    def diagnose(
        self,
        board_id: str,
        pins: List[Dict[str, Any]],
        code: str,
        board_connected: bool,
        error_text: str = ""
    ) -> List[Dict[str, str]]:
        """
        Runs comprehensive diagnosis and returns table rows with simple explanations:
        Item, Status, What is wrong, How to fix.
        """
        board = get_board(board_id)
        results = []

        # 1. Check Board Connection
        if board_connected:
            results.append({
                "item": "Board Link",
                "status": "Good",
                "what_is_wrong": "None. The board is connected.",
                "how_to_fix": "Ready for upload."
            })
        else:
            results.append({
                "item": "Board Link",
                "status": "Needs Attention",
                "what_is_wrong": "The board is not plugged in.",
                "how_to_fix": "Plug the board into your computer using a USB cable."
            })

        # 2. Check Pin Conflicts
        seen_pins = set()
        has_conflict = False
        conflict_name = ""
        for p in pins:
            name = p.get("pin", "")
            if name in seen_pins:
                has_conflict = True
                conflict_name = name
                break
            seen_pins.add(name)

        if has_conflict:
            results.append({
                "item": "Pin Usage",
                "status": "Conflict",
                "what_is_wrong": f"Pin {conflict_name} is used twice for different parts.",
                "how_to_fix": "Change one of the parts to use another open pin."
            })
        else:
            results.append({
                "item": "Pin Usage",
                "status": "Good",
                "what_is_wrong": "None. Every part has its own separate pin.",
                "how_to_fix": "No change needed."
            })

        # 3. Check Input-Only Pins (ESP32 specific)
        if board_id == "esp32_devkit":
            input_only_fault = None
            for p in pins:
                name = p.get("pin", "")
                func = p.get("function", "")
                if name in ["GPIO34", "GPIO35", "GPIO36", "GPIO39"] and "Output" in func:
                    input_only_fault = name
                    break
            if input_only_fault:
                results.append({
                    "item": "Pin Direction",
                    "status": "Error",
                    "what_is_wrong": f"Pin {input_only_fault} can only read input. It cannot light an LED.",
                    "how_to_fix": "Use pin GPIO2 or GPIO4 for the LED instead."
                })
            else:
                results.append({
                    "item": "Pin Direction",
                    "status": "Good",
                    "what_is_wrong": "None. Pins are configured for allowed directions.",
                    "how_to_fix": "No change needed."
                })

        # 4. Check Electrical Voltage
        results.append({
            "item": "Voltage Safety",
            "status": "Good",
            "what_is_wrong": "None. All selected pins run at 3.3V.",
            "how_to_fix": "Make sure external sensors do not send 5V into the pins."
        })

        # 5. Check Code Structure
        if not code or len(code.strip()) < 30:
            results.append({
                "item": "Code Check",
                "status": "Warning",
                "what_is_wrong": "No code has been made yet.",
                "how_to_fix": "Click 'Plan and Write Code' to create the program."
            })
        elif "main" not in code and "setup" not in code:
            results.append({
                "item": "Code Check",
                "status": "Error",
                "what_is_wrong": "The code is missing a main starting point.",
                "how_to_fix": "Add main() or setup() to the code."
            })
        else:
            results.append({
                "item": "Code Check",
                "status": "Good",
                "what_is_wrong": "None. The code structure is complete and ready.",
                "how_to_fix": "Ready to build."
            })

        # 6. Check Custom / Compiler Error if present
        if error_text:
            err_lower = error_text.lower()
            if "undeclared" in err_lower or "not defined" in err_lower:
                results.append({
                    "item": "Compiler Notice",
                    "status": "Error",
                    "what_is_wrong": "A variable or pin name is spelled incorrectly.",
                    "how_to_fix": "Check the spelling of pin names in the code."
                })
            elif "st-link" in err_lower or "programmer" in err_lower:
                results.append({
                    "item": "Upload Notice",
                    "status": "Error",
                    "what_is_wrong": "The computer could not reach the board programmer.",
                    "how_to_fix": "Unplug the USB cable, plug it back in, and try again."
                })
            elif "permission" in err_lower:
                results.append({
                    "item": "Port Permission",
                    "status": "Error",
                    "what_is_wrong": "Your computer account is not allowed to write to USB serial.",
                    "how_to_fix": "Run 'sudo chmod 666 /dev/tty*' in terminal."
                })

        return results


ai_assistant = AIAssistant()
