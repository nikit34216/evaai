"""
eva_diary.py — Дневник Евы.
Автоматически записывает события дня, можно спросить что было.
"""

import json
import os
from datetime import datetime, date

DIARY_FILE = r"C:\jarvis\eva_diary.json"


class EvaDiary:
    def __init__(self):
        self._data = self._load()

    def _load(self) -> dict:
        if os.path.exists(DIARY_FILE):
            try:
                with open(DIARY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _save(self):
        with open(DIARY_FILE, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def _today(self) -> str:
        return date.today().isoformat()

    def add_event(self, event: str):
        """Записать событие в дневник сегодняшнего дня."""
        today = self._today()
        if today not in self._data:
            self._data[today] = []
        time_str = datetime.now().strftime("%H:%M")
        self._data[today].append(f"[{time_str}] {event}")
        # Оставляем только последние 30 дней
        if len(self._data) > 30:
            oldest = sorted(self._data.keys())[0]
            del self._data[oldest]
        self._save()

    def get_today(self) -> str:
        today = self._today()
        entries = self._data.get(today, [])
        if not entries:
            return "Сегодня ещё ничего не записано."
        return "📔 Дневник на сегодня:\n" + "\n".join(entries)

    def get_date(self, date_str: str) -> str:
        entries = self._data.get(date_str, [])
        if not entries:
            return f"На {date_str} ничего не записано."
        return f"📔 Дневник {date_str}:\n" + "\n".join(entries)

    def get_week(self) -> str:
        from datetime import timedelta
        lines = []
        for i in range(6, -1, -1):
            d = (date.today() - timedelta(days=i)).isoformat()
            entries = self._data.get(d, [])
            if entries:
                lines.append(f"\n📅 {d}:")
                lines.extend(entries[:5])
        return "\n".join(lines) if lines else "За последнюю неделю ничего нет."


diary = EvaDiary()
