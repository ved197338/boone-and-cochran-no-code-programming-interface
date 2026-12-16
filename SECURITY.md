# Security Policy

## Supported Operating Systems

Boone and Cochran — No-Code Programming Interface runs on Linux (`.deb` and `.rpm` distributions).

## Application Security Protocols

1. **Localhost Network Isolation**: The FastAPI server binds exclusively to `127.0.0.1`.
2. **Strict CORS Protection**: Only local origins (`127.0.0.1`, `localhost`, and desktop WebKit) are allowed.
3. **HTTP Security Headers**: Enforces Content Security Policy (CSP), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and `Referrer-Policy: no-referrer`.
4. **Safe Subprocess Execution**: Compiler and flashing tools (`arm-none-eabi-gcc`, `STM32_Programmer_CLI`, `pio`, `esptool`) run with explicit argument lists (`shell=False`).
5. **Input & Payload Bounds**: Incoming requests are capped at 1 MB and serial port paths are regex-validated.
6. **Offline Local Inference**: AI inference runs locally via `llama-cpp-python` with zero external telemetry.
7. **Clean Shutdown**: Closing the GTK3 + WebKit2 window terminates the backend server cleanly.

## Reporting a Security Issue

Please open a private GitHub Security Advisory on the repository rather than posting vulnerability details in public issues.
