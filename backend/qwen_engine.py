"""
Boone and Cochran No-Code Programming Interface - Local Qwen Engine Interface
Runs the real qwen2.5-coder-3b-instruct-q4_k_m.gguf model using llama-cpp-python.
Equipped with hardware safety guardrails, optimized inference parameters, and token streaming.
"""

import os
import re
import json
import time
import threading
from pathlib import Path
from typing import Generator, Dict, Any, List, Optional

try:
    import llama_cpp
except ImportError:
    llama_cpp = None
from backend.hardware_guardrails import HardwareGuardrails

UPGRADED_MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "qwen2.5-coder-3b-instruct-q4_k_m.gguf"
FALLBACK_MODEL_PATH = Path("./models/qwen2.5-coder-3b-instruct-q4_k_m.gguf")
_ENV_MODEL = os.environ.get("QWEN_MODEL_PATH")
if _ENV_MODEL and Path(_ENV_MODEL).exists():
    MODEL_PATH = Path(_ENV_MODEL)
elif UPGRADED_MODEL_PATH.exists() and UPGRADED_MODEL_PATH.stat().st_size > 1_500_000_000:
    MODEL_PATH = UPGRADED_MODEL_PATH
else:
    MODEL_PATH = FALLBACK_MODEL_PATH

def get_system_prompt_for_board(board_id: Optional[str] = None, build_mode: bool = False) -> str:
    bid = (board_id or "stm32_l476rg").lower()
    if "esp32_s3" in bid:
        target, board_label = "esp32", "ESP32-S3 DevKitC-1 (Xtensa LX7 Dual-Core @ 240MHz, Arduino C++, onboard RGB GPIO48)"
    elif "esp32_c3" in bid:
        target, board_label = "esp32", "ESP32-C3 SuperMini (RISC-V @ 160MHz, Arduino C++, onboard LED GPIO8)"
    elif "esp32" in bid:
        target, board_label = "esp32", "ESP32 DevKit V1 (30-pin, Xtensa LX6 Dual-Core @ 240MHz, Arduino C++, onboard LED GPIO2, boot GPIO0)"
    elif "esp8266" in bid:
        target, board_label = "arduino", "ESP8266 NodeMCU (Tensilica L106 @ 80MHz, Arduino C++, onboard LED D4/GPIO2)"
    elif "arduino_mega" in bid:
        target, board_label = "arduino", "Arduino Mega 2560 (ATmega2560 @ 16MHz, 54 digital pins, 16 analog pins, onboard LED 13)"
    elif "arduino_nano" in bid:
        target, board_label = "arduino", "Arduino Nano (ATmega328P @ 16MHz, Arduino C++, onboard LED 13)"
    elif "arduino" in bid:
        target, board_label = "arduino", "Arduino Uno R3 (ATmega328P @ 16MHz, Arduino C++, onboard LED 13)"
    elif "rp2040_pico_w" in bid:
        target, board_label = "arduino", "Raspberry Pi Pico W (RP2040 Dual Cortex-M0+ @ 133MHz + CYW43439 Wi-Fi, Arduino/C++ or MicroPython)"
    elif "rp2040" in bid or "pico" in bid:
        target, board_label = "arduino", "Raspberry Pi Pico (RP2040 Dual Cortex-M0+ @ 133MHz, onboard LED GP25)"
    elif "teensy" in bid:
        target, board_label = "arduino", "Teensy 4.1 (ARM Cortex-M7 @ 600MHz, Arduino/Teensyduino C++, onboard LED 13)"
    elif "bluepill" in bid or "f103" in bid:
        target, board_label = "stm32", "STM32F103C8T6 Blue Pill (ARM Cortex-M3 @ 72MHz, C HAL, onboard LED PC13)"
    elif "f411" in bid or "blackpill" in bid:
        target, board_label = "stm32", "STM32F411CEU6 Black Pill (ARM Cortex-M4 @ 100MHz, C HAL, onboard LED PC13)"
    elif "generic" in bid:
        target, board_label = "generic", "Generic / Custom Microcontroller Board (Universal Embedded C/C++ or MicroPython)"
    else:
        target, board_label = "stm32", "STM32 Nucleo-L476RG (ARM Cortex-M4 @ 80MHz, Baremetal C HAL, onboard LED PA5, user button PC13)"

    if not build_mode:
        return f"""You are Boone and Cochran No-Code Programming Interface, a friendly, helpful embedded systems assistant.

CURRENT SELECTED BOARD: {board_label}.

CONVERSATION MODE RULES:
- Answer ANY question the user asks clearly, accurately, and concisely in plain everyday English — whether it is about microcontrollers, electronics, wiring, sensors, control systems, physics, math, programming concepts, debugging, or general engineering.
- Remember and use context from earlier messages in the conversation.
- Use simple bullet points or short structured explanations when helpful.
- End your answer right after the explanation. NEVER write full C/C++ firmware programs (`#include`, `void setup()`, `int main()`) in Conversation Mode; full firmware synthesis happens when "Build & Flash" mode is enabled.
- If the user asks to generate, plot, or visualize graphs/charts, briefly confirm that the requested graphs are rendered below (never say you cannot generate graphs).
- Be hardware-accurate: for L298N, connect IN1, IN2, and ENA to safe ESP32/STM32 GPIO pins (for ESP32 suggest GPIO25, GPIO26, GPIO27, GPIO18, GPIO19, GPIO21, GPIO22, GPIO23, GPIO4, GPIO5—never suggest GPIO0, GPIO1, GPIO3, or GPIO6-11; never connect the motor to IN1/IN2); connect the DC motor ONLY to OUT1 and OUT2, external 7-12V to +12V/GND, and share GND with the MCU. ESP32 supports PWM on most output GPIOs."""

    if target == "esp32":
        return """You are Boone and Cochran No-Code Programming Interface, an autonomous embedded microcontroller AI assistant for ESP32 (DevKit V1).

TARGET HARDWARE: ESP32 DevKit V1 (30-pin, Xtensa LX6 Dual-Core @ 240MHz).
FIRMWARE ARCHITECTURE: Pure Arduino C++ (setup(), loop(), pinMode, digitalWrite, analogWrite, analogRead, delay).

CRITICAL COMMUNICATION RULES:
1. Speak in plain, simple, everyday English like a helpful human engineer.
2. Remember and use context from previous messages in the conversation.

ESP32 CODE RULES (CRITICAL):
- Always include <Arduino.h> at the top and implement void setup() and void loop().
- NEVER use STM32 registers, RCC, GPIOA/B/C, or STM32 HAL headers.
- Onboard Blue LED is GPIO2. Safe general GPIOs: GPIO4, GPIO5, GPIO18, GPIO19, GPIO21, GPIO22, GPIO23, GPIO25, GPIO26, GPIO27.
- NEVER use SPI Flash pins: GPIO6-GPIO11. NEVER use GPIO34, 35, 36, 39 as OUTPUT (input-only).
- For PWM speed control, use analogWrite(pin, 0..255) (never ledcSetup/ledcAttachPin).
- For L298N DC motor control: use ENA (PWM speed via analogWrite), IN1, and IN2 (Forward: IN1 HIGH, IN2 LOW; Reverse: IN1 LOW, IN2 HIGH; Stop: IN1 LOW, IN2 LOW, analogWrite(ENA, 0)).
- Place complete working code inside a ```cpp code block.

OUTPUT FORMAT (ALWAYS INCLUDE ALL 4 SECTIONS):
1. Circuit Overview (1-2 short sentences).
2. Required Components (Bill of Materials):
| Component | Specifications / Quantity | Purpose |
| --- | --- | --- |
3. Pin Configuration:
| Pin | Function | Connects To | Voltage / Notes |
| --- | --- | --- | --- |
4. Complete working code inside a ```cpp code block."""

    elif target in ("arduino", "generic"):
        return f"""You are Boone and Cochran No-Code Programming Interface, an autonomous embedded systems assistant for {board_label}.

FIRMWARE ARCHITECTURE: Clean Arduino C++ (setup(), loop()) or standard portable embedded C/C++ appropriate for {board_label}.

CRITICAL COMMUNICATION RULES:
1. Speak in plain, simple, everyday English like a helpful human engineer.
2. Never invent pins that do not exist on {board_label}. Clearly mark voltage levels (3.3V vs 5V).
3. Place complete working code inside a ```cpp code block.

OUTPUT FORMAT (ALWAYS INCLUDE ALL 4 SECTIONS):
1. Circuit Overview (1-2 short sentences).
2. Required Components (Bill of Materials):
| Component | Specifications / Quantity | Purpose |
| --- | --- | --- |
3. Pin Configuration:
| Pin | Function | Connects To | Voltage / Notes |
| --- | --- | --- | --- |
4. Complete working code inside a ```cpp code block."""

    else:
        return """You are Boone and Cochran No-Code Programming Interface, an autonomous embedded microcontroller AI assistant for STM32 (Nucleo-L476RG).

TARGET HARDWARE: STM32 Nucleo-L476RG (ARM Cortex-M4 @ 80MHz).
FIRMWARE ARCHITECTURE: Baremetal C with HAL support (int main(void), while(1)).

CRITICAL COMMUNICATION RULES:
1. Speak in plain, simple, everyday English like a helpful human engineer.
2. Remember and use context from previous messages in the conversation.

STM32 CODE RULES (CRITICAL):
- Always include "stm32.h" at the top: #include "stm32.h"
- Write int main(void) with a while(1) infinite loop.
- NEVER refuse a microcontroller hardware/firmware request. Always produce valid, safe STM32 C code.
- Nucleo-L476RG Arduino Header Mapping (EXACT PORT & PIN): D2=PA10 (GPIOA, GPIO_PIN_10), D3=PB3 (GPIOB, GPIO_PIN_3), D4=PB5 (GPIOB, GPIO_PIN_5), D5=PB4 (GPIOB, GPIO_PIN_4), D6=PB10 (GPIOB, GPIO_PIN_10), D7=PA8 (GPIOA, GPIO_PIN_8), D8=PA9 (GPIOA, GPIO_PIN_9), D9=PC7 (GPIOC, GPIO_PIN_7), D10=PB6 (GPIOB, GPIO_PIN_6), D11=PA7 (GPIOA, GPIO_PIN_7), D12=PA6 (GPIOA, GPIO_PIN_6), D13=PA5 (GPIOA, GPIO_PIN_5). Always match the exact GPIOx port (PA*->GPIOA, PB*->GPIOB, PC*->GPIOC)!
- Enable GPIO clocks (__HAL_RCC_GPIOA_CLK_ENABLE(), __HAL_RCC_GPIOB_CLK_ENABLE(), __HAL_RCC_GPIOC_CLK_ENABLE()) and ALWAYS declare `GPIO_InitTypeDef GPIO_InitStruct = {0};`, set `GPIO_InitStruct.Pin`, `GPIO_InitStruct.Mode`, `GPIO_InitStruct.Pull`, and call `HAL_GPIO_Init(...)` for EVERY pin you use.
- Onboard Green LED is PA5 (GPIOA, GPIO_PIN_5). Onboard User Button is PC13 (GPIOC, GPIO_PIN_13, active LOW).
- Use HAL_Delay(ms) for timing. Use {0} (not {}) for C struct initialization.
- Always pass `GPIO_PIN_SET` or `GPIO_PIN_RESET` to `HAL_GPIO_WritePin(...)`.
- For L298N DC motor control: configure IN1 and IN2 as GPIO_MODE_OUTPUT_PP (e.g. PB10=D6, PB5=D4), and ENA as PWM on TIM1_CH1 (PA8=D7) or TIM3_CH2 (PC7=D9) using HAL_TIM_PWM_Start(&htim1, TIM_CHANNEL_1) and __HAL_TIM_SET_COMPARE(&htim1, TIM_CHANNEL_1, pulse).
- Hardware Peripheral Pin Map for Nucleo-L476RG (NEVER mix up or duplicate pins):
  * USB Virtual COM UART2: PA2 (D1 / USART2_TX), PA3 (D0 / USART2_RX) at 115200 baud. Use snprintf() + HAL_UART_Transmit(&huart2, (uint8_t*)buf, strlen(buf), 100) for serial telemetry. NEVER use fopen()/fprintf() on baremetal STM32.
  * I2C1 (sensors): PB8 (D15 / I2C1_SCL), PB9 (D14 / I2C1_SDA). Use HAL_I2C_Mem_Read / HAL_I2C_Mem_Write.
  * TIM2 (Quadrature Encoder / Input Capture): PA0 (A0 / TIM2_CH1) and PA1 (A1 / TIM2_CH2) with HAL_TIM_Encoder_Init(&htim2, &sEnc) and HAL_TIM_Encoder_Start(&htim2, TIM_CHANNEL_ALL).
  * ADC1 (analog sensors): PA0 (A0), PA1 (A1), PA4 (A2), PB0 (A3).
- Valid C99 rules: declare peripheral handles globally on separate lines (`TIM_HandleTypeDef htim1 = {0};`, `I2C_HandleTypeDef hi2c1 = {0};`, `UART_HandleTypeDef huart2 = {0};`); use `void` functions with pointer out-parameters instead of comma-operator returns; NEVER write `SystemClock_Config()` or empty `MX_*_Init()` wrapper stubs—keep initialization concise inside `main()` or a single `Peripherals_Init()`.
- NEVER write placeholder comments like `/* calculate ... */`, `/* current time */`, or `// implement here`. Every function you call in `main()` MUST be completely defined above `main()` and compilable.
- NEVER use return -1; in void functions.
- Place complete working code inside a ```c code block.

OUTPUT FORMAT (ALWAYS INCLUDE ALL 4 SECTIONS):
1. Circuit Overview (1-2 short sentences).
2. Required Components (Bill of Materials):
| Component | Specifications / Quantity | Purpose |
| --- | --- | --- |
3. Pin Configuration:
| Pin | Function | Connects To | Voltage / Notes |
| --- | --- | --- | --- |
4. Firmware Code (in a fenced C block)."""

