"""
eva_bridge.py — Controls Eva window from gui.py
"""

import socket
import subprocess
import sys
import os
import time
import threading

SOCKET_PORT = 7843
_process = None


def launch():
    global _process
    if _process and _process.poll() is None:
        return
    script = os.path.join(r"C:\jarvis", "eva_window.py")
    _process = subprocess.Popen(
        [sys.executable, script],
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def kill():
    global _process
    if _process and _process.poll() is None:
        _process.terminate()
        _process = None


def is_running() -> bool:
    return _process is not None and _process.poll() is None


def send(command: str):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.sendto(command.encode(), ("127.0.0.1", SOCKET_PORT))
        sock.close()
    except Exception:
        pass


def set_idle():     send("idle")
def set_thinking(): send("thinking")
def set_speaking(): send("speaking")
def set_model(name): send(f"model:{name}")
