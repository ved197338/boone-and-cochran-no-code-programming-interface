# Boone and Cochran — No-Code Programming Interface

**Version: 2.2.0** | **License: MIT**

**Boone and Cochran — No-Code Programming Interface** is an open-source, cross-platform desktop and CLI tool for programming and wiring microcontrollers. Describe your hardware goal in plain English to generate parts lists, pin maps, firmware code, and compile/flash directly to connected boards.

---

## One-Click Installation & Download

### Windows (One-Click)
1. [Download Windows ZIP](https://github.com/ved197338/boone-and-cochran-no-code-programming-interface/archive/refs/heads/main.zip), extract it, and double-click **[`install_windows.bat`](install_windows.bat)** — or run the PowerShell one-liner below:
```powershell
irm https://raw.githubusercontent.com/ved197338/boone-and-cochran-no-code-programming-interface/main/install_windows.ps1 | iex
```
This sets up the Python environment, installs dependencies & CLI, and creates a **Boone and Cochran** Desktop shortcut.

### Linux (`sudo` System-Wide Download & CLI)
```bash
curl -fsSL https://raw.githubusercontent.com/ved197338/boone-and-cochran-no-code-programming-interface/main/install_linux.sh | sudo bash
```
Then run `boone-cochran` from any terminal.

### CLI Download & Usage (`pip` / `boone-cochran`)
```bash
pip install git+https://github.com/ved197338/boone-and-cochran-no-code-programming-interface.git

boone-cochran launch
boone-cochran boards
boone-cochran status
boone-cochran ask "Blink onboard LED every 500ms" --board arduino_uno --build --api-key YOUR_KEY --model gpt-4o-mini
boone-cochran build --board esp32_devkit --file sketch.cpp
```

---

## Supported Microcontroller Boards

- **STM32**: STM32 Nucleo-L476RG, STM32F103C8T6 Blue Pill, STM32F411 Black Pill
- **Espressif**: ESP32 DevKit V1, ESP32-S3 DevKitC-1, ESP32-C3 SuperMini, ESP8266 NodeMCU
- **Arduino**: Arduino Uno R3, Arduino Mega 2560, Arduino Nano
- **Raspberry Pi**: Raspberry Pi Pico (RP2040), Raspberry Pi Pico W
- **PJRC**: Teensy 4.1
- **Generic / Custom Board**: Any microcontroller target

---

## Key Features

- **Local GGUF or Any External AI API**: Run local quantized GGUF models (`llama-cpp-python`) or connect any model in **Settings → Inference & Model** (OpenAI-compatible, OpenRouter, Groq, Ollama, Anthropic, Google Gemini, or custom APIs).
- **Visual Pin Mapping & Hardware Guardrails**: Highlights assigned pins and blocks unsafe pins (SPI flash `GPIO6–11`, input-only `GPIO34–39` as outputs, STM32 SWD `PA13/PA14`).
- **One-Click Build & Upload**: Compiles and flashes STM32 (`arm-none-eabi-gcc` / `STM32_Programmer_CLI`), ESP32 (`PlatformIO` / `esptool`), and Arduino/RP2040/Teensy/ESP8266 (`PlatformIO`).
- **Dynamic Graph & Telemetry Engine**: Parses inline or USB serial CSV data and plots figures using NumPy and Matplotlib.

---

## License

Licensed under the [MIT License](LICENSE).
