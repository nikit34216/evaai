"""
eva_window.py — Eva transparent overlay window.
Uses tkinter with transparent background so only the 3D model is visible.
"""

import os
import sys
import threading
import socket
import http.server
import time
import tkinter as tk
import ctypes

JARVIS_DIR  = r"C:\jarvis"
HTTP_PORT   = 7842
SOCKET_PORT = 7843

def make_clickthrough(hwnd):
    GWL_EXSTYLE = -20
    WS_EX_LAYERED = 0x80000
    WS_EX_TRANSPARENT = 0x20
    styles = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    ctypes.windll.user32.SetWindowLongW(
        hwnd,
        GWL_EXSTYLE,
        styles | WS_EX_LAYERED | WS_EX_TRANSPARENT
    )
    
def start_http_server():
    os.chdir(JARVIS_DIR)
    class Silent(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    server = http.server.HTTPServer(("127.0.0.1", HTTP_PORT), Silent)
    threading.Thread(target=server.serve_forever, daemon=True).start()


def start_ipc(window_ref):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", SOCKET_PORT))
    sock.settimeout(1.0)

    def listen():
        while True:
            try:
                data, _ = sock.recvfrom(64)
                cmd = data.decode().strip()
                if hasattr(window_ref, '_webview'):
                    wv = window_ref._webview
                    if cmd == "thinking":
                        wv.evaluate_js("window.setThinking&&window.setThinking()")
                    elif cmd == "speaking":
                        wv.evaluate_js("window.setSpeaking&&window.setSpeaking()")
                    elif cmd == "idle":
                        wv.evaluate_js("window.setIdle&&window.setIdle()")
                    elif cmd.startswith("model:"):
                        m = cmd.split(":",1)[1]
                        wv.evaluate_js(f"window.switchModel&&window.switchModel('{m}')")
            except socket.timeout:
                continue
            except Exception:
                break

    threading.Thread(target=listen, daemon=True).start()


def main():
    import webview

    start_http_server()
    time.sleep(0.3)

    url = f"http://127.0.0.1:{HTTP_PORT}/eva_viewer.html"

    class WinRef:
        _webview = None

    ref = WinRef()

    user32 = ctypes.windll.user32
    screen_w = user32.GetSystemMetrics(0)
    screen_h = user32.GetSystemMetrics(1)

    window_width = 320
    window_height = 600

    x = 0
    y = screen_h - window_height

    window = webview.create_window(
        title="Eva",
        url=url,
        width=320,
        height=600,
        x=x,
        y=y,
        resizable=True,
        frameless=True,          # No title bar
        transparent=True,        # Transparent window background
        on_top=True,
        background_color="#000000",  # Fully transparent
    )
    ref._webview = window

    def enable_clickthrough():
        import time
        time.sleep(3)

        import ctypes
        user32 = ctypes.windll.user32

        # Найти окно по заголовку
        hwnd = user32.FindWindowW(None, "Eva")
        if not hwnd:
            print("Eva window not found")
            return

        GWL_EXSTYLE = -20
        WS_EX_LAYERED = 0x80000
        WS_EX_TRANSPARENT = 0x20

        styles = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, styles | WS_EX_LAYERED | WS_EX_TRANSPARENT)

        # Обновить позицию (без изменения размера)
        HWND_TOPMOST = -1
        SWP_NOMOVE = 0x0002
        SWP_NOSIZE = 0x0001
        user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)

        print("Click-through enabled!")
    import threading
    threading.Thread(target=enable_clickthrough, daemon=True).start()

    def on_loaded():
        time.sleep(0.8)
        window.evaluate_js("document.body.style.background='transparent'")
        window.evaluate_js("document.documentElement.style.background='transparent'")
        start_ipc(ref)

    window.events.loaded += on_loaded

    webview.start(gui="edgechromium", debug=False)


if __name__ == "__main__":
    main()