/**
 * Boone and Cochran No-Code Programming Interface — Frontend Application Logic
 * Strict Monochromatic Black & White + Low-Poly Vector Architecture
 * Honest Runtime Preflight, Real-Time Synthesis Trace, and Production Settings
 */

const APP_VERSION = "2.2.0";
const SETTINGS_STORAGE_KEY = "abc_settings_v1";

const DEFAULT_SETTINGS = {
  temperature: 0.2,
  maxTokens: 750,
  topP: 0.95,
  repeatPenalty: 1.06,
  useExternalApi: false,
  apiFormat: "openai",
  apiBaseUrl: "https://api.openai.com/v1",
  apiModel: "",
  apiKey: "",
  defaultBoard: "auto",
  pollInterval: 4000,
  defaultBuildMode: false,
  autoSideboard: true,
  skipSplash: false,
  showTrace: true
};

document.addEventListener("DOMContentLoaded", () => {
  // DOM Elements - Navigation & Header
  const chatScroll = document.getElementById("chatScroll");
  const emptyState = document.getElementById("emptyState");
  const messagesList = document.getElementById("messagesList");
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const sendBtn = document.getElementById("sendBtn");
  const buildModeBtn = document.getElementById("buildModeBtn");

  // Board Switcher Header Buttons
  const btnStm32 = document.getElementById("btnStm32");
  const btnEsp32 = document.getElementById("btnEsp32");
  const allBoardsSelect = document.getElementById("allBoardsSelect");

  // Hardware Status Indicator & Header Actions
  const hardwarePill = document.getElementById("hardwarePill");
  const statusDot = document.getElementById("statusDot");
  const statusLabel = document.getElementById("statusLabel");
  const toggleSideboardBtn = document.getElementById("toggleSideboardBtn");
  const openSettingsBtn = document.getElementById("openSettingsBtn");

  // Sideboard Elements
  const sideboard = document.getElementById("sideboard");
  const sideboardCloseBtn = document.getElementById("sideboardCloseBtn");
  const sideboardTargetBadge = document.getElementById("sideboardTargetBadge");
  const sideboardHeading = document.getElementById("sideboardHeading");
  const boardVisualLabel = document.getElementById("boardVisualLabel");
  const boardVectorViewport = document.getElementById("boardVectorViewport");
  const boardPinInspector = document.getElementById("boardPinInspector");
  const componentsCountBadge = document.getElementById("componentsCountBadge");
  const componentsList = document.getElementById("componentsList");
  const pinsCountBadge = document.getElementById("pinsCountBadge");
  const pinsList = document.getElementById("pinsList");
  const chipName = document.getElementById("chipName");
  const chipSpecs = document.getElementById("chipSpecs");
  const chipInterface = document.getElementById("chipInterface");
  const safetyCard = document.getElementById("safetyCard");
  const safetyTitle = document.getElementById("safetyTitle");
  const safetyMsg = document.getElementById("safetyMsg");

  // Startup Overlay Elements
  const startupOverlay = document.getElementById("startupOverlay");
  const phaseProject = document.getElementById("phaseProject");
  const startupProgressFill = document.getElementById("startupProgressFill");
  const startupStatusMsg = document.getElementById("startupStatusMsg");
  const startupSkipBtn = document.getElementById("startupSkipBtn");
  const preflightApi = document.getElementById("preflightApi");
  const preflightApiState = document.getElementById("preflightApiState");
  const preflightModel = document.getElementById("preflightModel");
  const preflightModelState = document.getElementById("preflightModelState");
  const preflightTools = document.getElementById("preflightTools");
  const preflightToolsState = document.getElementById("preflightToolsState");

  // Settings Modal Elements
  const settingsModal = document.getElementById("settingsModal");
  const settingsCloseBtn = document.getElementById("settingsCloseBtn");
  const settingsNavItems = document.querySelectorAll(".settings-nav-item");
  const settingsPanes = {
    inference: document.getElementById("settingsPaneInference"),
    hardware: document.getElementById("settingsPaneHardware"),
    interface: document.getElementById("settingsPaneInterface"),
    diagnostics: document.getElementById("settingsPaneDiagnostics")
  };

  // Settings Inputs
  const settingTemp = document.getElementById("settingTemp");
  const settingTempVal = document.getElementById("settingTempVal");
  const settingMaxTokens = document.getElementById("settingMaxTokens");
  const settingMaxTokensVal = document.getElementById("settingMaxTokensVal");
  const settingTopP = document.getElementById("settingTopP");
  const settingTopPVal = document.getElementById("settingTopPVal");
  const settingRepeatPenalty = document.getElementById("settingRepeatPenalty");
  const settingRepeatPenaltyVal = document.getElementById("settingRepeatPenaltyVal");
  const resetInferenceBtn = document.getElementById("resetInferenceBtn");
  const refreshModelStatusBtn = document.getElementById("refreshModelStatusBtn");

  const settingUseExternalApi = document.getElementById("settingUseExternalApi");
  const settingApiFormat = document.getElementById("settingApiFormat");
  const settingApiBaseUrl = document.getElementById("settingApiBaseUrl");
  const settingApiModel = document.getElementById("settingApiModel");
  const settingApiKey = document.getElementById("settingApiKey");
  const testExternalApiBtn = document.getElementById("testExternalApiBtn");
  const externalApiTestStatus = document.getElementById("externalApiTestStatus");

  const settingDefaultBoard = document.getElementById("settingDefaultBoard");
  const settingPollInterval = document.getElementById("settingPollInterval");
  const settingDefaultBuildMode = document.getElementById("settingDefaultBuildMode");
  const settingAutoSideboard = document.getElementById("settingAutoSideboard");
  const scanHardwareNowBtn = document.getElementById("scanHardwareNowBtn");

  const settingSkipSplash = document.getElementById("settingSkipSplash");
  const settingShowTrace = document.getElementById("settingShowTrace");
  const replayIntroBtn = document.getElementById("replayIntroBtn");
  const clearChatBtn = document.getElementById("clearChatBtn");
  const refreshDiagnosticsBtn = document.getElementById("refreshDiagnosticsBtn");

  // Diagnostics Outputs
  const diagModelName = document.getElementById("diagModelName");
  const diagModelState = document.getElementById("diagModelState");
  const diagModelSize = document.getElementById("diagModelSize");
  const diagModelCtx = document.getElementById("diagModelCtx");
  const diagHwName = document.getElementById("diagHwName");
  const diagHwPort = document.getElementById("diagHwPort");
  const diagToolchainTable = document.getElementById("diagToolchainTable");
  const diagSecurityTable = document.getElementById("diagSecurityTable");

  // Application State
  let settings = loadSettings();
  const conversation = [];
  let isGenerating = false;
  let buildMode = Boolean(settings.defaultBuildMode);
  let activeBoard = settings.defaultBoard === "esp32" ? "esp32" : "stm32";
  let userSelectedBoard = settings.defaultBoard !== "auto";
  let currentPins = [];
  let currentComponents = [];
  let detectedHardware = null;
  let hwPollTimer = null;
  let startupTimers = [];
  let startupPollTimer = null;

  function loadSettings() {
    try {
      const raw = localStorage.getItem(SETTINGS_STORAGE_KEY);
      if (!raw) return { ...DEFAULT_SETTINGS };
      return { ...DEFAULT_SETTINGS, ...JSON.parse(raw) };
    } catch {
      return { ...DEFAULT_SETTINGS };
    }
  }

  function saveSettings() {
    try {
      localStorage.setItem(SETTINGS_STORAGE_KEY, JSON.stringify(settings));
    } catch {
      // Ignore storage quota errors
    }
  }

  function syncBuildModeTheme() {
    document.body.classList.toggle("build-mode-active", buildMode);
    if (buildModeBtn) {
      buildModeBtn.classList.toggle("active", buildMode);
    }
  }

  syncBuildModeTheme();
  if (buildModeBtn) {
    buildModeBtn.addEventListener("click", () => {
      buildMode = !buildMode;
      syncBuildModeTheme();
    });
  }

  // -------------------------------------------------------------
  // Comprehensive Hardware Database for Single Visual Mapping
  // -------------------------------------------------------------
  const BOARD_DB = {
    stm32: {
      name: "STM32 Nucleo-L476RG",
      chip: "STM32L476RG (ARM Cortex-M4 @ 80MHz)",
      specs: "1024 KB Flash • 96 KB SRAM",
      interface: "ST-Link V2-1 SWD Programmer",
      badge: "STM32 Nucleo",
      pinsLeft: [
        { id: "PA0", label: "A0 / ADC1_IN5", volt: "3.3V (FT)", type: "adc", note: "Analog In" },
        { id: "PA1", label: "A1 / ADC1_IN6", volt: "3.3V (FT)", type: "adc", note: "Analog In" },
        { id: "PA4", label: "A2 / DAC1_OUT1", volt: "3.3V (TT)", type: "dac", note: "True DAC Out" },
        { id: "PB0", label: "A3 / ADC1_IN15", volt: "3.3V (FT)", type: "adc", note: "Analog In" },
        { id: "PC1", label: "A4 / ADC1_IN2", volt: "3.3V (FT)", type: "adc", note: "Analog In" },
        { id: "PC0", label: "A5 / ADC1_IN1", volt: "3.3V (FT)", type: "adc", note: "Analog In" },
        { id: "PC13", label: "User Button (B1)", volt: "3.3V (FT)", type: "btn", note: "Blue Button Active Low" },
        { id: "PA13", label: "SWD_TMS (ST-Link)", volt: "3.3V (FT)", type: "reserved", note: "SWD Debugger Line" },
        { id: "PA14", label: "SWD_TCK (ST-Link)", volt: "3.3V (FT)", type: "reserved", note: "SWD Debugger Line" },
        { id: "PB8", label: "D15 / I2C1_SCL", volt: "5V Tolerant", type: "i2c", note: "I2C Clock" },
        { id: "PB9", label: "D14 / I2C1_SDA", volt: "5V Tolerant", type: "i2c", note: "I2C Data" },
        { id: "3V3", label: "3.3V Power Rail", volt: "3.3V Power", type: "pwr", note: "Regulated 3.3V Rail" },
        { id: "5V", label: "5.0V Power Rail", volt: "5.0V Power", type: "pwr", note: "USB 5V Rail" },
        { id: "GND", label: "Ground", volt: "0V Ground", type: "gnd", note: "Common Ground" },
        { id: "RESET", label: "NRST Reset", volt: "3.3V Pullup", type: "sys", note: "System Reset" }
      ],
      pinsRight: [
        { id: "PA3", label: "D0 / USART2_RX", volt: "5V Tolerant", type: "uart", note: "Virtual COM Port RX" },
        { id: "PA2", label: "D1 / USART2_TX", volt: "5V Tolerant", type: "uart", note: "Virtual COM Port TX" },
        { id: "PA10", label: "D2 / TIM1_CH3", volt: "5V Tolerant", type: "pwm", note: "GPIO / Timer PWM" },
        { id: "PB3", label: "D3 / TIM2_CH2", volt: "5V Tolerant", type: "pwm", note: "PWM Timer Output" },
        { id: "PB5", label: "D4 / GPIO", volt: "5V Tolerant", type: "gpio", note: "General Purpose I/O" },
        { id: "PA5", label: "D13 / LD2 Green LED", volt: "3.3V (FT)", type: "led", note: "Onboard Green LED" },
        { id: "PA6", label: "D12 / SPI1_MISO", volt: "5V Tolerant", type: "spi", note: "SPI Data In" },
        { id: "PA7", label: "D11 / SPI1_MOSI", volt: "5V Tolerant", type: "spi", note: "SPI Data Out" },
        { id: "PB6", label: "D10 / SPI1_CS", volt: "5V Tolerant", type: "spi", note: "Chip Select / PWM" },
        { id: "PC7", label: "D9 / TIM3_CH2", volt: "5V Tolerant", type: "pwm", note: "PWM Output" },
        { id: "PA9", label: "D8 / TIM1_CH2", volt: "5V Tolerant", type: "pwm", note: "General Purpose I/O" },
        { id: "PB10", label: "D6 / TIM2_CH3", volt: "5V Tolerant", type: "pwm", note: "PWM Timer Output" },
        { id: "PA8", label: "D7 / TIM1_CH1", volt: "5V Tolerant", type: "pwm", note: "General Purpose I/O" },
        { id: "VIN", label: "External VIN (7-12V)", volt: "7-12V Input", type: "pwr", note: "External Supply Input" },
        { id: "GND", label: "Ground", volt: "0V Ground", type: "gnd", note: "Common Ground" }
      ]
    },
    esp32: {
      name: "ESP32 DevKit V1",
      chip: "ESP32-D0WDQ6 (Xtensa LX6 Dual-Core @ 240MHz)",
      specs: "4 MB SPI Flash • 520 KB SRAM",
      interface: "USB UART (/dev/ttyUSB* or /dev/ttyACM*)",
      badge: "ESP32 DevKit",
      pinsLeft: [
        { id: "3V3", label: "3.3V Power Out", volt: "3.3V Rail", type: "pwr", note: "Regulated 3.3V Output" },
        { id: "EN", label: "EN / Reset", volt: "3.3V Active High", type: "sys", note: "Chip Enable / Reset" },
        { id: "GPIO36", label: "VP / ADC1_CH0", volt: "3.3V Max (Input Only)", type: "input-only", note: "Sensor VP (Input Only)" },
        { id: "GPIO39", label: "VN / ADC1_CH3", volt: "3.3V Max (Input Only)", type: "input-only", note: "Sensor VN (Input Only)" },
        { id: "GPIO34", label: "GPIO34 / ADC1_CH6", volt: "3.3V Max (Input Only)", type: "input-only", note: "Analog Input Only" },
        { id: "GPIO35", label: "GPIO35 / ADC1_CH7", volt: "3.3V Max (Input Only)", type: "input-only", note: "Analog Input Only" },
        { id: "GPIO32", label: "GPIO32 / Touch9", volt: "3.3V Max", type: "adc", note: "ADC1_CH4 / Capacitive Touch" },
        { id: "GPIO33", label: "GPIO33 / Touch8", volt: "3.3V Max", type: "adc", note: "ADC1_CH5 / Capacitive Touch" },
        { id: "GPIO25", label: "GPIO25 / DAC1", volt: "3.3V Max", type: "dac", note: "8-bit DAC Output 1" },
        { id: "GPIO26", label: "GPIO26 / DAC2", volt: "3.3V Max", type: "dac", note: "8-bit DAC Output 2" },
        { id: "GPIO27", label: "GPIO27 / Touch7", volt: "3.3V Max", type: "gpio", note: "ADC2_CH7 / PWM Output" },
        { id: "GPIO14", label: "GPIO14 / HSPI_CLK", volt: "3.3V Max", type: "spi", note: "HSPI Clock / PWM" },
        { id: "GPIO12", label: "GPIO12 / HSPI_MISO", volt: "3.3V Max (Strapping)", type: "strapping", note: "Strapping Pin (MTDI)" },
        { id: "GND", label: "Ground", volt: "0V Ground", type: "gnd", note: "Common Ground" },
        { id: "VIN", label: "5V External Input", volt: "5V Power Input", type: "pwr", note: "USB Power or 5V Input" }
      ],
      pinsRight: [
        { id: "GPIO23", label: "GPIO23 / VSPI_MOSI", volt: "3.3V Max", type: "spi", note: "SPI Master Out Slave In" },
        { id: "GPIO22", label: "GPIO22 / I2C_SCL", volt: "3.3V Max", type: "i2c", note: "Hardware I2C Clock" },
        { id: "GPIO1", label: "TX0 / UART0_TX", volt: "3.3V Max", type: "uart", note: "Serial Flash / Debug TX" },
        { id: "GPIO3", label: "RX0 / UART0_RX", volt: "3.3V Max", type: "uart", note: "Serial Flash / Debug RX" },
        { id: "GPIO21", label: "GPIO21 / I2C_SDA", volt: "3.3V Max", type: "i2c", note: "Hardware I2C Data" },
        { id: "GPIO19", label: "GPIO19 / VSPI_MISO", volt: "3.3V Max", type: "spi", note: "SPI Master In Slave Out" },
        { id: "GPIO18", label: "GPIO18 / VSPI_SCK", volt: "3.3V Max", type: "spi", note: "SPI Bus Clock" },
        { id: "GPIO5", label: "GPIO5 / VSPI_CS", volt: "3.3V Max (Strapping)", type: "strapping", note: "Strapping Pin / VSPI CS" },
        { id: "GPIO17", label: "GPIO17 / UART2_TX", volt: "3.3V Max", type: "uart", note: "Serial2 Transmitter" },
        { id: "GPIO16", label: "GPIO16 / UART2_RX", volt: "3.3V Max", type: "uart", note: "Serial2 Receiver" },
        { id: "GPIO4", label: "GPIO4 / ADC2_CH0", volt: "3.3V Max", type: "gpio", note: "General I/O / Touch0" },
        { id: "GPIO0", label: "GPIO0 / BOOT Button", volt: "3.3V Max (Strapping)", type: "btn", note: "BOOT Button Active Low" },
        { id: "GPIO2", label: "GPIO2 / Onboard LED", volt: "3.3V Max", type: "led", note: "Onboard Blue LED" },
        { id: "GPIO15", label: "GPIO15 / HSPI_CS", volt: "3.3V Max (Strapping)", type: "strapping", note: "Strapping Pin (MTDO)" },
        { id: "GND", label: "Ground", volt: "0V Ground", type: "gnd", note: "Common Ground" }
      ]
    }
  };

  if (window.marked) {
    marked.setOptions({
      gfm: true,
      breaks: true,
      sanitize: false
    });
  }

  // -------------------------------------------------------------
  // STARTUP ANIMATION & HONEST RUNTIME PREFLIGHT (ZERO BLUFFING)
  // -------------------------------------------------------------
  function clearStartupTimers() {
    startupTimers.forEach(t => clearTimeout(t));
    startupTimers = [];
    if (startupPollTimer) {
      clearInterval(startupPollTimer);
      startupPollTimer = null;
    }
  }

  function formatBytes(bytes) {
    if (!bytes) return "0 B";
    const gb = bytes / (1024 * 1024 * 1024);
    if (gb >= 1) return `${gb.toFixed(2)} GB`;
    const mb = bytes / (1024 * 1024);
    return `${mb.toFixed(1)} MB`;
  }

  function setPreflightRow(rowEl, stateEl, text, level) {
    if (!rowEl || !stateEl) return;
    rowEl.classList.remove("ok", "warn");
    if (level) rowEl.classList.add(level);
    stateEl.textContent = text;
  }

  function runStartupSequence(forceShow = false) {
    clearStartupTimers();

    if (settings.skipSplash && !forceShow) {
      startupOverlay.style.display = "none";
      startupOverlay.classList.add("dismissed");
      return;
    }

    startupOverlay.style.display = "flex";
    startupOverlay.classList.remove("dismissed");
    phaseProject.classList.add("active");
    phaseProject.classList.remove("fading-out");
    startupProgressFill.style.width = "0%";
    startupStatusMsg.textContent = "Checking local backend…";
    setPreflightRow(preflightApi, preflightApiState, "Connecting…", "");
    setPreflightRow(preflightModel, preflightModelState, "Pending", "");
    setPreflightRow(preflightTools, preflightToolsState, "Pending", "");
    startModelReadinessCheck();
  }

  function startModelReadinessCheck() {
    const checkStart = Date.now();
    startupProgressFill.style.width = "15%";
    startupStatusMsg.textContent = "Connecting to 127.0.0.1 backend…";

    async function pollOnce() {
      const elapsedSec = ((Date.now() - checkStart) / 1000).toFixed(1);
      try {
        const res = await fetch("/api/status");
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();

        setPreflightRow(preflightApi, preflightApiState, `Online (v${data.version || APP_VERSION})`, "ok");

        const tools = data.toolchains || {};
        const toolKeys = Object.keys(tools);
        const availCount = toolKeys.filter(k => tools[k]?.available).length;
        setPreflightRow(
          preflightTools,
          preflightToolsState,
          toolKeys.length ? `${availCount} / ${toolKeys.length} detected` : "Checked",
          availCount > 0 ? "ok" : "warn"
        );

        const state = data.model_state || (data.model_loaded ? "loaded" : "loading");
        const modelSize = data.model_size_bytes ? ` · ${formatBytes(data.model_size_bytes)}` : "";

        if (settings.useExternalApi && settings.apiModel) {
          clearInterval(startupPollTimer);
          startupPollTimer = null;
          setPreflightRow(preflightModel, preflightModelState, `API (${settings.apiModel})`, "ok");
          startupProgressFill.style.width = "100%";
          startupStatusMsg.textContent = `External API ready (${settings.apiModel}).`;
          const dismissT = setTimeout(dismissStartupOverlay, 500);
          startupTimers.push(dismissT);
        } else if (data.model_loaded || state === "loaded") {
          clearInterval(startupPollTimer);
          startupPollTimer = null;
          const loadSec = data.model_load_ms ? ` (${(data.model_load_ms / 1000).toFixed(1)}s)` : "";
          setPreflightRow(preflightModel, preflightModelState, `Loaded${modelSize}`, "ok");
          startupProgressFill.style.width = "100%";
          startupStatusMsg.textContent = `${data.model_name || "Local model"} verified${loadSec}.`;
          const dismissT = setTimeout(dismissStartupOverlay, 550);
          startupTimers.push(dismissT);
        } else if (state === "missing" || state === "error") {
          clearInterval(startupPollTimer);
          startupPollTimer = null;
          setPreflightRow(preflightModel, preflightModelState, state === "missing" ? "Model file missing" : "Load failed", "warn");
          startupProgressFill.style.width = "66%";
          startupStatusMsg.textContent = data.model_error || "Model unavailable. Enter workspace to inspect Diagnostics.";
        } else {
          setPreflightRow(preflightModel, preflightModelState, `Loading weights (${elapsedSec}s)…`, "");
          startupProgressFill.style.width = "66%";
          startupStatusMsg.textContent = `Loading ${data.model_name || "local model"}${modelSize}…`;
        }
      } catch {
        setPreflightRow(preflightApi, preflightApiState, `Waiting (${elapsedSec}s)…`, "warn");
        startupProgressFill.style.width = "20%";
        startupStatusMsg.textContent = "Waiting for local backend server…";
      }
    }

    pollOnce();
    startupPollTimer = setInterval(pollOnce, 300);
  }

  function dismissStartupOverlay() {
    clearStartupTimers();
    if (startupOverlay.classList.contains("dismissed")) return;
    startupOverlay.classList.add("dismissed");
    setTimeout(() => {
      startupOverlay.style.display = "none";
    }, 550);
    chatInput.focus();
  }

  startupSkipBtn.addEventListener("click", dismissStartupOverlay);
  runStartupSequence(false);

  // -------------------------------------------------------------
  // Board Switcher (STM32 vs ESP32)
  // -------------------------------------------------------------
  function getApiBoardId() {
    if (activeBoard === "stm32") return "stm32_l476rg";
    if (activeBoard === "esp32") return "esp32_devkit";
    return activeBoard;
  }

  function selectBoard(boardId, fromUser = false) {
    if (fromUser) {
      userSelectedBoard = true;
    }
    const norm = (boardId || "stm32").toLowerCase();
    if (norm === "stm32" || norm === "stm32_l476rg") activeBoard = "stm32";
    else if (norm === "esp32" || norm === "esp32_devkit" || norm === "esp32_devkit_v1") activeBoard = "esp32";
    else activeBoard = norm;

    btnStm32.classList.toggle("active", activeBoard === "stm32");
    btnEsp32.classList.toggle("active", activeBoard === "esp32");
    if (allBoardsSelect) {
      allBoardsSelect.value = getApiBoardId();
    }

    ensureBoardInDb(getApiBoardId()).then(() => {
      updateBoardSpecs(activeBoard);
      renderSingleVisualBoard(activeBoard, currentPins);
      renderConfiguredPins(currentPins);
      checkHardwareStatus();
    });
  }

  async function ensureBoardInDb(apiBid) {
    const key = apiBid === "stm32_l476rg" ? "stm32" : (apiBid === "esp32_devkit" ? "esp32" : apiBid);
    if (BOARD_DB[key]) return;
    try {
      const res = await fetch("/api/board_pins/" + encodeURIComponent(apiBid));
      if (!res.ok) return;
      const d = await res.json();
      const pins = (d.pins || []).map(p => ({
        id: p.name,
        label: p.label || p.name,
        volt: p.voltage || "3.3V",
        type: p.is_onboard_led ? "led" : (p.is_onboard_button ? "btn" : "gpio"),
        note: p.notes || ""
      }));
      const mid = Math.ceil(pins.length / 2);
      BOARD_DB[key] = {
        name: d.name || apiBid,
        chip: d.chip || apiBid,
        specs: "Programmable Target",
        interface: "USB / PlatformIO / Vendor CLI",
        badge: d.name || apiBid,
        pinsLeft: pins.slice(0, mid),
        pinsRight: pins.slice(mid)
      };
    } catch {
      // Ignore transient network errors
    }
  }

  btnStm32.addEventListener("click", () => selectBoard("stm32", true));
  btnEsp32.addEventListener("click", () => selectBoard("esp32", true));
  if (allBoardsSelect) {
    allBoardsSelect.addEventListener("change", () => selectBoard(allBoardsSelect.value, true));
  }

  // -------------------------------------------------------------
  // Hardware Status Detection
  // -------------------------------------------------------------
  async function checkHardwareStatus() {
    try {
      const res = await fetch("/api/board_status?board_id=" + encodeURIComponent(activeBoard));
      if (!res.ok) return;
      const data = await res.json();
      detectedHardware = data;

      if (data.connected) {
        statusDot.className = "status-dot connected";
        statusLabel.textContent = data.port ? `Connected · ${data.port}` : "Connected";
        hardwarePill.title = data.details || `${data.board_name || "Hardware"} connected`;
        if (data.board_type && !conversation.length && !userSelectedBoard && settings.defaultBoard === "auto") {
          const autoTarget = data.board_type.includes("esp32") ? "esp32" : "stm32";
          selectBoard(autoTarget);
        }
      } else {
        statusDot.className = "status-dot disconnected";
        statusLabel.textContent = "Disconnected";
        hardwarePill.title = data.details || "No USB hardware detected";
      }

      if (diagHwName) {
        diagHwName.textContent = data.connected ? (data.board_name || "Connected") : "No board detected";
      }
      if (diagHwPort) {
        diagHwPort.textContent = data.port || "—";
      }
    } catch {
      statusDot.className = "status-dot disconnected";
      statusLabel.textContent = "Scanner offline";
    }
  }

  function configureHardwarePolling() {
    if (hwPollTimer) {
      clearInterval(hwPollTimer);
      hwPollTimer = null;
    }
    const intervalMs = Number(settings.pollInterval);
    if (intervalMs > 0) {
      hwPollTimer = setInterval(() => {
        if (!document.hidden) {
          checkHardwareStatus();
        }
      }, intervalMs);
    }
  }

  checkHardwareStatus();
  configureHardwarePolling();

  // -------------------------------------------------------------
  // Sideboard Display
  // -------------------------------------------------------------
  function showSideboard() {
    sideboard.classList.remove("hidden");
    toggleSideboardBtn.style.display = "flex";
  }

  function hideSideboard() {
    sideboard.classList.add("hidden");
  }

  toggleSideboardBtn.addEventListener("click", () => {
    if (sideboard.classList.contains("hidden")) {
      showSideboard();
    } else {
      hideSideboard();
    }
  });

  sideboardCloseBtn.addEventListener("click", hideSideboard);

  function updateBoardSpecs(boardId) {
    const info = BOARD_DB[boardId];
    if (!info) return;

    sideboardTargetBadge.textContent = info.badge;
    sideboardHeading.textContent = "Visual Pin Mapping";
    boardVisualLabel.textContent = `${info.name} Layout`;
    chipName.textContent = info.chip;
    chipSpecs.textContent = info.specs;
    chipInterface.textContent = info.interface;
  }

  // -------------------------------------------------------------
  // SINGLE UNIFIED DYNAMIC LOW-POLY VECTOR VISUAL MAPPING
  // -------------------------------------------------------------
  function renderSingleVisualBoard(boardId, activePins) {
    const b = BOARD_DB[boardId] || BOARD_DB.stm32;
    const isESP = boardId === "esp32";

    const activeMap = {};
    (activePins || []).forEach(p => {
      const norm = p.pin.toUpperCase();
      activeMap[norm] = p;
    });

    const width = 440;
    const height = 580;
    const leftX = 14;
    const rightX = 320;
    const padW = 105;
    const padH = 26;
    const startY = 65;
    const stepY = 32;

    let svg = `<svg viewBox="0 0 ${width} ${height}" class="board-vector-svg" style="width:100%;height:auto;max-height:540px;user-select:none;">`;

    svg += `
      <g id="pcb-surface">
        <polygon points="45,20 395,20 425,50 425,540 395,570 45,570 15,540 15,50" fill="#FAFAFA" stroke="#000000" stroke-width="2"/>
        <polygon points="45,20 220,90 15,50" fill="#F4F4F5" stroke="#E4E4E7" stroke-width="1"/>
        <polygon points="220,90 395,20 425,50" fill="#E4E4E7" stroke="#E4E4E7" stroke-width="1"/>
        <polygon points="15,540 220,500 45,570" fill="#E4E4E7" stroke="#E4E4E7" stroke-width="1"/>
        <polygon points="425,540 220,500 395,570" fill="#D4D4D8" stroke="#E4E4E7" stroke-width="1"/>
        <polygon points="15,280 220,290 15,540" fill="#F4F4F5" opacity="0.6"/>
        <polygon points="425,280 220,290 425,540" fill="#E4E4E7" opacity="0.6"/>
      </g>
    `;

    if (isESP) {
      svg += `
        <g id="mcu-module">
          <rect x="145" y="60" width="150" height="45" fill="#18181B" rx="3"/>
          <path d="M155,75 L175,75 L175,90 L195,90 L195,75 L215,75 L215,90 L235,90 L235,75 L255,75 L255,90 L275,90 L275,75 L285,75" stroke="#FFFFFF" stroke-width="2" fill="none"/>
          <polygon points="145,110 295,110 295,300 145,300" fill="#27272A" stroke="#000000" stroke-width="1.5"/>
          <polygon points="145,110 220,205 295,110" fill="#3F3F46"/>
          <polygon points="145,110 220,205 145,300" fill="#27272A"/>
          <polygon points="295,110 220,205 295,300" fill="#18181B"/>
          <polygon points="145,300 220,205 295,300" fill="#18181B"/>
          <text x="220" y="195" text-anchor="middle" fill="#FFFFFF" font-family="'JetBrains Mono', monospace" font-size="12" font-weight="700">ESP-WROOM-32</text>
          <text x="220" y="215" text-anchor="middle" fill="#A1A1AA" font-family="'Plus Jakarta Sans', sans-serif" font-size="9" font-weight="600">XTENSA DUAL-CORE</text>
          <rect x="190" y="540" width="60" height="25" fill="#18181B" rx="2" stroke="#000000" stroke-width="1"/>
          <text x="220" y="556" text-anchor="middle" fill="#FFFFFF" font-family="monospace" font-size="8">USB UART</text>
        </g>
      `;
    } else {
      svg += `
        <g id="mcu-module">
          <rect x="160" y="30" width="120" height="35" fill="#F4F4F5" stroke="#000000" stroke-width="1.2" rx="3"/>
          <text x="220" y="52" text-anchor="middle" fill="#000000" font-family="'Plus Jakarta Sans', sans-serif" font-size="10" font-weight="700">ST-LINK / V2-1</text>
          <polygon points="150,210 290,210 290,350 150,350" fill="#18181B" stroke="#000000" stroke-width="1.8"/>
          <polygon points="150,210 220,280 290,210" fill="#27272A"/>
          <polygon points="150,210 220,280 150,350" fill="#18181B"/>
          <polygon points="290,210 220,280 290,350" fill="#3F3F46"/>
          <polygon points="150,350 220,280 290,350" fill="#18181B"/>
          <circle cx="165" cy="225" r="3" fill="#FFFFFF"/>
          <text x="220" y="275" text-anchor="middle" fill="#FFFFFF" font-family="'JetBrains Mono', monospace" font-size="11.5" font-weight="700">STM32L476RG</text>
          <text x="220" y="295" text-anchor="middle" fill="#A1A1AA" font-family="'Plus Jakarta Sans', sans-serif" font-size="9" font-weight="600">ARM CORTEX-M4</text>
          <rect x="180" y="380" width="22" height="22" fill="#FFFFFF" stroke="#000000" stroke-width="1.5" rx="3"/>
          <circle cx="191" cy="391" r="5" fill="#000000"/>
          <text x="191" y="414" text-anchor="middle" fill="#52525B" font-size="8" font-family="monospace">LD2(PA5)</text>
          <rect x="238" y="380" width="22" height="22" fill="#000000" rx="4"/>
          <circle cx="249" cy="391" r="5" fill="#FFFFFF"/>
          <text x="249" y="414" text-anchor="middle" fill="#52525B" font-size="8" font-family="monospace">B1(PC13)</text>
        </g>
      `;
    }

    b.pinsLeft.forEach((p, i) => {
      const y = startY + (i * stepY);
      const isActive = !!activeMap[p.id.toUpperCase()];
      const activeData = activeMap[p.id.toUpperCase()];

      const padFill = isActive ? "#000000" : "#FFFFFF";
      const textFill = isActive ? "#FFFFFF" : "#18181B";
      const labelText = isActive && activeData.function ? `${p.id} • ${activeData.function.slice(0, 6)}` : p.id;

      svg += `
        <g class="svg-pin-group" data-pin="${escapeHtml(p.id)}" data-label="${escapeHtml(p.label)}" data-volt="${escapeHtml(p.volt)}" data-note="${escapeHtml(p.note)}" style="cursor:pointer;">
          <rect x="${leftX}" y="${y}" width="${padW}" height="${padH}" fill="${padFill}" stroke="#000000" stroke-width="${isActive ? 2 : 1}" rx="4"/>
          <text x="${leftX + 8}" y="${y + 17}" fill="${textFill}" font-family="'JetBrains Mono', monospace" font-size="11" font-weight="${isActive ? '700' : '600'}">${escapeHtml(labelText)}</text>
      `;

      if (isActive) {
        svg += `
          <polyline points="${leftX + padW},${y + 13} ${leftX + padW + 18},${y + 13} 150,280" fill="none" stroke="#000000" stroke-width="1.8" stroke-dasharray="3,2"/>
          <circle cx="${leftX + padW + 3}" cy="${y + 13}" r="3" fill="#000000"/>
        `;
      }
      svg += `</g>`;
    });

    b.pinsRight.forEach((p, i) => {
      const y = startY + (i * stepY);
      const isActive = !!activeMap[p.id.toUpperCase()];
      const activeData = activeMap[p.id.toUpperCase()];

      const padFill = isActive ? "#000000" : "#FFFFFF";
      const textFill = isActive ? "#FFFFFF" : "#18181B";
      const labelText = isActive && activeData.function ? `${p.id} • ${activeData.function.slice(0, 6)}` : p.id;

      svg += `
        <g class="svg-pin-group" data-pin="${escapeHtml(p.id)}" data-label="${escapeHtml(p.label)}" data-volt="${escapeHtml(p.volt)}" data-note="${escapeHtml(p.note)}" style="cursor:pointer;">
          <rect x="${rightX}" y="${y}" width="${padW}" height="${padH}" fill="${padFill}" stroke="#000000" stroke-width="${isActive ? 2 : 1}" rx="4"/>
          <text x="${rightX + 8}" y="${y + 17}" fill="${textFill}" font-family="'JetBrains Mono', monospace" font-size="11" font-weight="${isActive ? '700' : '600'}">${escapeHtml(labelText)}</text>
      `;

      if (isActive) {
        svg += `
          <polyline points="${rightX},${y + 13} ${rightX - 18},${y + 13} 290,280" fill="none" stroke="#000000" stroke-width="1.8" stroke-dasharray="3,2"/>
          <circle cx="${rightX - 3}" cy="${y + 13}" r="3" fill="#000000"/>
        `;
      }
      svg += `</g>`;
    });

    svg += `</svg>`;
    boardVectorViewport.innerHTML = svg;

    boardVectorViewport.querySelectorAll(".svg-pin-group").forEach(el => {
      el.addEventListener("click", () => {
        showPinInspection(
          el.getAttribute("data-pin"),
          el.getAttribute("data-label"),
          el.getAttribute("data-volt"),
          el.getAttribute("data-note")
        );
      });
    });
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showPinInspection(pinId, label, volt, note) {
    boardPinInspector.innerHTML = `
      <div class="inspector-card">
        <div class="inspector-title">
          <span>${escapeHtml(pinId)}</span>
          <span style="font-weight:400;color:#71717A;">${escapeHtml(label || "")}</span>
        </div>
        <div class="inspector-meta">Voltage: <strong>${escapeHtml(volt || "3.3V")}</strong></div>
        <div class="inspector-meta">${escapeHtml(note || "General Purpose Microcontroller Pin")}</div>
      </div>
    `;
  }

  // -------------------------------------------------------------
  // Render Components (BOM) List in Sideboard
  // -------------------------------------------------------------
  function renderComponents(components) {
    currentComponents = components || [];
    componentsList.innerHTML = "";
    componentsCountBadge.textContent = `${currentComponents.length} ${currentComponents.length === 1 ? "Item" : "Items"}`;

    if (!currentComponents.length) {
      componentsList.innerHTML = '<div class="comp-empty-text">No project components yet. Describe your circuit in chat.</div>';
      return;
    }

    currentComponents.forEach(c => {
      const card = document.createElement("div");
      card.className = "comp-item";

      const header = document.createElement("div");
      header.className = "comp-header";

      const name = document.createElement("span");
      name.className = "comp-name";
      name.textContent = c.name;

      const spec = document.createElement("span");
      spec.className = "comp-spec";
      spec.textContent = c.spec || "1x";

      header.appendChild(name);
      header.appendChild(spec);
      card.appendChild(header);

      if (c.purpose) {
        const purp = document.createElement("div");
        purp.className = "comp-purpose";
        purp.textContent = c.purpose;
        card.appendChild(purp);
      }

      componentsList.appendChild(card);
    });
  }

  // -------------------------------------------------------------
  // Render Active Pins in Sideboard
  // -------------------------------------------------------------
  function renderConfiguredPins(pins) {
    currentPins = pins || [];
    pinsList.innerHTML = "";
    pinsCountBadge.textContent = `${currentPins.length} ${currentPins.length === 1 ? "Pin" : "Pins"}`;

    if (!currentPins.length) {
      pinsList.innerHTML = '<div class="pin-empty-text">No active pin allocations yet.</div>';
      return;
    }

    currentPins.forEach(p => {
      const item = document.createElement("div");
      item.className = "pin-item";

      const meta = document.createElement("div");
      meta.className = "pin-meta";

      const tag = document.createElement("span");
      tag.className = "pin-tag";
      tag.textContent = p.pin;

      const name = document.createElement("span");
      name.className = "pin-name";
      name.textContent = p.function || "Allocated Pin";

      meta.appendChild(tag);
      meta.appendChild(name);

      const detail = document.createElement("div");
      detail.className = "pin-detail";
      detail.textContent = p.target || p.note || "";

      item.appendChild(meta);
      if (detail.textContent) {
        item.appendChild(detail);
      }

      item.addEventListener("click", () => {
        showPinInspection(p.pin, p.function, p.note || "3.3V", p.target || "Active allocation");
      });

      pinsList.appendChild(item);
    });

    renderSingleVisualBoard(activeBoard, currentPins);
  }

  function renderSafetyFeedback(safety) {
    if (!safety || (safety.safe && !safety.warnings?.length)) {
      if (safetyCard) safetyCard.className = "safety-card hidden";
      return;
    }

    if (safety.errors && safety.errors.length) {
      if (safetyCard) {
        safetyCard.className = "safety-card";
        safetyTitle.textContent = "Safety Barrier Triggered";
        safetyMsg.textContent = safety.errors.join("\n");
      }
      if (settings.autoSideboard) showSideboard();
    } else if (safety.warnings && safety.warnings.length) {
      if (safetyCard) {
        safetyCard.className = "safety-card warning";
        safetyTitle.textContent = "Hardware Notice";
        safetyMsg.textContent = safety.warnings.join("\n");
      }
      if (settings.autoSideboard) showSideboard();
    } else {
      if (safetyCard) safetyCard.className = "safety-card hidden";
    }
  }

  // -------------------------------------------------------------
  // Textarea Auto-Resize & Submit Handling
  // -------------------------------------------------------------
  function autoResizeTextarea() {
    chatInput.style.height = "auto";
    chatInput.style.height = Math.min(chatInput.scrollHeight, 180) + "px";
    sendBtn.disabled = !chatInput.value.trim() || isGenerating;
  }

  function handleChatInput() {
    autoResizeTextarea();
    if (emptyState) {
      if (chatInput.value.trim().length > 0) {
        emptyState.style.display = "none";
      } else if (conversation.length === 0) {
        emptyState.style.display = "flex";
      }
    }
  }

  chatInput.addEventListener("input", handleChatInput);

  chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (!sendBtn.disabled) {
        chatForm.dispatchEvent(new Event("submit"));
      }
    }
  });

  // -------------------------------------------------------------
  // Send Message & Streaming Pipeline
  // -------------------------------------------------------------
  async function sendPrompt(promptText, { appendUser = true } = {}) {
    if (!promptText || isGenerating) return;

    isGenerating = true;
    sendBtn.disabled = true;

    if (emptyState) {
      emptyState.style.display = "none";
    }

    if (appendUser) {
      appendUserMessage(promptText);
      conversation.push({ role: "user", content: promptText });
    }

    const runBuildMode = buildMode;
    const showTrace = runBuildMode && settings.showTrace;
    const assistantRow = appendAssistantPlaceholder(runBuildMode, showTrace);
    const thoughtBox = assistantRow.querySelector(".thought-container");
    const contentEl = assistantRow.querySelector(".assistant-content");
    const elapsedEl = assistantRow.querySelector(".thinking-elapsed");

    const tStart = Date.now();
    const timerHandle = setInterval(() => {
      const sec = ((Date.now() - tStart) / 1000).toFixed(1);
      if (elapsedEl) elapsedEl.textContent = `${sec}s`;
      if (thoughtBox) {
        const s1 = thoughtBox.querySelector(".thought-step:nth-child(1) .thought-step-text");
        if (s1 && thoughtBox.querySelector(".thought-step:nth-child(1)").classList.contains("active")) {
          s1.textContent = `Streaming model output (${sec}s)…`;
        }
      }
    }, 150);

    let fullAssistantText = "";
    let lastMeta = null;

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: conversation,
          board_id: getApiBoardId(),
          build_mode: buildMode,
          temperature: Number(settings.temperature),
          max_tokens: Number(settings.maxTokens),
          top_p: Number(settings.topP),
          repeat_penalty: Number(settings.repeatPenalty),
          external_api: settings.useExternalApi ? {
            enabled: true,
            format: settings.apiFormat || "openai",
            base_url: settings.apiBaseUrl || "",
            model: settings.apiModel || "",
            api_key: settings.apiKey || ""
          } : null
        })
      });

      if (!response.ok) {
        throw new Error(`Server returned status ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buffer = "";

      if (thoughtBox) {
        updateThoughtStep(thoughtBox, 1, "active");
      }

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const jsonStr = line.replace("data: ", "").trim();
          if (!jsonStr) continue;

          try {
            const data = JSON.parse(jsonStr);

            if (data.token) {
              fullAssistantText += data.token;

              if (thoughtBox) {
                const sec = ((Date.now() - tStart) / 1000).toFixed(1);
                const s1 = thoughtBox.querySelector(".thought-step:nth-child(1) .thought-step-text");
                if (s1) {
                  s1.textContent = `Streaming model output (${fullAssistantText.length} chars · ${sec}s)`;
                }
              }

              renderMarkdown(contentEl, fullAssistantText);
              scrollToBottom();

              if (runBuildMode && settings.autoSideboard && (fullAssistantText.includes("```") || fullAssistantText.includes("| ---"))) {
                showSideboard();
              }
            }

            if (data.done && data.metadata) {
              lastMeta = data.metadata;
              const elapsed = ((Date.now() - tStart) / 1000).toFixed(1);

              if (thoughtBox) {
                const compCount = (lastMeta.components || []).length;
                const pinCount = (lastMeta.pins || []).length;
                const s1 = thoughtBox.querySelector(".thought-step:nth-child(1) .thought-step-text");
                const s2 = thoughtBox.querySelector(".thought-step:nth-child(2) .thought-step-text");
                const s3 = thoughtBox.querySelector(".thought-step:nth-child(3) .thought-step-text");

                if (s1) s1.textContent = `Streamed ${fullAssistantText.length} chars in ${elapsed}s`;
                updateThoughtStep(thoughtBox, 1, "completed");

                if (s2) s2.textContent = `Extracted ${compCount} component${compCount === 1 ? "" : "s"}, ${pinCount} pin${pinCount === 1 ? "" : "s"}`;
                updateThoughtStep(thoughtBox, 2, "completed");

                const safety = lastMeta.safety || { safe: true, errors: [], warnings: [] };
                const errCount = (safety.errors || []).length;
                const warnCount = (safety.warnings || []).length;
                if (s3) {
                  if (errCount > 0) {
                    s3.textContent = `Guardrails flagged ${errCount} error${errCount === 1 ? "" : "s"}`;
                  } else if (warnCount > 0) {
                    s3.textContent = `Guardrails passed with ${warnCount} notice${warnCount === 1 ? "" : "s"}`;
                  } else {
                    s3.textContent = "Hardware guardrails passed";
                  }
                }
                updateThoughtStep(thoughtBox, 3, "completed");
                finalizeThoughtBox(thoughtBox, elapsed);
              }

              if (lastMeta.board_id && !userSelectedBoard && settings.defaultBoard === "auto") {
                if (lastMeta.board_id === "esp32" && activeBoard !== "esp32") {
                  selectBoard("esp32");
                } else if (lastMeta.board_id === "stm32" && activeBoard !== "stm32") {
                  selectBoard("stm32");
                }
              }

              if (runBuildMode) {
                if (lastMeta.components && lastMeta.components.length) {
                  renderComponents(lastMeta.components);
                }
                if (lastMeta.pins && lastMeta.pins.length) {
                  renderConfiguredPins(lastMeta.pins);
                }
                if (lastMeta.has_code && lastMeta.code && settings.autoSideboard) {
                  showSideboard();
                }
                if (lastMeta.safety) {
                  renderSafetyFeedback(lastMeta.safety);
                }
              }
            }
          } catch (err) {
            console.error("JSON parse error:", err, jsonStr);
          }
        }
      }

      clearInterval(timerHandle);
      conversation.push({ role: "assistant", content: fullAssistantText });

      const elapsedFinal = ((Date.now() - tStart) / 1000).toFixed(1);
      const hasCodeBlocks = contentEl.querySelectorAll("pre").length > 0;
      if (runBuildMode) {
        enhanceCodeBlocksInChat(assistantRow, contentEl, true);
        appendStepReviewWidget(assistantRow, lastMeta);
      } else if (hasCodeBlocks) {
        enhanceCodeBlocksInChat(assistantRow, contentEl, false);
      }

      appendAssistantFooter(assistantRow, fullAssistantText, elapsedFinal);
    } catch (err) {
      clearInterval(timerHandle);
      console.error("Chat error:", err);
      contentEl.innerHTML = `<p style="color: #000000; font-weight: 600;">Unable to generate response: ${escapeHtml(err.message)}. Please verify the local server is running.</p>`;
    } finally {
      clearInterval(timerHandle);
      isGenerating = false;
      sendBtn.disabled = !chatInput.value.trim();
      chatInput.focus();
    }
  }

  chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const prompt = chatInput.value.trim();
    if (!prompt || isGenerating) return;
    chatInput.value = "";
    autoResizeTextarea();
    await sendPrompt(prompt, { appendUser: true });
  });

  // -------------------------------------------------------------
  // Honest Synthesis Trace Step Management
  // -------------------------------------------------------------
  function updateThoughtStep(container, stepIndex, state) {
    if (!container) return;
    const steps = container.querySelectorAll(".thought-step");
    if (stepIndex <= steps.length) {
      const step = steps[stepIndex - 1];
      step.className = `thought-step ${state}`;
      const icon = step.querySelector(".thought-step-icon");
      if (state === "completed") {
        icon.textContent = "✓";
      } else if (state === "active") {
        icon.textContent = "●";
      } else {
        icon.textContent = "○";
      }
    }
  }

  function finalizeThoughtBox(container, durationSec) {
    if (!container) return;
    const headerTitle = container.querySelector(".thought-title");
    const spinner = container.querySelector(".thought-spinner");
    if (spinner) spinner.style.display = "none";
    if (headerTitle) {
      headerTitle.textContent = `Synthesis trace (${durationSec}s)`;
    }
    setTimeout(() => {
      container.classList.add("collapsed");
    }, 1200);
  }

  // -------------------------------------------------------------
  // Message UI Rendering
  // -------------------------------------------------------------
  function appendUserMessage(text) {
    const row = document.createElement("div");
    row.className = "message-row user";

    const bubble = document.createElement("div");
    bubble.className = "user-bubble";
    bubble.textContent = text;

    row.appendChild(bubble);
    messagesList.appendChild(row);
    scrollToBottom();
  }

  function appendAssistantPlaceholder(isBuildMode = false, showTrace = false) {
    const row = document.createElement("div");
    row.className = "message-row assistant";

    if (isBuildMode && showTrace) {
      const thoughtBox = document.createElement("div");
      thoughtBox.className = "thought-container";
      thoughtBox.innerHTML = `
        <div class="thought-header">
          <div class="thought-indicator">
            <span class="thought-spinner"></span>
            <span class="thought-title">Synthesis trace…</span>
          </div>
          <span class="thought-chevron">▾</span>
        </div>
        <div class="thought-body">
          <div class="thought-step active">
            <span class="thought-step-icon">●</span>
            <span class="thought-step-text">Streaming model output (0.0s)…</span>
          </div>
          <div class="thought-step pending">
            <span class="thought-step-icon">○</span>
            <span class="thought-step-text">Extracting BOM &amp; pin assignments</span>
          </div>
          <div class="thought-step pending">
            <span class="thought-step-icon">○</span>
            <span class="thought-step-text">Hardware guardrails check</span>
          </div>
        </div>
      `;

      thoughtBox.querySelector(".thought-header").addEventListener("click", () => {
        thoughtBox.classList.toggle("collapsed");
      });

      row.appendChild(thoughtBox);
    }

    const content = document.createElement("div");
    content.className = "assistant-content";
    content.innerHTML = `
      <div class="chat-thinking-indicator">
        <span class="ai-bars" aria-hidden="true"><span></span><span></span><span></span></span>
        <span>${isBuildMode ? "Drafting firmware…" : "Generating response…"}</span>
        <span class="thinking-elapsed">0.0s</span>
      </div>
    `;

    row.appendChild(content);
    messagesList.appendChild(row);
    scrollToBottom();
    return row;
  }

  function appendAssistantFooter(assistantRow, rawText, elapsedSec) {
    // Remove Regenerate button from any previous rows so only latest can regenerate cleanly
    messagesList.querySelectorAll(".msg-regenerate-btn").forEach(btn => btn.remove());

    const footer = document.createElement("div");
    footer.className = "assistant-footer";

    const meta = document.createElement("span");
    meta.className = "assistant-meta";
    const boardLabel = activeBoard === "esp32" ? "ESP32 DevKit V1" : "STM32 Nucleo-L476RG";
    meta.textContent = `${boardLabel} · ${elapsedSec}s`;

    const actions = document.createElement("div");
    actions.className = "assistant-actions";

    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "msg-action-btn";
    copyBtn.innerHTML = `
      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
      <span>Copy</span>
    `;
    copyBtn.addEventListener("click", () => {
      navigator.clipboard.writeText(rawText);
      copyBtn.querySelector("span").textContent = "Copied";
      setTimeout(() => { copyBtn.querySelector("span").textContent = "Copy"; }, 1800);
    });

    const regenBtn = document.createElement("button");
    regenBtn.type = "button";
    regenBtn.className = "msg-action-btn msg-regenerate-btn";
    regenBtn.innerHTML = `
      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 4 23 10 17 10"></polyline><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"></path></svg>
      <span>Regenerate</span>
    `;
    regenBtn.addEventListener("click", async () => {
      if (isGenerating || conversation.length < 2) return;
      // Pop last assistant turn and re-run against the last user turn
      if (conversation[conversation.length - 1]?.role === "assistant") {
        conversation.pop();
      }
      const lastUser = conversation[conversation.length - 1];
      if (!lastUser || lastUser.role !== "user") return;
      assistantRow.remove();
      await sendPrompt(lastUser.content, { appendUser: false });
    });

    actions.appendChild(copyBtn);
    actions.appendChild(regenBtn);
    footer.appendChild(meta);
    footer.appendChild(actions);
    assistantRow.appendChild(footer);
    scrollToBottom();
  }

  function renderMarkdown(container, rawMarkdown) {
    if (window.marked) {
      container.innerHTML = marked.parse(rawMarkdown);
    } else {
      container.textContent = rawMarkdown;
    }
  }

  // -------------------------------------------------------------
  // IN-CHAT BUILD & UPLOAD ACTION CARD (ZERO FAKE CHECKMARKS)
  // -------------------------------------------------------------
  function enhanceCodeBlocksInChat(assistantRow, container, autoRun = false) {
    const pres = container.querySelectorAll("pre");
    pres.forEach(pre => {
      if (pre.parentElement.classList.contains("code-wrapper")) return;

      const codeEl = pre.querySelector("code");
      const codeText = codeEl ? codeEl.innerText : pre.innerText;
      const lineCount = codeText.split("\n").length;

      const wrapper = document.createElement("div");
      wrapper.className = "code-wrapper";

      const header = document.createElement("div");
      header.className = "code-header";

      const langSpan = document.createElement("span");
      langSpan.textContent = `${activeBoard === "esp32" ? "ESP32 C++" : "STM32 C"} · ${lineCount} lines`;

      const codeActions = document.createElement("div");
      codeActions.className = "code-actions";

      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "code-btn";
      copyBtn.innerHTML = `
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
        <span>Copy</span>
      `;
      copyBtn.addEventListener("click", () => {
        navigator.clipboard.writeText(codeText);
        copyBtn.querySelector("span").textContent = "Copied";
        setTimeout(() => {
          copyBtn.querySelector("span").textContent = "Copy";
        }, 1800);
      });

      codeActions.appendChild(copyBtn);
      header.appendChild(langSpan);
      header.appendChild(codeActions);

      pre.parentNode.insertBefore(wrapper, pre);
      wrapper.appendChild(header);
      wrapper.appendChild(pre);

      const isFirmwareBlock = /#include|int\s+main\s*\(|void\s+setup\s*\(|void\s+loop\s*\(/.test(codeText);
      if (!isFirmwareBlock) {
        return;
      }

      const actionCard = document.createElement("div");
      actionCard.className = "chat-action-card";

      const metaRow = document.createElement("div");
      metaRow.className = "chat-action-meta";
      metaRow.innerHTML = `
        <span>Target: <strong class="chat-target-tag">${activeBoard === "esp32" ? "ESP32 DevKit V1" : "STM32 Nucleo-L476RG"}</strong></span>
        <span>Hardware: ${detectedHardware?.connected ? escapeHtml(detectedHardware.port || "Connected") : "Not connected"}</span>
      `;

      const pipelineSteps = document.createElement("div");
      pipelineSteps.className = "chat-pipeline-steps";
      pipelineSteps.innerHTML = `
        <div class="pipeline-step step-safety">
          <span class="pipeline-step-icon">○</span>
          <span class="pipeline-step-text">Hardware Safety Guardrails</span>
        </div>
        <div class="pipeline-step step-compile">
          <span class="pipeline-step-icon">○</span>
          <span class="pipeline-step-text">Toolchain Compilation</span>
        </div>
        <div class="pipeline-step step-upload">
          <span class="pipeline-step-icon">○</span>
          <span class="pipeline-step-text">Hardware Flash &amp; Verify</span>
        </div>
      `;

      const btnRow = document.createElement("div");
      btnRow.className = "chat-action-buttons";

      const uploadBtn = document.createElement("button");
      uploadBtn.type = "button";
      uploadBtn.className = "chat-btn upload-primary";
      uploadBtn.innerHTML = `
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="17 8 12 3 7 8"></polyline><line x1="12" y1="3" x2="12" y2="15"></line></svg>
        <span>${autoRun ? "Re-Upload to Board" : "Build & Upload to Board"}</span>
      `;

      const viewMapBtn = document.createElement("button");
      viewMapBtn.type = "button";
      viewMapBtn.className = "chat-btn secondary-btn";
      viewMapBtn.innerHTML = `
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="4" y="4" width="16" height="16" rx="2"></rect><rect x="9" y="9" width="6" height="6"></rect></svg>
        <span>View Visual Board Map</span>
      `;
      viewMapBtn.addEventListener("click", showSideboard);

      const statusEl = document.createElement("div");
      statusEl.className = "chat-action-status loading";
      statusEl.textContent = autoRun
        ? `Running safety check & compiling for ${activeBoard === "esp32" ? "ESP32 DevKit V1" : "STM32 Nucleo-L476RG"}…`
        : "Idle — click Build & Upload to Board to run guardrails, compile, and flash.";

      const logToggleBtn = document.createElement("button");
      logToggleBtn.type = "button";
      logToggleBtn.className = "pipeline-log-toggle hidden";
      logToggleBtn.textContent = "Show compiler / tool log";

      const rawLogEl = document.createElement("pre");
      rawLogEl.className = "pipeline-raw-log hidden";

      logToggleBtn.addEventListener("click", () => {
        const isHidden = rawLogEl.classList.toggle("hidden");
        logToggleBtn.textContent = isHidden ? "Show compiler / tool log" : "Hide compiler / tool log";
      });

      uploadBtn.addEventListener("click", async () => {
        await executeAutoBuildUploadDebug(codeText, uploadBtn, statusEl, actionCard, logToggleBtn, rawLogEl);
      });

      btnRow.appendChild(uploadBtn);
      btnRow.appendChild(viewMapBtn);

      actionCard.appendChild(metaRow);
      actionCard.appendChild(pipelineSteps);
      actionCard.appendChild(btnRow);
      actionCard.appendChild(statusEl);
      actionCard.appendChild(logToggleBtn);
      actionCard.appendChild(rawLogEl);

      wrapper.parentNode.insertBefore(actionCard, wrapper.nextSibling);

      if (autoRun) {
        executeAutoBuildUploadDebug(codeText, uploadBtn, statusEl, actionCard, logToggleBtn, rawLogEl);
      }
    });
  }

  // -------------------------------------------------------------
  // REFINEMENT WIDGET (HONEST SUMMARY, NO FAKE CHECKLIST)
  // -------------------------------------------------------------
  function appendStepReviewWidget(assistantRow, meta) {
    if (assistantRow.querySelector(".step-review-card")) return;

    const compCount = (meta?.components || []).length;
    const pinCount = (meta?.pins || []).length;
    const isSafe = meta?.safety ? meta.safety.safe : true;
    const summaryText = `${compCount} BOM · ${pinCount} Pins · ${isSafe ? "Guardrails OK" : "Guardrails Flagged"}`;

    const reviewCard = document.createElement("div");
    reviewCard.className = "step-review-card";
    reviewCard.innerHTML = `
      <div class="step-review-header">
        <span class="step-review-title">Refine Pinout or Firmware</span>
        <span class="step-review-badge">${escapeHtml(summaryText)}</span>
      </div>
      <form class="step-review-form">
        <input type="text" class="step-review-input" placeholder="Request a pin change, peripheral switch, or firmware adjustment (e.g. 'Use PA6 instead of PA5')…">
        <button type="submit" class="step-review-btn">Apply Refinement</button>
      </form>
    `;

    const form = reviewCard.querySelector(".step-review-form");
    const input = reviewCard.querySelector(".step-review-input");

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const comment = input.value.trim();
      if (!comment || isGenerating) return;
      input.value = "";
      sendPrompt(`[Refinement Request]: ${comment}. Update the components, pin configuration, and firmware accordingly.`, { appendUser: true });
    });

    assistantRow.appendChild(reviewCard);
    scrollToBottom();
  }

  // -------------------------------------------------------------
  // Build, Upload, and Diagnostics Pipeline
  // -------------------------------------------------------------
  function setPipelineStep(el, state, iconChar) {
    if (!el) return;
    el.className = `pipeline-step ${el.classList[1]} ${state}`.trim();
    const icon = el.querySelector(".pipeline-step-icon");
    if (icon) icon.textContent = iconChar;
  }

  async function executeAutoBuildUploadDebug(code, uploadBtn, statusEl, actionCard, logToggleBtn, rawLogEl) {
    if (!code) return;
    uploadBtn.disabled = true;

    const safetyStep = actionCard.querySelector(".step-safety");
    const compileStep = actionCard.querySelector(".step-compile");
    const uploadStep = actionCard.querySelector(".step-upload");

    setPipelineStep(safetyStep, "active", "●");
    setPipelineStep(compileStep, "", "○");
    setPipelineStep(uploadStep, "", "○");

    if (logToggleBtn) logToggleBtn.classList.add("hidden");
    if (rawLogEl) {
      rawLogEl.classList.add("hidden");
      rawLogEl.textContent = "";
    }

    statusEl.className = "chat-action-status loading";
    statusEl.textContent = `Checking guardrails & compiling for ${(BOARD_DB[activeBoard]?.name) || activeBoard}…`;
    scrollToBottom();

    try {
      const res = await fetch("/api/build_upload", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          code: code,
          board_id: getApiBoardId()
        })
      });

      const result = await res.json();

      if (result.raw_error && logToggleBtn && rawLogEl) {
        rawLogEl.textContent = result.raw_error;
        logToggleBtn.classList.remove("hidden");
        logToggleBtn.textContent = "Show compiler / tool log";
      }

      if (result.step === "run" && result.success) {
        setPipelineStep(safetyStep, "completed", "✓");
        setPipelineStep(compileStep, "completed", "✓");
        setPipelineStep(uploadStep, "completed", "✓");
        statusEl.className = "chat-action-status success";
        statusEl.textContent = `Verified on hardware: ${result.message}`;
        uploadBtn.querySelector("span").textContent = "Re-Upload to Board";
      } else if (result.step === "ready_to_upload") {
        setPipelineStep(safetyStep, "completed", "✓");
        setPipelineStep(compileStep, "completed", "✓");
        setPipelineStep(uploadStep, "", "○");
        statusEl.className = "chat-action-status success";
        statusEl.textContent = result.message;
        uploadBtn.querySelector("span").textContent = "Upload to Board";
      } else if (result.step === "safety_barrier") {
        setPipelineStep(safetyStep, "error", "✕");
        statusEl.className = "chat-action-status error";
        statusEl.textContent = result.message;
        renderSafetyFeedback({ safe: false, errors: [result.message], warnings: [] });
      } else if (result.step === "build") {
        setPipelineStep(safetyStep, "completed", "✓");
        setPipelineStep(compileStep, "error", "✕");
        statusEl.className = "chat-action-status error";
        statusEl.textContent = `Compilation failed: ${result.message}`;
      } else {
        setPipelineStep(safetyStep, "completed", "✓");
        setPipelineStep(compileStep, "completed", "✓");
        setPipelineStep(uploadStep, "error", "✕");
        statusEl.className = "chat-action-status error";
        statusEl.textContent = result.message || "Upload failed.";
      }
    } catch (e) {
      statusEl.className = "chat-action-status error";
      statusEl.textContent = `Build pipeline error: ${e.message}`;
    } finally {
      uploadBtn.disabled = false;
      scrollToBottom();
    }
  }

  // -------------------------------------------------------------
  // SETTINGS MODAL & REAL BACKEND DIAGNOSTICS
  // -------------------------------------------------------------
  function syncSettingsUI() {
    settingTemp.value = settings.temperature;
    settingTempVal.textContent = Number(settings.temperature).toFixed(2);
    settingMaxTokens.value = settings.maxTokens;
    settingMaxTokensVal.textContent = String(settings.maxTokens);
    settingTopP.value = settings.topP;
    settingTopPVal.textContent = Number(settings.topP).toFixed(2);
    settingRepeatPenalty.value = settings.repeatPenalty;
    settingRepeatPenaltyVal.textContent = Number(settings.repeatPenalty).toFixed(2);

    if (settingUseExternalApi) settingUseExternalApi.checked = Boolean(settings.useExternalApi);
    if (settingApiFormat) settingApiFormat.value = settings.apiFormat || "openai";
    if (settingApiBaseUrl) settingApiBaseUrl.value = settings.apiBaseUrl || "";
    if (settingApiModel) settingApiModel.value = settings.apiModel || "";
    if (settingApiKey) settingApiKey.value = settings.apiKey || "";

    settingDefaultBoard.value = settings.defaultBoard;
    settingPollInterval.value = String(settings.pollInterval);
    settingDefaultBuildMode.checked = Boolean(settings.defaultBuildMode);
    settingAutoSideboard.checked = Boolean(settings.autoSideboard);
    settingSkipSplash.checked = Boolean(settings.skipSplash);
    settingShowTrace.checked = Boolean(settings.showTrace);
  }

  async function refreshDiagnostics() {
    try {
      const res = await fetch("/api/status");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();

      if (diagModelName) diagModelName.textContent = data.model_name || "Unknown";
      if (diagModelState) {
        const loadStr = data.model_load_ms ? ` (${(data.model_load_ms / 1000).toFixed(1)}s)` : "";
        diagModelState.textContent = `${data.model_state || (data.model_loaded ? "loaded" : "idle")}${loadStr}`;
      }
      if (diagModelSize) diagModelSize.textContent = data.model_size_bytes ? formatBytes(data.model_size_bytes) : "Missing";
      if (diagModelCtx) diagModelCtx.textContent = `${data.n_ctx || "—"} ctx / ${data.n_threads || "—"} threads`;

      const tools = data.toolchains || {};
      const labels = {
        arm_gcc: "ARM GCC (arm-none-eabi-gcc)",
        stm32_cli: "STM32CubeProgrammer CLI",
        pio: "PlatformIO CLI (pio)",
        esptool: "Espressif esptool"
      };
      if (diagToolchainTable) {
        diagToolchainTable.innerHTML = Object.keys(labels).map(key => {
          const info = tools[key] || { available: false, path: null };
          return `
            <div class="diag-row">
              <div>
                <div class="diag-name">${escapeHtml(labels[key])}</div>
                <div class="diag-path">${escapeHtml(info.path || "Not found on system")}</div>
              </div>
              <span class="diag-status ${info.available ? "ok" : ""}">${info.available ? "Available" : "Missing"}</span>
            </div>
          `;
        }).join("");
      }

      const sec = data.security_protocols || {};
      if (diagSecurityTable) {
        diagSecurityTable.innerHTML = Object.entries(sec).map(([k, v]) => `
          <div class="diag-row">
            <span class="diag-name">${escapeHtml(k.replace(/_/g, " "))}</span>
            <span class="diag-path">${escapeHtml(String(v))}</span>
          </div>
        `).join("");
      }
    } catch (e) {
      if (diagModelState) diagModelState.textContent = `Offline (${e.message})`;
    }
  }

  function openSettingsModal(section = "inference") {
    syncSettingsUI();
    switchSettingsPane(section);
    settingsModal.classList.remove("hidden");
    refreshDiagnostics();
    checkHardwareStatus();
  }

  function closeSettingsModal() {
    settingsModal.classList.add("hidden");
  }

  function switchSettingsPane(section) {
    settingsNavItems.forEach(btn => {
      btn.classList.toggle("active", btn.getAttribute("data-section") === section);
    });
    Object.entries(settingsPanes).forEach(([key, pane]) => {
      if (pane) pane.classList.toggle("active", key === section);
    });
  }

  openSettingsBtn.addEventListener("click", () => openSettingsModal("inference"));
  settingsCloseBtn.addEventListener("click", closeSettingsModal);
  settingsModal.addEventListener("click", (e) => {
    if (e.target === settingsModal) closeSettingsModal();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !settingsModal.classList.contains("hidden")) {
      closeSettingsModal();
    } else if ((e.ctrlKey || e.metaKey) && e.key === ",") {
      e.preventDefault();
      if (settingsModal.classList.contains("hidden")) {
        openSettingsModal("inference");
      } else {
        closeSettingsModal();
      }
    }
  });

  settingsNavItems.forEach(btn => {
    btn.addEventListener("click", () => switchSettingsPane(btn.getAttribute("data-section")));
  });

  settingTemp.addEventListener("input", () => {
    settings.temperature = Number(settingTemp.value);
    settingTempVal.textContent = settings.temperature.toFixed(2);
    saveSettings();
  });

  settingMaxTokens.addEventListener("input", () => {
    settings.maxTokens = Number(settingMaxTokens.value);
    settingMaxTokensVal.textContent = String(settings.maxTokens);
    saveSettings();
  });

  settingTopP.addEventListener("input", () => {
    settings.topP = Number(settingTopP.value);
    settingTopPVal.textContent = settings.topP.toFixed(2);
    saveSettings();
  });

  settingRepeatPenalty.addEventListener("input", () => {
    settings.repeatPenalty = Number(settingRepeatPenalty.value);
    settingRepeatPenaltyVal.textContent = settings.repeatPenalty.toFixed(2);
    saveSettings();
  });

  if (settingUseExternalApi) {
    settingUseExternalApi.addEventListener("change", () => {
      settings.useExternalApi = settingUseExternalApi.checked;
      saveSettings();
    });
  }
  if (settingApiFormat) {
    settingApiFormat.addEventListener("change", () => {
      settings.apiFormat = settingApiFormat.value;
      if (!settings.apiBaseUrl || settings.apiBaseUrl.includes("api.openai.com") || settings.apiBaseUrl.includes("api.anthropic.com") || settings.apiBaseUrl.includes("generativelanguage.googleapis.com")) {
        if (settings.apiFormat === "anthropic") settings.apiBaseUrl = "https://api.anthropic.com/v1";
        else if (settings.apiFormat === "gemini") settings.apiBaseUrl = "https://generativelanguage.googleapis.com/v1beta";
        else settings.apiBaseUrl = "https://api.openai.com/v1";
        if (settingApiBaseUrl) settingApiBaseUrl.value = settings.apiBaseUrl;
      }
      saveSettings();
    });
  }
  if (settingApiBaseUrl) {
    settingApiBaseUrl.addEventListener("input", () => {
      settings.apiBaseUrl = settingApiBaseUrl.value.trim();
      saveSettings();
    });
  }
  if (settingApiModel) {
    settingApiModel.addEventListener("input", () => {
      settings.apiModel = settingApiModel.value.trim();
      saveSettings();
    });
  }
  if (settingApiKey) {
    settingApiKey.addEventListener("input", () => {
      settings.apiKey = settingApiKey.value.trim();
      saveSettings();
    });
  }
  if (testExternalApiBtn) {
    testExternalApiBtn.addEventListener("click", async () => {
      if (externalApiTestStatus) externalApiTestStatus.textContent = "Testing API connection…";
      try {
        const res = await fetch("/api/test_external_api", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            format: settings.apiFormat || "openai",
            base_url: settings.apiBaseUrl || "",
            model: settings.apiModel || "",
            api_key: settings.apiKey || ""
          })
        });
        const data = await res.json();
        if (externalApiTestStatus) {
          externalApiTestStatus.textContent = data.ok ? `Verified: ${data.message}` : `Failed: ${data.message}`;
        }
      } catch (err) {
        if (externalApiTestStatus) externalApiTestStatus.textContent = `Error: ${err.message}`;
      }
    });
  }

  resetInferenceBtn.addEventListener("click", () => {
    settings.temperature = DEFAULT_SETTINGS.temperature;
    settings.maxTokens = DEFAULT_SETTINGS.maxTokens;
    settings.topP = DEFAULT_SETTINGS.topP;
    settings.repeatPenalty = DEFAULT_SETTINGS.repeatPenalty;
    saveSettings();
    syncSettingsUI();
  });

  settingDefaultBoard.addEventListener("change", () => {
    settings.defaultBoard = settingDefaultBoard.value;
    saveSettings();
    if (settings.defaultBoard === "stm32" || settings.defaultBoard === "esp32") {
      selectBoard(settings.defaultBoard, true);
    } else {
      userSelectedBoard = false;
      checkHardwareStatus();
    }
  });

  settingPollInterval.addEventListener("change", () => {
    settings.pollInterval = Number(settingPollInterval.value);
    saveSettings();
    configureHardwarePolling();
  });

  settingDefaultBuildMode.addEventListener("change", () => {
    settings.defaultBuildMode = settingDefaultBuildMode.checked;
    saveSettings();
  });

  settingAutoSideboard.addEventListener("change", () => {
    settings.autoSideboard = settingAutoSideboard.checked;
    saveSettings();
  });

  settingSkipSplash.addEventListener("change", () => {
    settings.skipSplash = settingSkipSplash.checked;
    saveSettings();
  });

  settingShowTrace.addEventListener("change", () => {
    settings.showTrace = settingShowTrace.checked;
    saveSettings();
  });

  refreshModelStatusBtn.addEventListener("click", refreshDiagnostics);
  refreshDiagnosticsBtn.addEventListener("click", refreshDiagnostics);
  scanHardwareNowBtn.addEventListener("click", checkHardwareStatus);

  replayIntroBtn.addEventListener("click", () => {
    closeSettingsModal();
    runStartupSequence(true);
  });

  clearChatBtn.addEventListener("click", () => {
    if (isGenerating) return;
    conversation.length = 0;
    messagesList.innerHTML = "";
    renderComponents([]);
    renderConfiguredPins([]);
    renderSafetyFeedback(null);
    if (emptyState) emptyState.style.display = "flex";
    closeSettingsModal();
    chatInput.focus();
  });

  function scrollToBottom() {
    chatScroll.scrollTop = chatScroll.scrollHeight;
  }

  // Initialize specs and single visual vector board
  updateBoardSpecs(activeBoard);
  renderSingleVisualBoard(activeBoard, currentPins);

  if (window.location.hash.includes("sideboard")) {
    showSideboard();
  }
  if (window.location.hash.includes("esp32")) {
    selectBoard("esp32", true);
  }
  if (window.location.hash.includes("settings")) {
    dismissStartupOverlay();
    openSettingsModal("inference");
  }
});
