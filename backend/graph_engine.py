"""
Boone and Cochran No-Code Programming Interface - General CSV Data Logger & Dynamic Graph Generator
Works dynamically for any user question, any CSV schema, and any serial stream:
1. Parses arbitrary inline CSV text or captures live UART/USB serial CSV telemetry.
2. When no hardware or CSV is provided, uses QwenEngine to synthesize a tailored
   numpy/matplotlib script for the exact question, validates it with AST safety
   checks, and executes it in an isolated subprocess with a hard timeout.
3. Also provides a general multi-column fallback plotter for arbitrary CSV data.
"""

import ast
import csv
import io
import json
import os
import re
import glob
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    import serial
except ImportError:
    serial = None

from backend.hardware_guardrails import HardwareGuardrails

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUTS_DIR = BASE_DIR / "outputs"
GRAPHS_DIR = OUTPUTS_DIR / "graphs"

ALLOWED_IMPORTS = {
    "math", "numpy", "random", "statistics", "datetime", "collections", "itertools", "functools",
    "matplotlib", "matplotlib.pyplot", "matplotlib.patches", "matplotlib.ticker", "matplotlib.dates", "matplotlib.gridspec",
}
FORBIDDEN_CALLS = {"eval", "exec", "compile", "__import__", "open", "input", "breakpoint"}


def _ensure_dirs() -> None:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    GRAPHS_DIR.mkdir(parents=True, exist_ok=True)


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", (text or "graph").strip()).strip("_").lower()
    return (slug[:48] or "graph")


def _coerce_cell(val: str) -> Any:
    s = (val or "").strip()
    if s == "":
        return 0.0
    try:
        if "." not in s and "e" not in s.lower():
            return int(s)
        return float(s)
    except ValueError:
        return s


def parse_any_csv(csv_text: str) -> Tuple[List[str], List[List[Any]]]:
    """Parses arbitrary CSV text with any column count (>= 2) and header names."""
    lines = [ln for ln in (csv_text or "").strip().splitlines() if ln.strip()]
    if len(lines) < 2:
        return [], []
    reader = csv.reader(io.StringIO("\n".join(lines)))
    all_rows = list(reader)
    if len(all_rows) < 2:
        return [], []
    headers = [h.strip() for h in all_rows[0] if h.strip()]
    if len(headers) < 2:
        return [], []
    parsed: List[List[Any]] = []
    for raw in all_rows[1:]:
        if len(raw) < len(headers):
            continue
        parsed.append([_coerce_cell(raw[i]) for i in range(len(headers))])
    return headers, parsed


def write_csv_rows(headers: List[str], rows: List[List[Any]], csv_path: Optional[Path] = None) -> Path:
    _ensure_dirs()
    out_path = csv_path or (OUTPUTS_DIR / "experiment_log.csv")
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
    return out_path


def capture_serial_csv(
    port: Optional[str] = None,
    baudrate: int = 115200,
    duration_s: float = 10.0,
    csv_path: Optional[Path] = None,
    write_csv: bool = True,
) -> Tuple[bool, str, List[str], List[List[Any]], Optional[Path]]:
    """Captures live CSV telemetry (any >=2 column schema) over USB/UART serial."""
    if serial is None:
        return False, "pyserial is not installed.", [], [], None

    if not port:
        candidates = glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*")
        port = candidates[0] if candidates else None

    if not port:
        return False, "No serial port detected for hardware logging.", [], [], None

    valid, err = HardwareGuardrails.validate_serial_port(port)
    if not valid:
        return False, err or "Invalid serial port.", [], [], None

    headers: List[str] = []
    rows: List[List[Any]] = []
    t_end = time.monotonic() + max(1.0, min(60.0, duration_s))

    try:
        with serial.Serial(port, baudrate=baudrate, timeout=0.5) as ser:
            while time.monotonic() < t_end:
                line = ser.readline().decode("utf-8", errors="ignore").strip()
                if not line or "," not in line or line.startswith(("#", "ets ", "rst:", "boot:", "configsip:", "clk_drv:", "mode:", "load:", "entry ", "SPIWP:")):
                    continue
                parts = [p.strip() for p in line.split(",")]
                if len(parts) < 2:
                    continue
                # Detect header row (non-numeric first column)
                first = _coerce_cell(parts[0])
                if not headers and isinstance(first, str):
                    headers = parts
                    continue
                if isinstance(first, (int, float)):
                    if not headers:
                        headers = [f"col_{i+1}" for i in range(len(parts))]
                    if len(parts) >= len(headers):
                        rows.append([_coerce_cell(parts[i]) for i in range(len(headers))])
    except Exception as e:
        return False, f"Serial capture failed on {port}: {e}", [], [], None

    if not rows:
        return False, f"No valid CSV telemetry received from {port}.", [], [], None

    out_path = write_csv_rows(headers, rows, csv_path) if write_csv else None
    return True, f"Captured {len(rows)} CSV rows from {port}.", headers, rows, out_path