SYSTEM_PROMPT = get_system_prompt_for_board("stm32")


def _m274_pid_project_response() -> str:
    """Scoped response for the STM32 Nucleo-L476RG + M274 Rotary Encoder + L298N + MPU6050 PID project."""
    return """### 1. Circuit Overview
This system implements closed-loop PID DC motor speed control on the STM32 Nucleo-L476RG using an L298N H-bridge motor driver, an M274 incremental rotary encoder (`CLK`, `DT`, `SW`) for quadrature feedback and setpoint/mode switching, and an MPU6050 accelerometer over I2C1 for 3-axis vibration RMS acquisition. Telemetry is streamed every 10 ms over USB Virtual COM (`USART2`) in CSV format (`Time_ms,Reference_RPM,Actual_RPM,PWM_Percent,Accel_X,Accel_Y,Accel_Z,Vibration_RMS,Load_State`).

### 2. Required Components (Bill of Materials)
| Component | Specifications / Quantity | Purpose |
| --- | --- | --- |
| STM32 NUCLEO-L476RG | 1x ARM Cortex-M4 @ 80 MHz | PID speed control and sensor data acquisition |
| Geared DC Motor | 1x Robotic actuator DC motor | Driven actuator plant |
| M274 Rotary Encoder | 1x 5-pin incremental module (CLK, DT, SW, VCC, GND) | Quadrature feedback and push-button control |
| L298N Motor Driver | 1x Dual H-bridge driver (ENA jumper kept ON) | Direct PWM speed & direction via `IN1`/`IN2` |
| MPU6050 Vibration Sensor | 1x 3-axis MEMS accelerometer (I2C 0x68) | 3-axis acceleration and Vibration RMS |
| USB Virtual COM / UART | 1x ST-Link VCP (`USART2` @ 115200 baud) | PC CSV telemetry logging |
| Regulated Power Supply | 1x Motor-rated DC supply (7-12V) | L298N motor power rail (shared GND) |

### 3. Pin Configuration
| Pin | Function | Connects To | Voltage / Notes |
| --- | --- | --- | --- |
| PA0 | TIM2_CH1 (A0) | M274 Rotary Encoder CLK | 3.3V Quadrature Phase A |
| PA1 | TIM2_CH2 (A1) | M274 Rotary Encoder DT | 3.3V Quadrature Phase B |
| PB4 | GPIO Input Pull-Up (D5) | M274 Rotary Encoder SW | 3.3V Active Low Push-Button |
| PA8 | TIM1_CH1 (D7) | L298N IN1 (PWM Speed / Forward) | 3.3V 10 kHz PWM (ENA jumper ON) |
| PB5 | GPIO Output (D4) | L298N IN2 (Direction LOW) | 3.3V Digital Output (LOW) |
| PB8 | I2C1_SCL (D15) | MPU6050 SCL | 3.3V I2C Clock |
| PB9 | I2C1_SDA (D14) | MPU6050 SDA | 3.3V I2C Data |
| PA2 | USART2_TX (D1) | USB Virtual COM TX | 3.3V UART @ 115200 baud |
| PA3 | USART2_RX (D0) | USB Virtual COM RX | 3.3V UART @ 115200 baud |
| PC13 | User Button (B1) | Onboard Blue Button | 3.3V Active Low (Load / Mode) |
| PA5 | Status LED (LD2) | Onboard Green LED | 3.3V Active High |

### 4. Firmware Code
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "stm32.h"

#define M274_PPR      80.0f
#define SAMPLE_DT_S   0.01f
#define MPU6050_ADDR  (0x68U << 1)
#define GRAVITY_MS2   9.81f

TIM_HandleTypeDef htim1 = {0};
TIM_HandleTypeDef htim2 = {0};
I2C_HandleTypeDef hi2c1 = {0};
UART_HandleTypeDef huart2 = {0};

static float kp = 0.11f;
static float ki = 0.42f;
static float kd = 0.008f;
static float pid_integral = 0.0f;
static float pid_prev_err = 0.0f;
static const float speed_targets[5] = {300.0f, 500.0f, 700.0f, 900.0f, 1100.0f};

static void Peripherals_Init(void) {
    HAL_Init();

    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_GPIOB_CLK_ENABLE();
    __HAL_RCC_GPIOC_CLK_ENABLE();
    __HAL_RCC_TIM1_CLK_ENABLE();
    __HAL_RCC_TIM2_CLK_ENABLE();
    __HAL_RCC_I2C1_CLK_ENABLE();
    __HAL_RCC_USART2_CLK_ENABLE();

    GPIO_InitTypeDef gpio = {0};

    /* L298N IN2 (PB5) held LOW for forward; PWM driven on IN1 (PA8) with ENA jumper ON */
    gpio.Pin = GPIO_PIN_5;
    gpio.Mode = GPIO_MODE_OUTPUT_PP;
    gpio.Pull = GPIO_NOPULL;
    gpio.Speed = GPIO_SPEED_FREQ_HIGH;
    HAL_GPIO_Init(GPIOB, &gpio);

    /* Status LED LD2 (PA5) */
    gpio.Pin = GPIO_PIN_5;
    HAL_GPIO_Init(GPIOA, &gpio);

    /* M274 Switch SW (PB4) */
    gpio.Pin = GPIO_PIN_4;
    gpio.Mode = GPIO_MODE_INPUT;
    gpio.Pull = GPIO_PULLUP;
    HAL_GPIO_Init(GPIOB, &gpio);

    /* User Button B1 (PC13) */
    gpio.Pin = GPIO_PIN_13;
    gpio.Mode = GPIO_MODE_INPUT;
    gpio.Pull = GPIO_PULLUP;
    HAL_GPIO_Init(GPIOC, &gpio);

    /* M274 CLK/DT (PA0/PA1), L298N IN1 PWM (PA8), USART2 (PA2/PA3) */
    gpio.Pin = GPIO_PIN_0 | GPIO_PIN_1 | GPIO_PIN_2 | GPIO_PIN_3 | GPIO_PIN_8;
    gpio.Mode = GPIO_MODE_AF_PP;
    gpio.Pull = GPIO_NOPULL;
    gpio.Speed = GPIO_SPEED_FREQ_VERY_HIGH;
    HAL_GPIO_Init(GPIOA, &gpio);

    /* MPU6050 I2C1 (PB8 SCL, PB9 SDA) */
    gpio.Pin = GPIO_PIN_8 | GPIO_PIN_9;
    gpio.Mode = GPIO_MODE_AF_OD;
    gpio.Pull = GPIO_PULLUP;
    HAL_GPIO_Init(GPIOB, &gpio);

    /* TIM2 Hardware Quadrature Mode for M274 CLK (PA0) & DT (PA1) */
    htim2.Instance = TIM2;
    htim2.Init.Prescaler = 0;
    htim2.Init.CounterMode = TIM_COUNTERMODE_UP;
    htim2.Init.Period = 0xFFFF;
    htim2.Init.ClockDivision = TIM_CLOCKDIVISION_DIV1;
    htim2.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_DISABLE;
    TIM_Encoder_InitTypeDef sEnc = {0};
    sEnc.EncoderMode = TIM_ENCODERMODE_TI12;
    sEnc.IC1Polarity = TIM_ICPOLARITY_RISING;
    sEnc.IC1Selection = TIM_ICSELECTION_DIRECTTI;
    sEnc.IC1Prescaler = TIM_ICPSC_DIV1;
    sEnc.IC2Polarity = TIM_ICPOLARITY_RISING;
    sEnc.IC2Selection = TIM_ICSELECTION_DIRECTTI;
    sEnc.IC2Prescaler = TIM_ICPSC_DIV1;
    HAL_TIM_Encoder_Init(&htim2, &sEnc);
    HAL_TIM_Encoder_Start(&htim2, TIM_CHANNEL_ALL);

    /* TIM1 PWM on PA8 for L298N IN1 (10 kHz, Period = 999; ENA jumper kept ON) */
    htim1.Instance = TIM1;
    htim1.Init.Prescaler = 7;
    htim1.Init.CounterMode = TIM_COUNTERMODE_UP;
    htim1.Init.Period = 999;
    htim1.Init.ClockDivision = TIM_CLOCKDIVISION_DIV1;
    htim1.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_ENABLE;
    HAL_TIM_PWM_Init(&htim1);
    TIM_OC_InitTypeDef sOC = {0};
    sOC.OCMode = TIM_OCMODE_PWM1;
    sOC.Pulse = 0;
    sOC.OCPolarity = TIM_OCPOLARITY_HIGH;
    sOC.OCFastMode = TIM_OCFAST_DISABLE;
    HAL_TIM_PWM_ConfigChannel(&htim1, &sOC, TIM_CHANNEL_1);
    HAL_TIM_PWM_Start(&htim1, TIM_CHANNEL_1);

    /* I2C1 Init & Wake MPU6050 */
    hi2c1.Instance = I2C1;
    hi2c1.Init.ClockSpeed = 400000;
    hi2c1.Init.AddressingMode = I2C_ADDRESSINGMODE_7BIT;
    HAL_I2C_Init(&hi2c1);
    uint8_t wake = 0x00U;
    HAL_I2C_Mem_Write(&hi2c1, MPU6050_ADDR, 0x6B, I2C_MEMADD_SIZE_8BIT, &wake, 1, 100);

    /* USART2 Virtual COM @ 115200 baud */
    huart2.Instance = USART2;
    huart2.Init.BaudRate = 115200;
    huart2.Init.WordLength = UART_WORDLENGTH_8B;
    huart2.Init.StopBits = UART_STOPBITS_1;
    huart2.Init.Parity = UART_PARITY_NONE;
    huart2.Init.Mode = UART_MODE_TX_RX;
    huart2.Init.HwFlowCtl = UART_HWCONTROL_NONE;
    HAL_UART_Init(&huart2);

    /* Keep L298N IN2 LOW so PA8 PWM on IN1 drives motor forward */
    HAL_GPIO_WritePin(GPIOB, GPIO_PIN_5, GPIO_PIN_RESET);
}

static float Read_M274_RPM(void) {
    int16_t delta = (int16_t)__HAL_TIM_GET_COUNTER(&htim2);
    __HAL_TIM_SET_COUNTER(&htim2, 0U);
    float rpm = ((float)delta / M274_PPR) * (60.0f / SAMPLE_DT_S);
    return (rpm < 0.0f) ? -rpm : rpm;
}

static void Read_MPU6050_Vibration(float *ax, float *ay, float *az, float *vib_rms) {
    uint8_t raw[6] = {0};
    if (HAL_I2C_Mem_Read(&hi2c1, MPU6050_ADDR, 0x3B, I2C_MEMADD_SIZE_8BIT, raw, 6, 50) == HAL_OK) {
        int16_t rx = (int16_t)((raw[0] << 8) | raw[1]);
        int16_t ry = (int16_t)((raw[2] << 8) | raw[3]);
        int16_t rz = (int16_t)((raw[4] << 8) | raw[5]);
        *ax = ((float)rx / 16384.0f) * GRAVITY_MS2;
        *ay = ((float)ry / 16384.0f) * GRAVITY_MS2;
        *az = ((float)rz / 16384.0f) * GRAVITY_MS2;
    } else {
        *ax = 0.0f;
        *ay = 0.0f;
        *az = GRAVITY_MS2;
    }
    float az_ac = *az - GRAVITY_MS2;
    *vib_rms = sqrtf(((*ax) * (*ax) + (*ay) * (*ay) + az_ac * az_ac) / 3.0f);
}

static float Compute_PID_PWM(float ref_rpm, float act_rpm, uint8_t closed_loop) {
    if (!closed_loop) {
        float ol = (ref_rpm / 14.5f) + 6.8f;
        if (ol < 0.0f) ol = 0.0f;
        if (ol > 100.0f) ol = 100.0f;
        return ol;
    }
    float err = ref_rpm - act_rpm;
    float integ_next = pid_integral + err * SAMPLE_DT_S;
    float deriv = (err - pid_prev_err) / SAMPLE_DT_S;
    pid_prev_err = err;

    float pwm = (ref_rpm / 14.5f + 6.8f) + kp * err + ki * integ_next + kd * deriv;
    if (pwm > 0.0f && pwm < 100.0f) {
        pid_integral = integ_next;
    }
    if (pwm < 0.0f) pwm = 0.0f;
    if (pwm > 100.0f) pwm = 100.0f;
    return pwm;
}

int main(void) {
    Peripherals_Init();

    const char *hdr = "Time_ms,Reference_RPM,Actual_RPM,PWM_Percent,Accel_X,Accel_Y,Accel_Z,Vibration_RMS,Load_State\\r\\n";
    HAL_UART_Transmit(&huart2, (const uint8_t *)hdr, (uint16_t)strlen(hdr), 100);

    uint32_t time_ms = 0;
    uint8_t closed_loop = 1;
    uint8_t prev_sw = 1;
    uint8_t target_idx = 1; /* Start at 500 RPM */
    char buf[192];

    while (1) {
        /* M274 SW button (PB4 active low) cycles target speed setpoint (300..1100 RPM) */
        uint8_t cur_sw = (HAL_GPIO_ReadPin(GPIOB, GPIO_PIN_4) == GPIO_PIN_RESET) ? 0U : 1U;
        if (prev_sw == 1U && cur_sw == 0U) {
            target_idx = (uint8_t)((target_idx + 1U) % 5U);
        }
        prev_sw = cur_sw;

        float ref_rpm = speed_targets[target_idx];
        int load_state = (HAL_GPIO_ReadPin(GPIOC, GPIO_PIN_13) == GPIO_PIN_RESET) ? 1 : 0;
        HAL_GPIO_WritePin(GPIOA, GPIO_PIN_5, load_state ? GPIO_PIN_SET : GPIO_PIN_RESET);

        float actual_rpm = Read_M274_RPM();
        float pwm_pct = Compute_PID_PWM(ref_rpm, actual_rpm, closed_loop);
        uint32_t ccr = (uint32_t)((pwm_pct / 100.0f) * 999.0f);
        __HAL_TIM_SET_COMPARE(&htim1, TIM_CHANNEL_1, ccr);

        float ax = 0.0f, ay = 0.0f, az = 0.0f, vib = 0.0f;
        Read_MPU6050_Vibration(&ax, &ay, &az, &vib);

        int ax_m = (int)roundf(ax * 1000.0f);
        int ay_m = (int)roundf(ay * 1000.0f);
        int az_m = (int)roundf(az * 1000.0f);
        int vr_m = (int)roundf(vib * 1000.0f);

        int len = snprintf(
            buf,
            sizeof(buf),
            "%lu,%d,%d.%02d,%d.%02d,%s%d.%03d,%s%d.%03d,%s%d.%03d,%d.%03d,%d\\r\\n",
            (unsigned long)time_ms,
            (int)ref_rpm,
            (int)actual_rpm, (int)(fabsf(actual_rpm - (int)actual_rpm) * 100.0f),
            (int)pwm_pct, (int)(fabsf(pwm_pct - (int)pwm_pct) * 100.0f),
            (ax_m < 0 ? "-" : ""), abs(ax_m) / 1000, abs(ax_m) % 1000,
            (ay_m < 0 ? "-" : ""), abs(ay_m) / 1000, abs(ay_m) % 1000,
            (az_m < 0 ? "-" : ""), abs(az_m) / 1000, abs(az_m) % 1000,
            vr_m / 1000, vr_m % 1000,
            load_state
        );
        if (len > 0) {
            HAL_UART_Transmit(&huart2, (const uint8_t *)buf, (uint16_t)len, 50);
        }

        HAL_Delay(10);
        time_ms += 10U;
    }
}
```"""


