"""
reminder_service.py — Надёжный планировщик напоминаний.
Работает в отдельном потоке, не зависит от asyncio.
Показывает уведомление через win10toast + выводит в GUI.
"""

import threading
import time
import json
import os
from datetime import datetime

REMINDERS_FILE = r"C:\jarvis\reminders.json"
_callbacks = []   # функции вызываемые при срабатывании
_lock = threading.Lock()
_reminders = []   # [{text, fire_at}, ...]


def add_reminder(fire_at: float, text: str):
    """fire_at — unix timestamp когда сработать."""
    with _lock:
        _reminders.append({"fire_at": fire_at, "text": text})
        _save()


def register_callback(fn):
    """Зарегистрировать функцию fn(text) вызываемую при напоминании."""
    _callbacks.append(fn)


def _save():
    with open(REMINDERS_FILE, "w", encoding="utf-8") as f:
        json.dump(_reminders, f, ensure_ascii=False)


def _load():
    global _reminders
    if os.path.exists(REMINDERS_FILE):
        with open(REMINDERS_FILE, "r", encoding="utf-8") as f:
            _reminders = json.load(f)


def _notify(text: str):
    # Win10 toast notification
    try:
        from win10toast import ToastNotifier
        ToastNotifier().show_toast(
            "⏰ Ева — Напоминание",
            text,
            duration=8,
            threaded=True,
        )
    except Exception:
        pass

    # Callback в GUI
    for fn in _callbacks:
        try:
            fn(text)
        except Exception:
            pass

    print(f"\n⏰ НАПОМИНАНИЕ: {text}\n")


def _worker():
    _load()
    while True:
        now = time.time()
        fired = []
        with _lock:
            for r in _reminders:
                if r["fire_at"] <= now:
                    fired.append(r)
            for r in fired:
                _reminders.remove(r)
            if fired:
                _save()

        for r in fired:
            _notify(r["text"])

        time.sleep(5)  # проверяем каждые 5 секунд


def start():
    """Запустить планировщик в фоновом потоке."""
    t = threading.Thread(target=_worker, daemon=True)
    t.start()