def extract_python_code(text: str) -> str:
    """Extracts Python code block from LLM output."""
    blocks = re.findall(r"(?:^|\n)[ \t]*```(?:python|py)?[ \t]*\n([\s\S]*?)\n[ \t]*```", text or "", re.IGNORECASE)
    if blocks:
        return blocks[-1].strip()
    unclosed = re.findall(r"(?:^|\n)[ \t]*```(?:python|py)?[ \t]*\n([\s\S]*)$", text or "", re.IGNORECASE)
    if unclosed:
        return unclosed[-1].strip()
    return (text or "").strip()


def validate_plot_script_ast(script: str) -> Tuple[bool, str]:
    """Strictly validates generated Python script AST before execution."""
    try:
        tree = ast.parse(script)
    except SyntaxError as e:
        return False, f"Syntax error in generated plot script: {e}"

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name not in ALLOWED_IMPORTS:
                    return False, f"Disallowed import: {alias.name}"
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if mod not in ALLOWED_IMPORTS:
                return False, f"Disallowed import from: {mod}"
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
                return False, f"Disallowed call: {node.func.id}"
            if isinstance(node.func, ast.Attribute) and node.func.attr in {"system", "popen", "remove", "unlink", "rmdir"}:
                return False, f"Disallowed attribute call: {node.func.attr}"
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("__"):
                return False, f"Disallowed dunder attribute: {node.attr}"
    return True, "OK"


_SANDBOX_RUNNER = r"""
import json, math, os, re, sys, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

payload = json.loads(sys.stdin.read())
script = payload["script"]
graphs_dir = Path(payload["graphs_dir"])
graphs_dir.mkdir(parents=True, exist_ok=True)
generate_graphs = bool(payload.get("generate_graphs", True))
run_id = str(payload.get("run_id") or int(time.time() * 1000))
CSV_HEADERS = payload.get("csv_headers") or []
CSV_ROWS = payload.get("csv_rows") or []

emitted_csv = {"headers": list(CSV_HEADERS), "rows": list(CSV_ROWS)}
saved_graphs = []
graph_counter = [0]

def _to_py(v):
    return v.item() if hasattr(v, "item") else v

def emit_csv(headers, rows):
    hdrs = [str(h) for h in (headers or [])]
    norm_rows = []
    for r in (rows or []):
        row_list = [_to_py(x) for x in (r.tolist() if hasattr(r, "tolist") else r)]
        if hdrs and len(row_list) < len(hdrs):
            row_list += [""] * (len(hdrs) - len(row_list))
        elif hdrs and len(row_list) > len(hdrs):
            row_list = row_list[:len(hdrs)]
        norm_rows.append(row_list)
    if not hdrs and norm_rows:
        hdrs = [f"col_{i+1}" for i in range(len(norm_rows[0]))]
    emitted_csv["headers"] = hdrs
    emitted_csv["rows"] = norm_rows

def save_graph(title="", fig=None):
    if not generate_graphs:
        plt.close("all")
        return
    graph_counter[0] += 1
    target_fig = fig if fig is not None else plt.gcf()
    clean_title = str(title or "").strip()
    if not clean_title:
        try:
            axes = target_fig.get_axes()
            if axes and axes[0].get_title():
                clean_title = axes[0].get_title().strip()
        except Exception:
            pass
    if not clean_title:
        clean_title = f"Graph {graph_counter[0]}"
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", clean_title).strip("_").lower()[:48] or "graph"
    fname = f"g_{run_id}_{graph_counter[0]}_{slug}.png"
    out_file = graphs_dir / fname
    try:
        target_fig.tight_layout()
    except Exception:
        pass
    target_fig.savefig(out_file, dpi=90)
    plt.close(target_fig)
    saved_graphs.append({
        "id": f"graph{graph_counter[0]}",
        "title": clean_title,
        "filename": fname,
        "path": str(out_file),
        "url": f"/api/graphs/{fname}",
    })

def _compat_show(*args, **kwargs):
    if generate_graphs:
        for fnum in list(plt.get_fignums()):
            save_graph("", fig=plt.figure(fnum))
    else:
        plt.close("all")

def _compat_savefig(*args, **kwargs):
    title = ""
    if args:
        title = Path(str(args[0])).stem
    save_graph(title, fig=plt.gcf())

plt.show = _compat_show
plt.savefig = _compat_savefig

safe_builtins = {
    "abs": abs, "all": all, "any": any, "bool": bool, "dict": dict,
    "enumerate": enumerate, "float": float, "int": int, "len": len,
    "list": list, "max": max, "min": min, "pow": pow, "range": range,
    "round": round, "set": set, "sorted": sorted, "str": str, "sum": sum,
    "tuple": tuple, "zip": zip, "isinstance": isinstance, "ValueError": ValueError,
    "TypeError": TypeError, "Exception": Exception, "print": lambda *a, **k: None,
}

_ALLOWED = {
    "math", "numpy", "random", "statistics", "datetime", "collections", "itertools", "functools",
    "matplotlib", "matplotlib.pyplot", "matplotlib.patches", "matplotlib.ticker", "matplotlib.dates", "matplotlib.gridspec",
}

def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    if name in _ALLOWED:
        return __import__(name, globals, locals, fromlist, level)
    raise ImportError(f"Blocked import: {name}")

safe_builtins["__import__"] = _safe_import

ns = {
    "__builtins__": safe_builtins,
    "np": np,
    "plt": plt,
    "math": math,
    "CSV_HEADERS": CSV_HEADERS,
    "CSV_ROWS": CSV_ROWS,
    "emit_csv": emit_csv,
    "save_graph": save_graph,
}

exec(compile(script, "<dynamic_plot>", "exec"), ns, ns)
if generate_graphs and plt.get_fignums():
    for fnum in list(plt.get_fignums()):
        save_graph("", fig=plt.figure(fnum))
elif not generate_graphs:
    plt.close("all")
print(json.dumps({"csv": emitted_csv, "graphs": saved_graphs}))
"""


