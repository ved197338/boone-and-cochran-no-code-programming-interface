# Boone and Cochran — No-Code Programming Interface

**Version: 2.2.0** | **License: MIT**

**Boone and Cochran — No-Code Programming Interface** is an open-source desktop application for programming and wiring microcontrollers without writing boilerplate code manually. Describe your hardware goal in plain English, and it generates parts lists, safe pin tables, firmware code, interactive board diagrams, and compiles & flashes connected boards over USB.

---

## Supported Operating Systems

- **Linux Only**: Supported on **`.deb`** and **`.rpm`** based Linux distributions:
  - **`.deb` Systems**: Ubuntu, Debian, Linux Mint, Pop!_OS, and related distributions.
  - **`.rpm` Systems**: Fedora, Red Hat Enterprise Linux (RHEL), Rocky Linux, AlmaLinux, openSUSE.

---

## Supported Microcontroller Boards

1. **STM32 Nucleo-L476RG** (ARM Cortex-M4 @ 80 MHz, 1024 KB Flash)
2. **ESP32 DevKit V1** (30-Pin ESP-WROOM-32, 4 MB Flash)

---

## Key Features

- **Natural-Language to Firmware**: Describe sensors, motors, pins, and logic in plain English.
- **Visual Board Mapping**: Interactive vector diagrams of STM32 and ESP32 boards where assigned pins highlight clearly.
- **Automatic Pin Selection & Hardware Guardrails**: Picks conflict-free pins and blocks dangerous pins (such as ESP32 SPI flash pins `GPIO6–11` or input-only pins `GPIO34–39` used as outputs, and protects STM32 `PA13`/`PA14` SWD debug pins).
- **Automatic Board Detection**: Scans USB and serial ports (`BoardDetector`) to detect STM32 ST-Link or ESP32 USB-UART bridges automatically.
- **One-Click Build and Upload**:
  - **STM32**: Compiles with `arm-none-eabi-gcc` and uploads with `STM32_Programmer_CLI`.
  - **ESP32**: Builds and uploads with PlatformIO / `esptool`.
- **Local GGUF or Any External AI API**: Runs offline quantized GGUF models via `llama-cpp-python`, or connect any external model in **Settings → Inference & Model** (OpenAI-compatible, OpenRouter, Groq, Ollama, Anthropic, Google Gemini, or custom endpoints).
- **Dynamic Graph & Telemetry Engine**: Captures live CSV serial telemetry and generates plots via NumPy and Matplotlib.
- **Localhost Security Protocols**: Strict loopback binding (`127.0.0.1`), CORS origin restriction, security headers (CSP, `X-Frame-Options: DENY`, `nosniff`), `shell=False` subprocess execution, and clean child-process shutdown.

---

## Quick Start

```bash
chmod +x launch.sh
./launch.sh
```

Place a quantized GGUF model (e.g., `qwen2.5-coder-3b-instruct-q4_k_m.gguf`) in `./models/` or set `QWEN_MODEL_PATH` before launching.

---

## License

Licensed under the [MIT License](LICENSE).