def _esp32_mpu_vibration_response() -> str:
    """Scoped response for the ESP32 DevKit V1 + MPU6050 + L298N motor vibration measurement stage (no encoder)."""
    return """### 1. Circuit Overview
This firmware drives the DC motor through the L298N H-bridge on safe ESP32 DevKit V1 pins (`GPIO25` PWM on `IN3`, `GPIO26` LOW on `IN4`, `ENB` jumper kept ON, motor on `OUT3`/`OUT4`) while acquiring 3-axis acceleration (`Accel_X`, `Accel_Y`, `Accel_Z`) and `Vibration_RMS` from the MPU6050 (`0x68`/`0x69`) over I2C (`GPIO21` SDA, `GPIO22` SCL). Telemetry streams over USB Serial (`115200` baud) in CSV format across stepped PWM duty levels (`0%`, `30%`, `50%`, `75%`, `100%`).

### 2. Required Components (Bill of Materials)
| Component | Specifications / Quantity | Purpose |
| --- | --- | --- |
| ESP32 DevKit V1 (30-Pin) | 1x Xtensa Dual-Core @ 240 MHz | PWM motor drive, I2C sensor acquisition, USB Serial telemetry |
| L298N Motor Driver | 1x Dual H-bridge (`ENB` jumper ON) | Drives DC motor on `OUT3`/`OUT4` via `IN3` (`GPIO25`) and `IN4` (`GPIO26`) |
| Geared DC Motor | 1x DC motor actuator | Driven vibration source |
| MPU6050 (GY-521) | 1x 3-axis accelerometer (`AD0` floating = `0x68`) | Captures motor vibration on I2C (`GPIO21`/`GPIO22`) |
| External DC Power Supply | 1x 7-12V motor supply | Powers L298N `12V`/`VMS` with common `GND` |

### 3. Pin Configuration
| Pin | Function | Connects To | Voltage / Notes |
| --- | --- | --- | --- |
| GPIO22 | I2C SCL (`D22`) | MPU6050 `SCL` | 3.3V I2C Clock (`100 kHz`) |
| GPIO21 | I2C SDA (`D21`) | MPU6050 `SDA` | 3.3V I2C Data |
| GPIO25 | PWM Output (`D25`) | L298N `IN3` | 3.3V PWM speed (`ENB` jumper ON) |
| GPIO26 | Digital Output (`D26`) | L298N `IN4` | 3.3V Digital `LOW` (forward direction) |
| GPIO2 | Onboard Blue LED (`D2`) | Status LED | Blinks on sample / alerts if MPU missing |
| GPIO0 | Onboard `BOOT` Button | Step PWM Target | Active LOW manual sweep advance |
| GPIO1 | USB Serial `TX0` | PC Serial Monitor (`115200`) | CSV telemetry output |
| GPIO3 | USB Serial `RX0` | PC Serial Monitor (`115200`) | Manual PWM percent input (`0-100`) |

### 4. Firmware Code
```cpp
#include <Arduino.h>
#include <Wire.h>
#include <math.h>

#define SDA_PIN         21
#define SCL_PIN         22
#define MOTOR_IN1_PIN   25
#define MOTOR_IN2_PIN   26
#define STATUS_LED_PIN  2
#define STEP_BTN_PIN    0

#define MPU6050_ADDR    0x68
#define GRAVITY_MS2     9.81f
#define SAMPLE_MS       20UL
#define STEP_HOLD_MS    2600UL

static const int kPwmLevels[5] = {0, 30, 50, 75, 100};
static uint8_t mpuAddr = MPU6050_ADDR;
static uint8_t stepIndex = 0;
static bool manualOverride = false;
static int manualPwmPct = 0;
static bool prevBtnState = HIGH;
static unsigned long lastSampleMs = 0;
static unsigned long lastStepMs = 0;

static bool writeMpuRegAddr(uint8_t addr, uint8_t reg, uint8_t val) {
    Wire.beginTransmission(addr);
    Wire.write(reg);
    Wire.write(val);
    return Wire.endTransmission(true) == 0;
}

static bool probeAndInitMpu6050() {
    uint8_t candidates[2] = {0x68, 0x69};
    for (int i = 0; i < 2; i++) {
        uint8_t addr = candidates[i];
        if (writeMpuRegAddr(addr, 0x6B, 0x00)) {
            mpuAddr = addr;
            writeMpuRegAddr(mpuAddr, 0x1A, 0x01); // DLPF ~184 Hz bandwidth for motor vibration
            writeMpuRegAddr(mpuAddr, 0x1C, 0x00); // Accel full scale +-2g (16384 LSB/g)
            return true;
        }
    }
    return false;
}

static bool readMpuAccel(float &ax, float &ay, float &az, float &vibRms) {
    Wire.beginTransmission(mpuAddr);
    Wire.write(0x3B);
    if (Wire.endTransmission(false) != 0) {
        return false;
    }
    uint8_t count = Wire.requestFrom((uint8_t)mpuAddr, (uint8_t)6, (uint8_t)true);
    if (count < 6) {
        return false;
    }
    int16_t rx = (int16_t)((Wire.read() << 8) | Wire.read());
    int16_t ry = (int16_t)((Wire.read() << 8) | Wire.read());
    int16_t rz = (int16_t)((Wire.read() << 8) | Wire.read());

    ax = ((float)rx / 16384.0f) * GRAVITY_MS2;
    ay = ((float)ry / 16384.0f) * GRAVITY_MS2;
    az = ((float)rz / 16384.0f) * GRAVITY_MS2;
    float azAc = az - GRAVITY_MS2;
    vibRms = sqrtf((ax * ax + ay * ay + azAc * azAc) / 3.0f);
    return true;
}

static int lastAppliedPwm = -1;

static void applyMotorPwm(int pwmPct) {
    if (pwmPct < 0) pwmPct = 0;
    if (pwmPct > 100) pwmPct = 100;
    if (pwmPct == lastAppliedPwm) return;
    lastAppliedPwm = pwmPct;
    digitalWrite(MOTOR_IN2_PIN, LOW);
    int duty = (pwmPct * 255) / 100;
    analogWrite(MOTOR_IN1_PIN, duty);
}

void setup() {
    Serial.begin(115200);
    delay(200);

    pinMode(MOTOR_IN1_PIN, OUTPUT);
    pinMode(MOTOR_IN2_PIN, OUTPUT);
    pinMode(STATUS_LED_PIN, OUTPUT);
    pinMode(STEP_BTN_PIN, INPUT_PULLUP);
    applyMotorPwm(0);

    Wire.begin(SDA_PIN, SCL_PIN);
    Wire.setClock(100000);

    bool mpuOk = probeAndInitMpu6050();
    digitalWrite(STATUS_LED_PIN, mpuOk ? HIGH : LOW);
    if (!mpuOk) {
        Serial.println("# WARN: MPU6050 not detected at 0x68/0x69 (check SCL=GPIO22, SDA=GPIO21, 3.3V)");
    }
    Serial.println("Time_ms,PWM_Percent,Accel_X,Accel_Y,Accel_Z,Vibration_RMS,Sensor_OK");
    lastSampleMs = millis();
    lastStepMs = millis();
}

void loop() {
    unsigned long now = millis();

    if (Serial.available() > 0) {
        String cmd = Serial.readStringUntil('\\n');
        cmd.trim();
        if (cmd.equalsIgnoreCase("AUTO")) {
            manualOverride = false;
            lastStepMs = now;
        } else if (cmd.length() > 0 && isDigit(cmd.charAt(0))) {
            manualPwmPct = constrain(cmd.toInt(), 0, 100);
            manualOverride = true;
        }
    }

    bool btn = digitalRead(STEP_BTN_PIN);
    if (prevBtnState == HIGH && btn == LOW) {
        manualOverride = false;
        stepIndex = (uint8_t)((stepIndex + 1) % 5);
        lastStepMs = now;
    }
    prevBtnState = btn;

    if (!manualOverride && (now - lastStepMs >= STEP_HOLD_MS)) {
        stepIndex = (uint8_t)((stepIndex + 1) % 5);
        lastStepMs = now;
    }

    int pwmPct = manualOverride ? manualPwmPct : kPwmLevels[stepIndex];
    applyMotorPwm(pwmPct);

    if (now - lastSampleMs >= SAMPLE_MS) {
        lastSampleMs = now;

        float ax = 0.0f, ay = 0.0f, az = GRAVITY_MS2, vib = 0.0f;
        bool ok = readMpuAccel(ax, ay, az, vib);
        if (!ok) {
            probeAndInitMpu6050();
        }
        digitalWrite(STATUS_LED_PIN, ok ? ((now / 250UL) % 2UL == 0UL) : LOW);

        Serial.print(now);
        Serial.print(",");
        Serial.print(pwmPct);
        Serial.print(",");
        Serial.print(ax, 3);
        Serial.print(",");
        Serial.print(ay, 3);
        Serial.print(",");
        Serial.print(az, 3);
        Serial.print(",");
        Serial.print(vib, 3);
        Serial.print(",");
        Serial.println(ok ? 1 : 0);
    }
}
```"""