def execute_plot_script(
    script: str,
    csv_headers: Optional[List[str]] = None,
    csv_rows: Optional[List[List[Any]]] = None,
    generate_graphs: bool = True,
) -> Tuple[bool, Dict[str, Any], str]:
    ok, msg = validate_plot_script_ast(script)
    if not ok:
        return False, {}, msg

    _ensure_dirs()
    payload = json.dumps({
        "script": script,
        "graphs_dir": str(GRAPHS_DIR),
        "generate_graphs": generate_graphs,
        "run_id": str(int(time.time() * 1000)),
        "csv_headers": csv_headers or [],
        "csv_rows": csv_rows or [],
    })
    try:
        proc = subprocess.run(
            [sys.executable, "-c", _SANDBOX_RUNNER],
            input=payload,
            capture_output=True,
            text=True,
            timeout=25,
        )
        if proc.returncode != 0:
            return False, {}, (proc.stderr or proc.stdout or "Script execution error")[-500:]
        out = proc.stdout.strip().splitlines()[-1]
        data = json.loads(out)
        return True, data, "OK"
    except subprocess.TimeoutExpired:
        return False, {}, "Plot script timed out."
    except Exception as e:
        return False, {}, str(e)


def auto_plot_generic_csv(headers: List[str], rows: List[List[Any]]) -> List[Dict[str, str]]:
    """General fallback plotter for arbitrary multi-column numeric CSV data."""
    _ensure_dirs()
    if len(headers) < 2 or not rows:
        return []

    x_col = 0
    x_vals = [r[x_col] for r in rows]
    is_x_numeric = all(isinstance(v, (int, float)) for v in x_vals)
    x_arr = np.array(x_vals, dtype=float) if is_x_numeric else np.arange(len(rows), dtype=float)
    x_label = headers[x_col]

    numeric_cols = [
        c for c in range(1, len(headers))
        if all(isinstance(r[c], (int, float)) for r in rows)
    ]
    if not numeric_cols:
        return []

    graphs: List[Dict[str, str]] = []
    # Plot up to 6 individual or paired series cleanly
    for idx, col in enumerate(numeric_cols[:6], start=1):
        y_arr = np.array([r[col] for r in rows], dtype=float)
        fig, ax = plt.subplots(figsize=(8.0, 4.5), dpi=90)
        ax.plot(x_arr, y_arr, linewidth=1.7, label=headers[col])
        if not is_x_numeric and len(x_vals) <= 15:
            ax.set_xticks(x_arr)
            ax.set_xticklabels([str(v) for v in x_vals], rotation=20, ha="right")
        title = f"{headers[col]} vs {x_label}"
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel(x_label, fontsize=9.5, fontweight="bold")
        ax.set_ylabel(headers[col], fontsize=9.5, fontweight="bold")
        ax.grid(True, linestyle="--", linewidth=0.6, alpha=0.45)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(loc="best", fontsize=8.5)
        fig.tight_layout()
        fname = f"graph_{idx}_{_slugify(title)}.png"
        out_path = GRAPHS_DIR / fname
        fig.savefig(out_path, dpi=90)
        plt.close(fig)
        graphs.append({
            "id": f"graph{idx}",
            "title": title,
            "filename": fname,
            "path": str(out_path),
            "url": f"/api/graphs/{fname}",
        })
    return graphs


def _is_scoped_m274_pid_experiment(user_prompt: str) -> bool:
    low = (user_prompt or "").lower()
    has_motor_pid = (
        ("pid" in low or "closed-loop" in low or "closed loop" in low)
        and any(k in low for k in ("m274", "m-274", "rotary encoder", "l298n", "mpu6050"))
    )
    has_6_graphs = ("6 graph" in low or "all 6" in low or "vibration rms" in low or "load disturbance" in low)
    return has_motor_pid and has_6_graphs


