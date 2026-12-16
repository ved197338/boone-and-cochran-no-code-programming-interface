"""
Low-poly UI components, modern typography, and Real Board Visualizer for Boone and Cochran No-Code Programming Interface.
Design inspired by ChatGPT and Claude:
- Crisp vector typography (helvetica / nimbus sans l, courier / nimbus mono l).
- Pure white background (#FFFFFF), crisp black text (#000000).
- NO lines or borders anywhere, with the ONLY EXCEPTION being tables.
- Visual mapping showing exactly HOW pins are configured (mode, voltage, wiring, role).
"""

import os
from pathlib import Path
import tkinter as tk
from typing import Dict, List, Any, Optional, Tuple, Callable
from PIL import Image, ImageTk

# Color Palette (Strict Low-Poly Monochromatic / Clean Facets)
BG_WHITE = "#FFFFFF"
TEXT_BLACK = "#000000"
TEXT_MUTED = "#666666"

FACET_LIGHT_1 = "#FBFBFC"
FACET_LIGHT_2 = "#F3F4F6"
FACET_LIGHT_3 = "#E5E7EB"
FACET_LIGHT_4 = "#D1D5DB"

ACCENT_BLACK = "#000000"
ACCENT_DARK = "#1E1E1E"

TABLE_BORDER = "#000000"
TABLE_HEADER_BG = "#ECEEF1"
TABLE_CELL_BG = "#FFFFFF"
TABLE_ALT_BG = "#F8F9FA"

# Typography (Resolves cleanly to TrueType vector fonts on Linux)
FONT_TITLE = ("helvetica", 16, "bold")
FONT_SUBTITLE = ("helvetica", 10)
FONT_HEADING = ("helvetica", 11, "bold")
FONT_BODY = ("helvetica", 10)
FONT_BODY_BOLD = ("helvetica", 10, "bold")
FONT_SMALL = ("helvetica", 8)
FONT_SMALL_BOLD = ("helvetica", 8, "bold")
FONT_CODE = ("courier", 9)

ASSETS_DIR = Path(__file__).parent / "assets"

# Normalized board pin coordinates (0.0 to 1.0) for visual pin mapping overlays
STM32_PIN_COORDS: Dict[str, Tuple[float, float]] = {
    # Onboard indicators & buttons
    "PA5": (0.648, 0.506),    # User LD2 Green LED
    "PC13": (0.387, 0.355),   # User B1 Blue Button
    # CN8 Analog Header (Left)
    "PA0": (0.250, 0.640),    # A0
    "PA1": (0.250, 0.670),    # A1
    "PA4": (0.250, 0.700),    # A2
    "PB0": (0.250, 0.730),    # A3
    "PC1": (0.250, 0.760),    # A4
    "PC0": (0.250, 0.790),    # A5
    # CN5 Digital Header (Top Right)
    "PB8": (0.750, 0.420),    # D15 SCL
    "PB9": (0.750, 0.450),    # D14 SDA
    "PA6": (0.750, 0.490),    # D12 MISO
    "PA7": (0.750, 0.520),    # D11 MOSI
    "PB6": (0.750, 0.550),    # D10 PWM
    "PC7": (0.750, 0.580),    # D9 PWM
    "PA9": (0.750, 0.610),    # D8
    # CN9 Digital Header (Bottom Right)
    "PA8": (0.750, 0.640),    # D7
    "PB10": (0.750, 0.670),   # D6 PWM
    "PB4": (0.750, 0.700),    # D5 PWM
    "PB5": (0.750, 0.730),    # D4
    "PB3": (0.750, 0.760),    # D3 PWM
    "PA10": (0.750, 0.790),   # D2
    "PA2": (0.750, 0.820),    # D1 TX
    "PA3": (0.750, 0.850),    # D0 RX
}

