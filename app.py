#!/usr/bin/env python3
"""
Boone and Cochran No-Code Programming Interface — Pure Native Desktop Application
Starts the local backend server as an attached child subprocess.
Opens the native GTK3 + WebKit2 window.
When the window is closed, immediately terminates the child backend subprocess
and exits completely. No background servers linger.
"""

import sys
import os
import signal
import time
import subprocess
import atexit
import urllib.request
import urllib.error
from pathlib import Path

# If not running under system Python with GTK3/WebKit2, re-exec with /usr/bin/python3
if sys.executable != "/usr/bin/python3":
    os.execv("/usr/bin/python3", ["/usr/bin/python3"] + sys.argv)

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('WebKit2', '4.1')
from gi.repository import Gtk, WebKit2, Gdk, GdkPixbuf, GLib

PROJECT_DIR = Path(__file__).resolve().parent
__version__ = "2.2.0"
ICON_PATH = PROJECT_DIR / "frontend" / "assets" / "icon.png"
VENV_PYTHON = "python"
APP_PORT = int(os.environ.get("BOONE_PORT", "8889"))
APP_URL = f"http://127.0.0.1:{APP_PORT}"

backend_proc = None

def stop_backend():
    global backend_proc
    if backend_proc is not None:
        try:
            backend_proc.terminate()
            backend_proc.wait(timeout=1.0)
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
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=0.5):
            pass
    except Exception:
        pass

atexit.register(stop_backend)

def start_backend():
    global backend_proc
    # Check if backend is already responding
    try:
        with urllib.request.urlopen(f"{APP_URL}/api/status", timeout=0.5) as resp:
            if resp.status == 200:
                return
    except Exception:
        pass

    env = os.environ.copy()
    env["PYTHONPATH"] = str(PROJECT_DIR) + ":" + env.get("PYTHONPATH", "")
    backend_proc = subprocess.Popen(
        [
            VENV_PYTHON,
            "-m",
            "uvicorn",
            "backend.server:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(APP_PORT),
            "--log-level",
            "warning"
        ],
        cwd=str(PROJECT_DIR),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    # Wait for backend readiness
    for _ in range(40):
        try:
            with urllib.request.urlopen(f"{APP_URL}/api/status", timeout=0.3) as resp:
                if resp.status == 200:
                    break
        except Exception:
            time.sleep(0.15)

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

        # Disable WebKit disk caching so updates always appear immediately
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
            if self.is_fullscreen:
                self.unfullscreen()
                self.is_fullscreen = False
            else:
                self.fullscreen()
                self.is_fullscreen = True
            return True
        elif event.keyval == Gdk.KEY_Escape and self.is_fullscreen:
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

def main():
    start_backend()

    def sig_handler(sig, frame):
        stop_backend()
        Gtk.main_quit()
        os._exit(0)

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    win = BooneCochranWindow()
    win.show_all()
    Gtk.main()
    stop_backend()
    os._exit(0)

if __name__ == "__main__":
    main()
