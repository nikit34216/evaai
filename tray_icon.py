"""
tray_icon.py — System tray icon for Jarvis.
Requires: pip install pystray pillow
"""

import threading
import sys
from PIL import Image, ImageDraw


def create_icon_image():
    """Generate a simple cyan diamond icon."""
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Diamond shape
    cx, cy = size // 2, size // 2
    pts = [(cx, 4), (cx+22, cy), (cx, size-4), (cx-22, cy)]
    draw.polygon(pts, fill=(0, 200, 255, 220))

    # Inner diamond
    pts2 = [(cx, 14), (cx+13, cy), (cx, size-14), (cx-13, cy)]
    draw.polygon(pts2, fill=(0, 100, 180, 180))

    # Center dot
    draw.ellipse([cx-4, cy-4, cx+4, cy+4], fill=(255, 255, 255, 255))

    return img


def setup_tray(on_show, on_quit):
    """
    Setup system tray icon.
    on_show: callback to show/restore main window
    on_quit: callback to quit everything
    """
    try:
        import pystray
    except ImportError:
        print("pystray not installed: py -3.12 -m pip install pystray")
        return None

    icon_image = create_icon_image()

    menu = pystray.Menu(
        pystray.MenuItem("Открыть Jarvis", on_show, default=True),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Выход", on_quit),
    )

    icon = pystray.Icon(
        name="jarvis",
        icon=icon_image,
        title="Jarvis — AI Assistant",
        menu=menu,
    )

    thread = threading.Thread(target=icon.run, daemon=True)
    thread.start()
    return icon