ESP32_PIN_COORDS: Dict[str, Tuple[float, float]] = {
    # Onboard indicators & buttons
    "GPIO2": (0.380, 0.720),   # Onboard Blue LED
    "GPIO0": (0.620, 0.720),   # BOOT Button
    # Left Header (Pins 1-15)
    "GPIO36": (0.080, 0.250),  # VP
    "GPIO39": (0.080, 0.300),  # VN
    "GPIO34": (0.080, 0.350),  # D34
    "GPIO35": (0.080, 0.400),  # D35
    "GPIO32": (0.080, 0.450),  # D32
    "GPIO33": (0.080, 0.500),  # D33
    "GPIO25": (0.080, 0.550),  # D25
    "GPIO26": (0.080, 0.600),  # D26
    "GPIO27": (0.080, 0.650),  # D27
    "GPIO14": (0.080, 0.700),  # D14
    "GPIO12": (0.080, 0.750),  # D12
    "GPIO13": (0.080, 0.850),  # D13
    # Right Header (Pins 16-30)
    "GPIO23": (0.920, 0.150),  # D23
    "GPIO22": (0.920, 0.200),  # D22 SCL
    "GPIO1": (0.920, 0.250),   # TX0
    "GPIO3": (0.920, 0.300),   # RX0
    "GPIO21": (0.920, 0.350),  # D21 SDA
    "GPIO19": (0.920, 0.400),  # D19
    "GPIO18": (0.920, 0.450),  # D18
    "GPIO5": (0.920, 0.500),   # D5
    "GPIO17": (0.920, 0.550),  # TX2
    "GPIO16": (0.920, 0.600),  # RX2
    "GPIO4": (0.920, 0.650),   # D4
    "GPIO15": (0.920, 0.750),  # D15
}


class PolyTable(tk.Frame):
    """
    Table widget with explicit borders and cell grid lines.
    This is the ONLY exception where borders and lines are permitted.
    """
    def __init__(
        self,
        parent,
        columns: List[str],
        col_widths: Optional[List[int]] = None,
        **kwargs
    ):
        super().__init__(
            parent,
            bg=TABLE_BORDER,
            bd=1,
            relief="solid",
            highlightthickness=0,
            **kwargs
        )
        self.columns = columns
        self.col_widths = col_widths or [14] * len(columns)
        self.rows_data: List[List[str]] = []
        self._build_header()

    def _build_header(self):
        self.header_frame = tk.Frame(self, bg=TABLE_BORDER, bd=0, highlightthickness=0)
        self.header_frame.pack(fill="x", side="top")

        for idx, col_name in enumerate(self.columns):
            w = self.col_widths[idx] if idx < len(self.col_widths) else 14
            cell = tk.Label(
                self.header_frame,
                text=col_name,
                font=FONT_SMALL_BOLD,
                fg=TEXT_BLACK,
                bg=TABLE_HEADER_BG,
                width=w,
                anchor="w",
                padx=8,
                pady=6,
                bd=0,
                highlightthickness=0,
            )
            cell.pack(side="left", fill="both", expand=True, padx=(0, 1 if idx < len(self.columns) - 1 else 0))

        self.body_frame = tk.Frame(self, bg=TABLE_BORDER, bd=0, highlightthickness=0)
        self.body_frame.pack(fill="both", expand=True, side="top", pady=(1, 0))

    def set_data(self, rows: List[List[str]]):
        self.clear()
        self.rows_data = rows

        if not rows:
            empty_row = tk.Frame(self.body_frame, bg=TABLE_CELL_BG, bd=0, highlightthickness=0)
            empty_row.pack(fill="x", expand=True)
            lbl = tk.Label(
                empty_row,
                text="No items configured.",
                font=FONT_SMALL,
                fg=TEXT_MUTED,
                bg=TABLE_CELL_BG,
                pady=8
            )
            lbl.pack()
            return

        for r_idx, row in enumerate(rows):
            row_frame = tk.Frame(self.body_frame, bg=TABLE_BORDER, bd=0, highlightthickness=0)
            row_frame.pack(fill="x", side="top", pady=(0, 1 if r_idx < len(rows) - 1 else 0))

            bg_color = TABLE_CELL_BG if r_idx % 2 == 0 else TABLE_ALT_BG

            for c_idx, val in enumerate(row):
                w = self.col_widths[c_idx] if c_idx < len(self.col_widths) else 14
                cell = tk.Label(
                    row_frame,
                    text=str(val),
                    font=FONT_SMALL,
                    fg=TEXT_BLACK,
                    bg=bg_color,
                    width=w,
                    anchor="w",
                    padx=8,
                    pady=5,
                    bd=0,
                    highlightthickness=0,
                )
                cell.pack(side="left", fill="both", expand=True, padx=(0, 1 if c_idx < len(row) - 1 else 0))

    def clear(self):
        for widget in self.body_frame.winfo_children():
            widget.destroy()
        self.rows_data = []