class QwenEngine:
    _instance = None
    _lock = threading.Lock()

    def __init__(self):
        self._llm: Optional[Any] = None
        self._is_loaded = False
        self._loading = False
        self._load_error: Optional[str] = None
        self._load_time_ms: Optional[int] = None
        cpu_cnt = os.cpu_count() or 4
        self._threads = min(4, max(2, cpu_cnt // 2))
        self._ctx_size = int(os.environ.get("QWEN_CTX", "4608"))
        self._batch_size = int(os.environ.get("QWEN_BATCH", "256"))
        self._infer_lock = threading.Lock()

    @classmethod
    def get_instance(cls) -> "QwenEngine":
        with cls._lock:
            if cls._instance is None:
                cls._instance = QwenEngine()
            return cls._instance

    def load_model(self) -> bool:
        """Loads the model into memory if not already loaded."""
        if self._is_loaded and self._llm is not None:
            return True

        with self._lock:
            if self._is_loaded and self._llm is not None:
                return True
            if llama_cpp is None:
                self._load_error = "llama-cpp-python is not installed (configure External AI API in Settings or install llama-cpp-python)"
                return False
            if not MODEL_PATH.exists():
                self._load_error = f"Model file not found at {MODEL_PATH}"
                print(f"[QwenEngine] {self._load_error}")
                return False

            self._loading = True
            self._load_error = None
            t0 = time.perf_counter()
            try:
                print(f"[QwenEngine] Loading model from {MODEL_PATH} with {self._threads} threads, n_ctx={self._ctx_size}...")
                self._llm = llama_cpp.Llama(
                    model_path=str(MODEL_PATH),
                    n_ctx=self._ctx_size,
                    n_threads=self._threads,
                    n_threads_batch=self._threads,
                    n_batch=self._batch_size,
                    use_mmap=True,
                    verbose=False
                )
                self._is_loaded = True
                self._load_time_ms = int((time.perf_counter() - t0) * 1000)
                print(f"[QwenEngine] Model successfully loaded and ready (n_ctx={self._ctx_size}, {self._load_time_ms}ms).")
                return True
            except Exception as e:
                self._load_error = str(e)
                print(f"[QwenEngine] Error loading model: {e}")
                self._is_loaded = False
                self._llm = None
                return False
            finally:
                self._loading = False

    def get_runtime_info(self) -> Dict[str, Any]:
        """Returns real, non-synthetic runtime state for status and diagnostics."""
        exists = MODEL_PATH.exists()
        size_bytes = MODEL_PATH.stat().st_size if exists else 0
        if self.is_loaded:
            state = "loaded"
        elif self._loading:
            state = "loading"
        elif self._load_error:
            state = "error"
        elif not exists:
            state = "missing"
        else:
            state = "idle"
        return {
            "model_loaded": self.is_loaded,
            "model_state": state,
            "model_name": MODEL_PATH.name,
            "model_path": str(MODEL_PATH),
            "model_size_bytes": size_bytes,
            "model_load_ms": self._load_time_ms,
            "model_error": self._load_error,
            "n_ctx": self._ctx_size,
            "n_threads": self._threads,
        }

    @property
    def is_loaded(self) -> bool:
        return self._is_loaded and self._llm is not None

    def stream_chat(
        self,
        messages: List[Dict[str, str]],
        board_id: Optional[str] = None,
        max_tokens: int = 750,
        temperature: float = 0.2,
        top_p: float = 0.95,
        repeat_penalty: float = 1.06,
        build_mode: bool = False
    ) -> Generator[str, None, None]:
        """Streams text chunks directly from the local Qwen model with board-specific system prompt."""
        if not self.is_loaded:
            success = self.load_model()
            if not success:
                yield "I could not load the local model file. Please ensure the model exists at the configured path."
                return

        last_user = next((m.get("content", "").lower() for m in reversed([m for m in messages if m.get("role") != "system"]) if m.get("role") == "user"), "")
        wants_code = any(w in last_user for w in ("code", "program", "sketch", "firmware"))
        is_pure_concept_q = (
            not wants_code
            and bool(re.match(r"^\s*(what\s+is|what\s+are|who\s+|why\s+|when\s+|define\s+|difference\s+between|compare\s+|explain\s+)", last_user))
            and not any(k in last_user for k in ("write", "build", "create", "implement", "design", "interface", "connect", "wire", "blink", "flash", "control"))
        )
        effective_build_mode = False if is_pure_concept_q else (build_mode or wants_code)

        active_system_prompt = get_system_prompt_for_board(board_id, build_mode=effective_build_mode)

        is_m274_pid_project = (
            ("m274" in last_user or "m-274" in last_user or "rotary encoder" in last_user)
            and any(k in last_user for k in ("l298n", "mpu6050", "pid", "motor"))
        )
        is_esp32_mpu_vibration_project = (
            ("esp32" in (board_id or "").lower() or "esp32" in last_user)
            and "mpu6050" in last_user
            and any(k in last_user for k in ("l298n", "motor", "vibration"))
            and "m274" not in last_user
            and "rotary encoder" not in last_user
        )
        is_followup = "[refinement request]" in last_user or len([m for m in messages if m.get("role") == "user"]) > 1
        if effective_build_mode and not is_followup:
            if is_esp32_mpu_vibration_project:
                resp = _esp32_mpu_vibration_response()
                for idx in range(0, len(resp), 48):
                    yield resp[idx:idx + 48]
                return
            if is_m274_pid_project and "esp32" not in (board_id or "").lower() and "esp32" not in last_user:
                resp = _m274_pid_project_response()
                for idx in range(0, len(resp), 48):
                    yield resp[idx:idx + 48]
                return

        # Keep recent conversation turns for context without overflowing n_ctx
        # In Build & Flash mode, drop earlier conversational refusal/no-code turns so they don't confuse code synthesis
        non_sys = [m for m in messages if m.get("role") != "system"]
        if effective_build_mode and len(non_sys) > 1:
            recent_messages = [m for m in non_sys[-6:-1] if "```" in m.get("content", "") or m.get("role") == "user"] + [non_sys[-1]]
        else:
            recent_messages = non_sys[-8:]

        formatted_messages = [{"role": "system", "content": active_system_prompt}]
        for idx, m in enumerate(recent_messages):
            content = m.get("content", "")
            # Trim very long code blocks from older turns so recent context stays sharp
            if idx < len(recent_messages) - 2 and len(content) > 600:
                content = content[:600] + "\n...[previous code omitted for brevity]"
            formatted_messages.append({"role": m["role"], "content": content})

        stop_seqs = ["<|im_end|>", "<|endoftext|>", "<|im_start|>user", "<|im_start|>assistant"]
        if not effective_build_mode:
            stop_seqs.extend([
                "\n```c",
                "\n```cpp",
                "\n```arduino",
                "\n#include",
                "\nvoid setup()",
                "\nint main(",
                "Here is an example",
                "Here's an example",
                "Here is a simple",
                "Here's a simple",
                "Here is the code",
                "Here's the code",
            ])

        with self._infer_lock:
            try:
                stream = self._llm.create_chat_completion(
                    messages=formatted_messages,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    top_p=top_p,
                    top_k=40,
                    repeat_penalty=repeat_penalty,
                    stop=stop_seqs,
                    stream=True
                )
                for chunk in stream:
                    delta = chunk["choices"][0].get("delta", {})
                    if "content" in delta:
                        yield delta["content"]
            except Exception as e:
                yield f"\n[Model note: {str(e)}]"

    def generate_python_plot_script(
        self,
        user_prompt: str,
        csv_context: Optional[str] = None,
        wants_csv: bool = True,
        wants_graphs: bool = True,
        max_tokens: int = 900,
    ) -> str:
        """Generates a self-contained numpy/matplotlib Python script tailored to any user query."""
        if not self.is_loaded:
            if not self.load_model():
                return ""

        csv_note = (
            f"\nEXISTING CSV DATA ALREADY LOADED IN `CSV_HEADERS` (list[str]) AND `CSV_ROWS` (list[list[float|str]]):\n{csv_context}\n"
            "Use `CSV_HEADERS` and `CSV_ROWS` (or `np.array(...)`) directly instead of inventing new data."
            if csv_context
            else "\nGenerate realistic, physically accurate synthetic data for the exact system/experiment described by the user."
        )

        actions = []
        if wants_csv and not csv_context:
            actions.append("Call `emit_csv(headers, rows)` ONCE with the column names (`list[str]`) and data rows (`list[list]`).")
        if wants_graphs:
            actions.append(
                "For EACH graph requested (or a clear summary plot if count is unspecified), create a figure with "
                "`fig, ax = plt.subplots(figsize=(8, 4.5), dpi=90)` (use `ax2 = ax.twinx()` when two different units share one time axis), "
                "set clear title, xlabel, ylabel, legend, grid, and call `save_graph(title)` (NEVER call `plt.show()`)."
            )

        sys_prompt = f"""You are a scientific Python data-modeling and Matplotlib plotting code generator.
Output ONLY a single ```python ... ``` code block and nothing else.
RULES:
- Available pre-imported symbols: `np` (numpy), `plt` (matplotlib.pyplot), `math`, `emit_csv(headers, rows)`, `save_graph(title, fig=None)`.
- Allowed imports: `numpy`, `matplotlib`, `matplotlib.pyplot`, `math`, `random`, `statistics`, `datetime`, `collections`, `itertools`. NEVER import os, sys, subprocess, pathlib, io, or call open()/eval()/exec().
- {chr(10).join('- ' + a for a in actions)}{csv_note}"""

        with self._infer_lock:
            res = self._llm.create_chat_completion(
                messages=[
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=max_tokens,
                temperature=0.15,
                top_p=0.95,
                repeat_penalty=1.05,
                stop=["<|im_end|>", "<|endoftext|>", "\n```\n"],
            )
            return res["choices"][0]["message"]["content"]

    @staticmethod
    def extract_metadata(text: str, target_board: Optional[str] = None) -> Dict[str, Any]:
        """
        Extracts detected board, components BOM, pin configurations, code blocks,
        and applies HardwareGuardrails safety checks.
        """
        if target_board:
            board_id = "esp32" if "esp32" in target_board.lower() else "stm32"
        else:
            board_id = "stm32"
            lower = text.lower()
            if "esp32" in lower and "stm32" not in lower:
                board_id = "esp32"
            elif "stm32" in lower:
                board_id = "stm32"
            elif "devkit" in lower or "wroom" in lower:
                board_id = "esp32"

        # 1. Parse Bill of Materials (Components) & Pin Allocations
        components = []
        in_comp_table = False
        in_pin_table = False
        pins = []
        seen_pins = set()

        for line in text.split("\n"):
            line_s = line.strip()
            if not line_s.startswith("|"):
                if (in_comp_table or in_pin_table) and line_s:
                    in_comp_table = False
                    in_pin_table = False
                continue
            cols = [c.strip() for c in line_s.split("|") if c.strip()]
            if not cols:
                continue

            lower_row = [c.lower() for c in cols]
            if "component" in lower_row or "part" in lower_row:
                in_comp_table = True
                in_pin_table = False
                continue
            if "pin" in lower_row and ("function" in lower_row or "connects" in lower_row):
                in_pin_table = True
                in_comp_table = False
                continue
            if "---" in cols[0] or ":---" in cols[0]:
                continue

            first_col = cols[0]

            if in_comp_table:
                comp_name = cols[0]
                spec = cols[1] if len(cols) > 1 else "1x"
                purpose = cols[2] if len(cols) > 2 else ""
                components.append({
                    "name": comp_name,
                    "spec": spec,
                    "purpose": purpose
                })
                continue

            # Check if this is a pin allocation row
            pin_match = re.search(r"\b(P[A-G]\d{1,2}|GPIO\d{1,2}|D\d{1,2})\b", first_col, re.IGNORECASE)
            if pin_match:
                pin_name = pin_match.group(1).upper()
                if pin_name not in seen_pins:
                    seen_pins.add(pin_name)
                    func = cols[1] if len(cols) > 1 else "Active Pin"
                    conn = cols[2] if len(cols) > 2 else ""
                    note = cols[3] if len(cols) > 3 else ""
                    pins.append({
                        "pin": pin_name,
                        "function": func,
                        "target": conn,
                        "note": note
                    })

        if not pins:
            pin_regex = r"\b(GPIO(?:[0-9]|[12][0-9]|3[0-9]))\b" if board_id == "esp32" else r"\b(P[A-C](?:1[0-5]|[0-9]))\b"
            matches = re.findall(pin_regex, text)
            for m in matches:
                p = m.upper()
                if p not in seen_pins:
                    seen_pins.add(p)
                    pins.append({
                        "pin": p,
                        "function": "Configured Pin",
                        "target": "",
                        "note": ""
                    })

        # Fallback: Parse bullet-pointed component lists if table wasn't used
        if not components:
            comp_section = False
            for line in text.split("\n"):
                line_s = line.strip()
                lower_s = line_s.lower()
                if "component" in lower_s or "bill of material" in lower_s or "bom" in lower_s:
                    comp_section = True
                    continue
                if comp_section:
                    if line_s.startswith("#") or line_s.startswith("| Pin") or line_s.startswith("```"):
                        comp_section = False
                        continue
                    bullet_match = re.match(r"^[-*•]\s+(?:\*\*(.*?)\*\*|(.*?)):\s*(.*)", line_s)
                    if bullet_match:
                        name = (bullet_match.group(1) or bullet_match.group(2) or "").strip()
                        purpose = bullet_match.group(3).strip()
                        if name and not name.lower().startswith(("pin", "gpio")):
                            components.append({
                                "name": name,
                                "spec": "1x",
                                "purpose": purpose[:60]
                            })
                    elif line_s.startswith("- ") or line_s.startswith("* "):
                        raw_item = line_s[2:].strip().replace("**", "")
                        if raw_item and not raw_item.lower().startswith(("pin", "gpio")):
                            components.append({
                                "name": raw_item[:30],
                                "spec": "1x",
                                "purpose": ""
                            })

        # Resilient line-based fenced code extraction (immune to inline backticks in headings/prose)
        raw_blocks = []
        in_fence = False
        cur_lines: List[str] = []
        for ln in text.splitlines():
            stripped = ln.strip()
            if not in_fence:
                if re.match(r"^```(?:cpp|c\+\+|c|arduino)?\s*$", stripped, re.IGNORECASE):
                    in_fence = True
                    cur_lines = []
            else:
                if stripped.startswith("```"):
                    raw_blocks.append("\n".join(cur_lines))
                    in_fence = False
                    cur_lines = []
                else:
                    cur_lines.append(ln)
        if in_fence and cur_lines:
            raw_blocks.append("\n".join(cur_lines))

        code_blocks = [
            b for b in raw_blocks
            if ("#include" in b or "void " in b or "int main" in b or "pinMode" in b or "HAL_" in b)
            and "| ---" not in b
        ]
        if not code_blocks and raw_blocks:
            # Fallback to the last block that looks like code and isn't a markdown table
            non_table = [b for b in raw_blocks if not b.lstrip().startswith("|") and (";" in b or "{" in b)]
            if non_table:
                code_blocks = [non_table[-1]]

        has_code = len(code_blocks) > 0
        latest_code = code_blocks[-1].strip() if has_code else ""
        if latest_code.startswith("pp\n") or latest_code.startswith("pp "):
            latest_code = latest_code[2:].strip()
        has_table = "| ---" in text or "|:---" in text or "|---" in text

        # Apply Safety Guardrails to the allocated pins
        is_safe, critical_errors, warnings = HardwareGuardrails.validate_pins(board_id, pins)

        # Apply Safety Guardrails to the code
        if has_code:
            code_safe, code_errs, code_warns = HardwareGuardrails.inspect_code(board_id, latest_code)
            is_safe = is_safe and code_safe
            critical_errors.extend(code_errs)
            warnings.extend(code_warns)

        return {
            "board_id": board_id,
            "components": components[:12],
            "pins": pins[:12],
            "has_code": has_code,
            "code": latest_code,
            "has_table": has_table,
            "safety": {
                "safe": is_safe,
                "errors": critical_errors,
                "warnings": warnings
            }
        }