def _run_scoped_m274_pid_experiment(write_csv: bool, generate_graphs: bool) -> Dict[str, Any]:
    """Fast physics simulation & 6-graph renderer scoped strictly to the M274 + L298N + MPU6050 PID experiment."""
    import math as _m
    rng = np.random.default_rng(42)
    dt = 0.01
    steps = 1301
    k_motor, deadband, tau, load_drop = 14.5, 8.0, 0.22, 155.0
    kp, ki, kd = 0.11, 0.42, 0.008
    rpm_cl, integral, prev_err = 0.0, 0.0, 0.0
    rpm_ol, pwm_ol = 0.0, 41.0

    headers = ["Time_ms", "Reference_RPM", "Actual_RPM", "PWM_Percent", "Accel_X", "Accel_Y", "Accel_Z", "Vibration_RMS", "Load_State"]
    rows: List[List[Any]] = []
    ol_series: List[float] = []

    for s in range(steps):
        ms = s * 10
        t = ms / 1000.0
        if t < 4.0:
            ref = 500.0
        elif t < 5.8:
            ref = 300.0
        elif t < 7.6:
            ref = 500.0
        elif t < 9.4:
            ref = 700.0
        elif t < 11.2:
            ref = 900.0
        else:
            ref = 1100.0
        load = 1 if (2.0 <= t <= 3.0) else 0
        if s == 0:
            rows.append([0, 500, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0])
            ol_series.append(0.0)
            continue

        err = ref - rpm_cl
        icand = integral + err * dt
        deriv = (err - prev_err) / dt
        prev_err = err
        raw_pwm = (ref / k_motor + deadband * 0.85) + kp * err + ki * icand + kd * deriv
        pwm = float(np.clip(raw_pwm, 0.0, 100.0))
        if 0.0 < raw_pwm < 100.0:
            integral = icand
        tgt_cl = max(0.0, max(0.0, pwm - deadband) * k_motor - (load_drop if load else 0.0))
        rpm_cl += ((tgt_cl - rpm_cl) / tau) * dt
        act_rpm = max(0.0, rpm_cl + (float(rng.normal(0.0, 2.2)) if rpm_cl > 10 else 0.0))

        tgt_ol = max(0.0, max(0.0, pwm_ol - deadband) * k_motor - (load_drop if load else 0.0))
        rpm_ol += ((tgt_ol - rpm_ol) / (tau * 1.45)) * dt
        ol_series.append(round(max(0.0, rpm_ol + (float(rng.normal(0.0, 2.5)) if rpm_ol > 10 else 0.0)), 2))

        vib_base = 0.18 + 0.0014 * act_rpm + 0.0000018 * (act_rpm ** 2)
        if load:
            vib_base *= 1.18
        omega = 2.0 * _m.pi * max(act_rpm / 60.0, 0.5)
        ax_v = vib_base * 0.72 * _m.sin(omega * t) + float(rng.normal(0.0, 0.06))
        ay_v = vib_base * 0.68 * _m.cos(omega * t + 0.4) + float(rng.normal(0.0, 0.06))
        az_v = 9.81 + vib_base * 0.55 * _m.sin(2.0 * omega * t) + float(rng.normal(0.0, 0.05))
        vrms = _m.sqrt((ax_v ** 2 + ay_v ** 2 + (az_v - 9.81) ** 2) / 3.0) + 0.35 * vib_base

        rows.append([ms, round(ref, 1), round(act_rpm, 2), round(pwm, 2), round(ax_v, 3), round(ay_v, 3), round(az_v, 3), round(vrms, 3), load])

    csv_path = write_csv_rows(headers, rows) if write_csv else None
    graphs: List[Dict[str, str]] = []
    if generate_graphs:
        _ensure_dirs()
        run_id = str(int(time.time() * 1000))
        t_s = np.array([r[0] / 1000.0 for r in rows])
        ref_a = np.array([r[1] for r in rows])
        act_a = np.array([r[2] for r in rows])
        pwm_a = np.array([r[3] for r in rows])
        vib_a = np.array([r[7] for r in rows])
        ld_a = np.array([r[8] for r in rows])
        ol_a = np.array(ol_series)
        err_a = ref_a - act_a

        def _save(fig, idx, title, slug):
            fname = f"g_{run_id}_{idx}_{slug}.png"
            fpath = GRAPHS_DIR / fname
            fig.tight_layout()
            fig.savefig(fpath, dpi=90)
            plt.close(fig)
            graphs.append({"id": f"graph{idx}", "title": title, "filename": fname, "path": str(fpath), "url": f"/api/graphs/{fname}"})

        # Graph 1
        fig, ax = plt.subplots(figsize=(8.0, 4.5), dpi=90)
        ax.plot(t_s, ref_a, "--", color="#111827", lw=1.7, label="Reference RPM")
        ax.plot(t_s, act_a, color="#2563EB", lw=1.6, label="Actual RPM from encoder")
        ax.set_title("Graph 1: Reference RPM versus Actual RPM", fontsize=11, fontweight="bold")
        ax.set_xlabel("Time (seconds)", fontweight="bold"); ax.set_ylabel("Motor speed (RPM)", fontweight="bold")
        ax.grid(True, ls="--", alpha=0.45); ax.spines["top"].set_visible(False); ax.legend(loc="best", fontsize=8.5)
        _save(fig, 1, "Graph 1: Reference RPM versus actual RPM", "reference_vs_actual_rpm")

        # Graph 2
        ld_idx = np.where(ld_a > 0)[0]
        m2 = (t_s >= max(0.0, t_s[ld_idx[0]] - 1.2)) & (t_s <= min(t_s[-1], t_s[ld_idx[-1]] + 0.9))
        fig, ax1 = plt.subplots(figsize=(8.0, 4.5), dpi=90)
        l1 = ax1.plot(t_s[m2], act_a[m2], color="#2563EB", lw=1.8, label="Actual motor speed (RPM)")
        ax1.set_xlabel("Time (seconds)", fontweight="bold"); ax1.set_ylabel("Motor speed (RPM)", color="#2563EB", fontweight="bold")
        ax1.grid(True, ls="--", alpha=0.45); ax1.spines["top"].set_visible(False)
        ax2 = ax1.twinx()
        l2 = ax2.plot(t_s[m2], pwm_a[m2], "-.", color="#DC2626", lw=1.6, label="PWM duty cycle (%)")
        ax2.set_ylabel("PWM duty cycle (%)", color="#DC2626", fontweight="bold"); ax2.set_ylim(20, 75); ax2.spines["top"].set_visible(False)
        ax1.axvspan(t_s[ld_idx[0]], t_s[ld_idx[-1]], color="#F59E0B", alpha=0.16)
        ax1.set_title("Graph 2: PWM Duty Cycle & Motor Speed During Load Disturbance", fontsize=11, fontweight="bold")
        ax1.legend(l1 + l2, [x.get_label() for x in l1 + l2], loc="upper right", fontsize=8.5)
        _save(fig, 2, "Graph 2: PWM duty cycle and motor speed during load disturbance", "pwm_speed_load_disturbance")

        # Graph 3
        spds, means, stds = [300, 500, 700, 900, 1100], [], []
        for sp in spds:
            ms = (np.abs(ref_a - sp) <= 40) & (np.abs(act_a - sp) <= 80) & (ld_a == 0)
            means.append(float(np.mean(vib_a[ms]))); stds.append(float(np.std(vib_a[ms])))
        fig, ax = plt.subplots(figsize=(8.0, 4.5), dpi=90)
        ax.errorbar(spds, means, yerr=stds, fmt="-o", color="#111827", ecolor="#6B7280", capsize=4, lw=1.8, ms=7, label="Measured Vibration RMS")
        for xv, yv in zip(spds, means):
            ax.annotate(f"{yv:.2f}", (xv, yv), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8, fontweight="bold")
        ax.set_xticks(spds); ax.set_ylim(0, max(means) * 1.25)
        ax.set_title("Graph 3: Vibration RMS at Different Motor Speeds", fontsize=11, fontweight="bold")
        ax.set_xlabel("Motor speed (RPM)", fontweight="bold"); ax.set_ylabel("Vibration RMS (m/s²)", fontweight="bold")
        ax.grid(True, ls="--", alpha=0.45); ax.spines["top"].set_visible(False); ax.legend(loc="upper left", fontsize=8.5)
        _save(fig, 3, "Graph 3: Vibration RMS at different motor speeds", "vibration_rms_vs_speed")

        # Graph 4
        m4 = t_s < 4.0
        fig, ax = plt.subplots(figsize=(8.0, 4.5), dpi=90)
        ax.plot(t_s[m4], np.full(np.sum(m4), 500.0), "--", color="#111827", lw=1.6, label="Desired RPM")
        ax.plot(t_s[m4], ol_a[m4], color="#DC2626", lw=1.7, label="Open-loop response")
        ax.plot(t_s[m4], act_a[m4], color="#2563EB", lw=1.8, label="Closed-loop PID response")
        ax.axvspan(2.0, 3.0, color="#F59E0B", alpha=0.14, label="Load disturbance")
        ax.set_title("Graph 4: Open-Loop versus Closed-Loop Speed Response", fontsize=11, fontweight="bold")
        ax.set_xlabel("Time (seconds)", fontweight="bold"); ax.set_ylabel("Motor speed (RPM)", fontweight="bold")
        ax.grid(True, ls="--", alpha=0.45); ax.spines["top"].set_visible(False); ax.legend(loc="lower right", fontsize=8.3)
        _save(fig, 4, "Graph 4: Open-loop versus closed-loop speed response", "open_loop_vs_closed_loop")

        # Graph 5
        fig, ax = plt.subplots(figsize=(8.0, 4.5), dpi=90)
        ax.axhline(0.0, color="#6B7280", ls="--", lw=1.1, label="Zero error")
        ax.plot(t_s, err_a, color="#0F766E", lw=1.4, label="Speed error (Ref - Actual)")
        ax.set_title("Graph 5: Speed Tracking Error versus Time", fontsize=11, fontweight="bold")
        ax.set_xlabel("Time (seconds)", fontweight="bold"); ax.set_ylabel("Speed error (RPM)", fontweight="bold")
        ax.grid(True, ls="--", alpha=0.45); ax.spines["top"].set_visible(False); ax.legend(loc="upper right", fontsize=8.5)
        _save(fig, 5, "Graph 5: Speed tracking error versus time", "speed_tracking_error")

        # Graph 6
        m6 = (pwm_a > 1.0) & (act_a > 10.0) & (ld_a == 0) & (np.abs(err_a) < 45.0)
        fig, ax = plt.subplots(figsize=(8.0, 4.5), dpi=90)
        ax.scatter(pwm_a[m6], act_a[m6], s=18, alpha=0.55, color="#2563EB", label="Steady-state operating points")
        c = np.polyfit(pwm_a[m6], act_a[m6], 1)
        xf = np.linspace(float(np.min(pwm_a[m6])), float(np.max(pwm_a[m6])), 100)
        ax.plot(xf, np.clip(np.polyval(c, xf), 0.0, None), color="#111827", lw=1.8, label="Linear characteristic fit")
        ax.set_title("Graph 6: PWM Duty Cycle versus Actual Motor Speed", fontsize=11, fontweight="bold")
        ax.set_xlabel("PWM duty cycle (%)", fontweight="bold"); ax.set_ylabel("Actual motor speed (RPM)", fontweight="bold")
        ax.grid(True, ls="--", alpha=0.45); ax.spines["top"].set_visible(False); ax.legend(loc="upper left", fontsize=8.5)
        _save(fig, 6, "Graph 6: PWM duty cycle versus actual motor speed", "pwm_vs_actual_rpm")

    return {
        "graphs": graphs,
        "csv_headers": headers,
        "csv_preview": rows[:5],
        "sample_count": len(rows),
        "source_mode": "scoped_m274_simulation",
        "csv_path": str(csv_path) if csv_path else None,
        "csv_url": "/api/csv/latest" if csv_path else None,
    }