class RealBoardSideboard(tk.Frame):
    """
    High-fidelity Sideboard displaying real board visual assets from the web,
    live pin configuration callouts, detected board indicator, and active pin table.
    """
    def __init__(self, parent, width: int = 460, **kwargs):
        super().__init__(parent, bg=BG_WHITE, bd=0, highlightthickness=0, width=width, **kwargs)
        self.board_id = "stm32_l476rg"
        self.assigned_pins: List[Dict[str, Any]] = []
        self._photo_ref = None

        self._build_sideboard_ui()

    def _build_sideboard_ui(self):
        # 1. Header with Board Name & Auto-detect indicator
        self.head_frame = tk.Frame(self, bg=FACET_LIGHT_2, bd=0, highlightthickness=0)
        self.head_frame.pack(fill="x", side="top", padx=8, pady=(8, 4))

        self.lbl_board_title = tk.Label(
            self.head_frame,
            text="STM32 Nucleo-L476RG",
            font=FONT_HEADING,
            fg=TEXT_BLACK,
            bg=FACET_LIGHT_2,
            bd=0
        )
        self.lbl_board_title.pack(anchor="w", padx=10, pady=(6, 2))

        self.lbl_hardware_status = tk.Label(
            self.head_frame,
            text="Board: Searching for USB connection...",
            font=FONT_SMALL,
            fg=TEXT_MUTED,
            bg=FACET_LIGHT_2,
            bd=0
        )
        self.lbl_hardware_status.pack(anchor="w", padx=10, pady=(0, 6))

        # 2. Canvas with Real Board Image & Overlay
        self.canvas_width = 440
        self.canvas_height = 390

        self.canvas = tk.Canvas(
            self,
            width=self.canvas_width,
            height=self.canvas_height,
            bg=BG_WHITE,
            bd=0,
            highlightthickness=0
        )
        self.canvas.pack(side="top", padx=8, pady=4)

        # 3. Active Pins Configuration Table (with table borders!)
        self.pin_list_frame = tk.Frame(self, bg=BG_WHITE, bd=0, highlightthickness=0)
        self.pin_list_frame.pack(fill="x", side="top", padx=8, pady=(4, 8))

        lbl_pins = tk.Label(
            self.pin_list_frame,
            text="Pin Configuration Mapping:",
            font=FONT_BODY_BOLD,
            fg=TEXT_BLACK,
            bg=BG_WHITE,
            bd=0
        )
        lbl_pins.pack(anchor="w", pady=(0, 4))

        self.side_pin_table = PolyTable(
            self.pin_list_frame,
            columns=["Pin", "Header", "Mode", "Role", "Wire To"],
            col_widths=[6, 8, 12, 12, 16]
        )
        self.side_pin_table.pack(fill="x")

        # Initial render
        self.render_board()

    def set_board(self, board_id: str, assigned_pins: Optional[List[Dict[str, Any]]] = None):
        self.board_id = board_id
        if board_id == "stm32_l476rg":
            self.lbl_board_title.configure(text="STM32 Nucleo-L476RG")
        else:
            self.lbl_board_title.configure(text="ESP32 DevKit V1")

        if assigned_pins is not None:
            self.assigned_pins = assigned_pins
            table_rows = []
            for p in assigned_pins:
                # Format detailed pin configuration
                mode_str = self._format_pin_mode(p)
                table_rows.append([
                    p.get("pin", ""),
                    p.get("header", "Header"),
                    mode_str,
                    p.get("function", ""),
                    p.get("wire_to", "")
                ])
            self.side_pin_table.set_data(table_rows)

        self.render_board()

    def _format_pin_mode(self, pin_dict: Dict[str, Any]) -> str:
        """Translates function to explicit hardware configuration mode."""
        func = pin_dict.get("function", "")
        if "LED" in func or "Output" in func or "Relay" in func:
            return "Output (Push-Pull, 3.3V)"
        elif "Button" in func or "Input" in func:
            return "Input (Pull-Up, 3.3V)"
        elif "ADC" in func or "Analog" in func:
            return "Analog In (ADC 12-bit)"
        elif "I2C" in func:
            return "I2C Bus (Open-Drain)"
        elif "PWM" in func or "Servo" in func:
            return "PWM Timer (Alternate Func)"
        elif "Serial" in func or "UART" in func:
            return "UART Serial (3.3V)"
        return "GPIO"

    def set_hardware_status(self, connected: bool, desc: str):
        if connected:
            self.lbl_hardware_status.configure(
                text=f"Auto-detected: {desc}",
                fg="#000000",
                font=FONT_SMALL_BOLD
            )
        else:
            self.lbl_hardware_status.configure(
                text="No board plugged in. Ready when connected.",
                fg=TEXT_MUTED,
                font=FONT_SMALL
            )

    def render_board(self):
        self.canvas.delete("all")

        if self.board_id == "stm32_l476rg":
            img_path = ASSETS_DIR / "nucleo.png"
            max_size = (390, 370)
        else:
            disp_path = ASSETS_DIR / "esp32_display.png"
            img_path = disp_path if disp_path.exists() else (ASSETS_DIR / "esp32_pinout.png")
            max_size = (410, 250)

        if not img_path.exists():
            self.canvas.create_text(
                self.canvas_width // 2,
                self.canvas_height // 2,
                text="Board visual asset loading...",
                fill=TEXT_MUTED,
                font=FONT_BODY
            )
            return

        try:
            pil_img = Image.open(img_path).copy()
            pil_img.thumbnail(max_size, Image.Resampling.BILINEAR)
            self._photo_ref = ImageTk.PhotoImage(pil_img)

            nw, nh = pil_img.size
            img_x = (self.canvas_width - nw) // 2
            img_y = (self.canvas_height - nh) // 2
            self.canvas.create_image(img_x, img_y, anchor="nw", image=self._photo_ref)

            # Draw visual pin mapping overlay showing HOW pins are configured
            self._draw_pin_configuration_overlays(img_x, img_y, nw, nh)

        except Exception as e:
            self.canvas.create_text(
                self.canvas_width // 2,
                self.canvas_height // 2,
                text=f"Image error: {e}",
                fill=TEXT_MUTED,
                font=FONT_SMALL
            )

    def _draw_pin_configuration_overlays(self, img_x: int, img_y: int, nw: int, nh: int):
        """
        Draws precise, clean visual mapping on top of the board image:
        - Highlights exact physical pin positions with high-contrast target circles.
        - Draws clean leader lines connecting to low-poly faceted configuration badges.
        - Shows: Pin Name, Hardware Mode (e.g. OUTPUT, PULLUP), Role, and Voltage.
        """
        coords_map = STM32_PIN_COORDS if self.board_id == "stm32_l476rg" else ESP32_PIN_COORDS

        for idx, p in enumerate(self.assigned_pins):
            pname = p.get("pin", "").upper()
            role = p.get("function", "")
            mode_desc = self._format_pin_mode(p)

            if pname in coords_map:
                nx, ny = coords_map[pname]
                px = img_x + int(nx * nw)
                py = img_y + int(ny * nh)

                # 1. Physical Pin Highlight Circle
                radius = 6
                self.canvas.create_oval(
                    px - radius, py - radius, px + radius, py + radius,
                    fill=ACCENT_BLACK, outline="#FFFFFF", width=1
                )
                self.canvas.create_oval(
                    px - 2, py - 2, px + 2, py + 2,
                    fill="#FFFFFF", outline="", width=0
                )

                # 2. Leader Line & Configuration Badge
                side = "right" if nx < 0.5 else "left"
                card_w = 175
                card_h = 32

                if side == "right":
                    card_x = max(10, px - card_w - 20)
                    card_y = min(self.canvas_height - card_h - 10, max(10, py - card_h // 2))
                    line_end_x = card_x + card_w
                    line_end_y = card_y + card_h // 2
                else:
                    card_x = min(self.canvas_width - card_w - 10, px + 20)
                    card_y = min(self.canvas_height - card_h - 10, max(10, py - card_h // 2))
                    line_end_x = card_x
                    line_end_y = card_y + card_h // 2

                # Draw leader line (clean solid black connecting pin to badge)
                self.canvas.create_line(px, py, line_end_x, line_end_y, fill=ACCENT_BLACK, width=1)

                # Low-poly faceted configuration badge (White box with Black border per table exception)
                self.canvas.create_rectangle(
                    card_x, card_y, card_x + card_w, card_y + card_h,
                    fill="#FFFFFF", outline=TABLE_BORDER, width=1
                )

                # Header bar of badge
                self.canvas.create_rectangle(
                    card_x, card_y, card_x + card_w, card_y + 14,
                    fill=ACCENT_BLACK, outline="", width=0
                )
                # Pin name & Voltage in badge header
                self.canvas.create_text(
                    card_x + 6, card_y + 7,
                    text=f"{pname} • 3.3V",
                    font=FONT_SMALL_BOLD,
                    fill="#FFFFFF",
                    anchor="w"
                )

                # Role & Configured Mode text
                short_mode = mode_desc.split("(")[0].strip()
                self.canvas.create_text(
                    card_x + 6, card_y + 23,
                    text=f"{role} [{short_mode}]",
                    font=FONT_SMALL,
                    fill=TEXT_BLACK,
                    anchor="w"
                )
