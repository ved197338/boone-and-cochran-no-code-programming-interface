#!/usr/bin/env python3
"""
Boone and Cochran No-Code Programming Interface — Cross-Platform Desktop Launcher
Starts the local FastAPI backend and opens a native GTK3/WebKit2 window on Linux
or a standalone App window / browser view on Windows and macOS.
"""

import atexit
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
__version__ = "2.2.0"
ICON_PATH = PROJECT_DIR / "frontend" / "assets" / "icon.png"
APP_PORT = int(os.environ.get("BOONE_PORT", "8889"))
APP_URL = f"http://127.0.0.1:{APP_PORT}"

# Detect virtualenv python if available, else current interpreter
_VENV_WIN = PROJECT_DIR / ".venv" / "Scripts" / "python.exe"
_VENV_NIX = PROJECT_DIR / ".venv" / "bin" / "python"
_ENV_PY = os.environ.get("BOONE_PYTHON")
if _ENV_PY and os.path.exists(_ENV_PY):
    BACKEND_PYTHON = _ENV_PY
elif _VENV_WIN.exists():
    BACKEND_PYTHON = str(_VENV_WIN)
elif _VENV_NIX.exists():
    BACKEND_PYTHON = str(_VENV_NIX)
else:
    BACKEND_PYTHON = sys.executable

# Try native GTK3 + WebKit2 on Linux
HAS_GTK = False
if sys.platform.startswith("linux"):
    try:
        import gi
        gi.require_version("Gtk", "3.0")
        gi.require_version("WebKit2", "4.1")
        from gi.repository import Gtk, WebKit2, Gdk, GdkPixbuf, GLib
        HAS_GTK = True
    except Exception:
        if sys.executable != "/usr/bin/python3" and os.path.exists("/usr/bin/python3"):
            try:
                chk = subprocess.run(
                    ["/usr/bin/python3", "-c", "import gi; gi.require_version('WebKit2','4.1')"],
                    capture_output=True,
                )
                if chk.returncode == 0:
                    os.execv("/usr/bin/python3", ["/usr/bin/python3"] + sys.argv)
            except Exception:
                pass

backend_proc = None


def stop_backend():
    global backend_proc
    if backend_proc is not None:
        try:
            backend_proc.terminate()
            backend_proc.wait(timeout=1.5)
        except Exception:
            try:
                backend_proc.kill()
            except Exception:
                pass
        backend_proc = None

    try:
        req = urllib.request.Request(
            f"{APP_URL}/api/shutdown",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=0.5):
            pass
    except Exception:
        pass


atexit.register(stop_backend)


def start_backend():
    global backend_proc
    try:
        with urllib.request.urlopen(f"{APP_URL}/api/status", timeout=0.5) as resp:
            if resp.status == 200:
                return
    except Exception:
        pass

    env = os.environ.copy()
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{PROJECT_DIR}{os.pathsep}{existing_pp}" if existing_pp else str(PROJECT_DIR)
    log_file = open(PROJECT_DIR / "server.log", "w", encoding="utf-8")
    popen_kwargs = {
        "cwd": str(PROJECT_DIR),
        "env": env,
        "stdout": log_file,
        "stderr": log_file,
    }
    if sys.platform.startswith("win") and hasattr(subprocess, "CREATE_NO_WINDOW"):
        popen_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

    backend_proc = subprocess.Popen(
        [
            BACKEND_PYTHON,
            "-m",
            "uvicorn",
            "backend.server:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(APP_PORT),
            "--log-level",
            "warning",
        ],
        **popen_kwargs,
    )

    for _ in range(50):
        try:
            with urllib.request.urlopen(f"{APP_URL}/api/status", timeout=0.3) as resp:
                if resp.status == 200:
                    break
        except Exception:
            time.sleep(0.15)


if HAS_GTK:
    class BooneCochranWindow(Gtk.Window):
        def __init__(self):
            super().__init__(title="Boone and Cochran No-Code Programming Interface")
            GLib.set_prgname("boone-cochran-nocode")
            GLib.set_application_name("Boone and Cochran No-Code Programming Interface")

            self.set_default_size(1260, 840)
            self.set_position(Gtk.WindowPosition.CENTER)
            self.is_fullscreen = False

            if ICON_PATH.exists():
                try:
                    pixbuf = GdkPixbuf.Pixbuf.new_from_file(str(ICON_PATH))
                    self.set_icon(pixbuf)
                    Gtk.Window.set_default_icon(pixbuf)
                except Exception:
                    pass

            web_context = WebKit2.WebContext.get_default()
            web_context.set_cache_model(WebKit2.CacheModel.DOCUMENT_VIEWER)
            web_context.clear_cache()

            web_settings = WebKit2.Settings()
            web_settings.set_enable_developer_extras(True)
            web_settings.set_enable_smooth_scrolling(True)
            web_settings.set_hardware_acceleration_policy(WebKit2.HardwareAccelerationPolicy.ALWAYS)

            self.webview = WebKit2.WebView()
            self.webview.set_settings(web_settings)
            self.add(self.webview)

            self.connect("destroy", self.on_destroy)
            self.connect("delete-event", self.on_delete_event)
            self.connect("key-press-event", self.on_key_press)
            self.webview.load_uri(APP_URL)

        def on_key_press(self, widget, event):
            if event.keyval == Gdk.KEY_F11:
                self.unfullscreen() if self.is_fullscreen else self.fullscreen()
                self.is_fullscreen = not self.is_fullscreen
                return True
            if event.keyval == Gdk.KEY_Escape and self.is_fullscreen:
                self.unfullscreen()
                self.is_fullscreen = False
                return True
            return False

        def on_delete_event(self, widget, event):
            stop_backend()
            return False

        def on_destroy(self, widget):
            stop_backend()
            Gtk.main_quit()
            os._exit(0)


def _open_app_window_fallback():
    """Opens Chrome/Edge in standalone --app mode on Windows/macOS, or default browser."""
    local_app = os.environ.get("LOCALAPPDATA", "")
    prog_files = os.environ.get("ProgramFiles", r"C:\Program Files")
    prog_x86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    candidates = [
        shutil.which("msedge"),
        shutil.which("chrome"),
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        os.path.join(prog_x86, "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(prog_files, "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(prog_files, "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(local_app, "Google", "Chrome", "Application", "chrome.exe") if local_app else None,
    ]
    for exe in candidates:
        if exe and os.path.exists(exe):
            proc = subprocess.Popen([exe, f"--app={APP_URL}", "--window-size=1260,840"])
            proc.wait()
            return
    webbrowser.open(APP_URL)
    print(f"Boone and Cochran running at {APP_URL} (Press Ctrl+C to quit)")
    if backend_proc is not None:
        backend_proc.wait()


def main():
    start_backend()

    def sig_handler(sig, frame):
        stop_backend()
        if HAS_GTK:
            Gtk.main_quit()
        os._exit(0)

    signal.signal(signal.SIGINT, sig_handler)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, sig_handler)

    if HAS_GTK:
        win = BooneCochranWindow()
        win.show_all()
        Gtk.main()
    else:
        _open_app_window_fallback()

    stop_backend()
    os._exit(0)


if __name__ == "__main__":
    main()