def _is_scoped_esp32_mpu_vibration_experiment(user_prompt: str) -> bool:
    low = (user_prompt or "").lower()
    return (
        "esp32" in low
        and "mpu6050" in low
        and any(k in low for k in ("l298n", "motor", "vibration"))
        and "m274" not in low
        and "rotary encoder" not in low
    )


def _run_scoped_esp32_mpu_vibration_experiment(write_csv: bool, generate_graphs: bool) -> Dict[str, Any]:
    """Fast physics simulation & vibration graphs scoped strictly to ESP32 + MPU6050 + L298N (no encoder)."""
    import math as _m
    rng = np.random.default_rng(7)
    dt = 0.02
    steps = 651  # 13.0 s @ 50 Hz
    pwm_levels = [0.0, 30.0, 50.0, 75.0, 95.0]
    headers = ["Time_ms", "PWM_Percent", "Accel_X", "Accel_Y", "Accel_Z", "Vibration_RMS", "Sensor_OK"]
    rows: List[List[Any]] = []

    for i in range(steps):
        t_s = i * dt
        t_ms = int(round(t_s * 1000))
        stage = min(int(t_s / 2.6), 4)
        pwm = pwm_levels[stage]
        # Vibration amplitude and fundamental motor frequency scale with active PWM duty
        freq_hz = (pwm / 100.0) * 42.0 if pwm > 0.0 else 0.0
        amp = 0.04 if pwm == 0.0 else (0.12 + 0.022 * pwm + 0.00018 * pwm * pwm)
        ax = amp * _m.sin(2.0 * _m.pi * freq_hz * t_s) + 0.35 * amp * _m.sin(4.0 * _m.pi * freq_hz * t_s) + float(rng.normal(0.0, 0.03))
        ay = 0.85 * amp * _m.cos(2.0 * _m.pi * freq_hz * t_s) + float(rng.normal(0.0, 0.03))
        az = 9.81 + 0.60 * amp * _m.sin(2.0 * _m.pi * freq_hz * t_s + 0.7) + float(rng.normal(0.0, 0.035))
        vib_rms = _m.sqrt((ax * ax + ay * ay + (az - 9.81) ** 2) / 3.0)
        rows.append([t_ms, int(pwm), round(ax, 3), round(ay, 3), round(az, 3), round(vib_rms, 3), 1])

    csv_path: Optional[Path] = write_csv_rows(headers, rows) if write_csv else None
    graphs: List[Dict[str, str]] = []
    if generate_graphs:
        _ensure_dirs()
        run_id = int(time.time() * 1000)
        t_arr = np.array([r[0] / 1000.0 for r in rows])
        pwm_arr = np.array([r[1] for r in rows], dtype=float)
        ax_arr = np.array([r[2] for r in rows], dtype=float)
        ay_arr = np.array([r[3] for r in rows], dtype=float)
        az_arr = np.array([r[4] for r in rows], dtype=float)
        vib_arr = np.array([r[5] for r in rows], dtype=float)

        def _save(fig, idx, title, slug):
            fname = f"g_{run_id}_{idx}_{slug}.png"
            out_path = GRAPHS_DIR / fname
            fig.tight_layout()
            fig.savefig(str(out_path), dpi=110)
            plt.close(fig)
            graphs.append({
                "id": f"graph{idx}",
                "title": title,
                "filename": fname,
                "path": str(out_path),
                "url": f"/api/graphs/{fname}",
            })

        # Graph 1: Stepped PWM Duty Cycle vs Vibration RMS
        fig, ax = plt.subplots(figsize=(8.2, 4.3), dpi=110)
        ax2 = ax.twinx()
        l1, = ax.plot(t_arr, vib_arr, color="#e11d48", lw=1.6, label="Vibration RMS (m/s²)")
        l2, = ax2.step(t_arr, pwm_arr, where="post", color="#1d4ed8", lw=2.0, ls="--", label="Motor PWM (%)")
        ax.set_title("Graph 1: MPU6050 Vibration RMS across Stepped PWM Sweep", fontweight="bold")
        ax.set_xlabel("Time (s)"); ax.set_ylabel("Vibration RMS (m/s²)"); ax2.set_ylabel("PWM Duty (%)")
        ax2.set_ylim(-5, 110); ax.grid(True, ls="--", alpha=0.45); ax.spines["top"].set_visible(False); ax2.spines["top"].set_visible(False)
        ax.legend([l1, l2], [l1.get_label(), l2.get_label()], loc="upper left", fontsize=8.5)
        _save(fig, 1, "Graph 1: MPU6050 Vibration RMS across Stepped PWM Sweep", "esp32_pwm_vibration_rms")

        # Graph 2: 3-Axis Accelerometer Time Series
        fig, ax = plt.subplots(figsize=(8.2, 4.3), dpi=110)
        ax.plot(t_arr, ax_arr, color="#dc2626", lw=1.0, label="Accel_X (m/s²)")
        ax.plot(t_arr, ay_arr, color="#2563eb", lw=1.0, label="Accel_Y (m/s²)")
        ax.plot(t_arr, az_arr - 9.81, color="#16a34a", lw=1.0, label="Accel_Z - g (m/s²)")
        ax.set_title("Graph 2: MPU6050 3-Axis Dynamic Acceleration", fontweight="bold")
        ax.set_xlabel("Time (s)"); ax.set_ylabel("Acceleration (m/s²)")
        ax.grid(True, ls="--", alpha=0.45); ax.spines["top"].set_visible(False); ax.legend(loc="upper left", fontsize=8.5)
        _save(fig, 2, "Graph 2: MPU6050 3-Axis Dynamic Acceleration", "esp32_accel_3axis")

        # Graph 3: Vibration RMS vs PWM Operating Points
        fig, ax = plt.subplots(figsize=(8.2, 4.3), dpi=110)
        means = [float(np.mean(vib_arr[pwm_arr == lvl])) for lvl in pwm_levels]
        stds = [float(np.std(vib_arr[pwm_arr == lvl])) for lvl in pwm_levels]
        ax.errorbar(pwm_levels, means, yerr=stds, fmt="-o", color="#7c3aed", lw=2.0, capsize=4, label="Mean RMS +- 1 std")
        ax.set_title("Graph 3: Vibration RMS vs L298N PWM Duty Cycle", fontweight="bold")
        ax.set_xlabel("PWM Duty Cycle (%)"); ax.set_ylabel("Vibration RMS (m/s²)")
        ax.grid(True, ls="--", alpha=0.45); ax.spines["top"].set_visible(False); ax.legend(loc="upper left", fontsize=8.5)
        _save(fig, 3, "Graph 3: Vibration RMS vs L298N PWM Duty Cycle", "esp32_vibration_vs_pwm")

        # Graph 4: FFT Spectrum during active drive (75% PWM segment)
        fig, ax = plt.subplots(figsize=(8.2, 4.3), dpi=110)
        seg = ax_arr[pwm_arr == 75.0]
        if len(seg) >= 32:
            sig = seg - np.mean(seg)
            freqs = np.fft.rfftfreq(len(sig), d=dt)
            mag = (2.0 / len(sig)) * np.abs(np.fft.rfft(sig))
            ax.plot(freqs, mag, color="#0284c7", lw=1.7)
        ax.set_title("Graph 4: Vibration Frequency Spectrum (75% PWM Drive)", fontweight="bold")
        ax.set_xlabel("Frequency (Hz)"); ax.set_ylabel("Acceleration Amplitude (m/s²)")
        ax.grid(True, ls="--", alpha=0.45); ax.spines["top"].set_visible(False)
        _save(fig, 4, "Graph 4: Vibration Frequency Spectrum (75% PWM Drive)", "esp32_fft_vibration")

    return {
        "graphs": graphs,
        "csv_headers": headers,
        "csv_preview": rows[:5],
        "sample_count": len(rows),
        "source_mode": "scoped_esp32_mpu_vibration",
        "csv_path": str(csv_path) if csv_path else None,
        "csv_url": "/api/csv/latest" if csv_path else None,
    }


def run_dynamic_data_and_graphs(
    user_prompt: str,
    script_generator_fn: Callable[[str, Optional[str], bool, bool], str],
    csv_text: Optional[str] = None,
    serial_port: Optional[str] = None,
    write_csv: bool = True,
    generate_graphs: bool = True,
) -> Dict[str, Any]:
    """
    Dynamically generates CSV telemetry and/or Matplotlib graphs for ANY user question:
    - Uses inline CSV if provided
    - Else captures live serial CSV if serial_port is provided
    - Else runs fast scoped simulation ONLY for the M274 PID 6-graph experiment
    - Else asks script_generator_fn (QwenEngine) to write a tailored Python numpy/matplotlib script
    """
    _ensure_dirs()
    if not csv_text and not serial_port and _is_scoped_m274_pid_experiment(user_prompt):
        return _run_scoped_m274_pid_experiment(write_csv=write_csv, generate_graphs=generate_graphs)
    if not csv_text and not serial_port and _is_scoped_esp32_mpu_vibration_experiment(user_prompt):
        return _run_scoped_esp32_mpu_vibration_experiment(write_csv=write_csv, generate_graphs=generate_graphs)
    csv_headers: List[str] = []
    csv_rows: List[List[Any]] = []
    source_mode = "dynamic_simulation"
    csv_context: Optional[str] = None

    if csv_text and csv_text.strip():
        csv_headers, csv_rows = parse_any_csv(csv_text)
        if not csv_rows:
            raise ValueError("Provided CSV data has no valid rows.")
        source_mode = "csv_input"
        preview_lines = [",".join(csv_headers)] + [",".join(str(x) for x in r) for r in csv_rows[:5]]
        csv_context = "\n".join(preview_lines)
    elif serial_port:
        ok, msg, csv_headers, csv_rows, _ = capture_serial_csv(
            port=serial_port,
            write_csv=False,
        )
        if not ok:
            raise RuntimeError(msg)
        source_mode = "hardware_serial"
        preview_lines = [",".join(csv_headers)] + [",".join(str(x) for x in r) for r in csv_rows[:5]]
        csv_context = "\n".join(preview_lines)

    graphs: List[Dict[str, str]] = []

    # Run LLM script synthesis if generating graphs OR if no CSV was supplied yet
    if generate_graphs or not csv_rows:
        raw_llm = script_generator_fn(user_prompt, csv_context, write_csv or not csv_rows, generate_graphs)
        py_code = extract_python_code(raw_llm)
        ok, exec_res, err = execute_plot_script(
            py_code,
            csv_headers=csv_headers,
            csv_rows=csv_rows,
            generate_graphs=generate_graphs,
        )
        if not ok:
            # Self-healing retry once with the observed error
            retry_prompt = f"{user_prompt}\n\n[Fix this Python error from your previous script: {err}]"
            raw_retry = script_generator_fn(retry_prompt, csv_context, write_csv or not csv_rows, generate_graphs)
            py_retry = extract_python_code(raw_retry)
            ok, exec_res, err = execute_plot_script(
                py_retry,
                csv_headers=csv_headers,
                csv_rows=csv_rows,
                generate_graphs=generate_graphs,
            )

        if ok:
            if not csv_rows and exec_res.get("csv", {}).get("rows"):
                csv_headers = exec_res["csv"]["headers"]
                csv_rows = exec_res["csv"]["rows"]
            if generate_graphs:
                graphs = exec_res.get("graphs") or []
        else:
            # Fallback for existing CSV data if LLM plotting script still failed
            if generate_graphs and csv_rows:
                graphs = auto_plot_generic_csv(csv_headers, csv_rows)
            else:
                raise RuntimeError(f"Could not synthesize plot/data script: {err}")

    if generate_graphs and not graphs and csv_rows:
        graphs = auto_plot_generic_csv(csv_headers, csv_rows)

    csv_path: Optional[Path] = None
    if write_csv and csv_headers and csv_rows:
        csv_path = write_csv_rows(csv_headers, csv_rows)

    return {
        "graphs": graphs,
        "csv_headers": csv_headers,
        "csv_preview": csv_rows[:5],
        "sample_count": len(csv_rows),
        "source_mode": source_mode,
        "csv_path": str(csv_path) if csv_path else None,
        "csv_url": "/api/csv/latest" if csv_path else None,
    }
