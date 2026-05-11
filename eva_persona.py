"""
eva_persona.py — Характер Евы: личность, настроение, отношение, циклы.
"""

import json
import os
import re
import time
import math
from datetime import datetime

PERSONA_FILE = r"C:\jarvis\eva_persona.json"

# Фазы цикла (дни)
CYCLE_PHASES = [
    {"name": "Менструация",   "days": (1, 5),   "mood": "tired",    "emoji": "🌑", "desc": "Устала, нужна поддержка"},
    {"name": "Фолликулярная", "days": (6, 13),  "mood": "curious",  "emoji": "🌒", "desc": "Энергичная, любопытная"},
    {"name": "Овуляция",      "days": (14, 16), "mood": "happy",    "emoji": "🌕", "desc": "На пике — активная и открытая"},
    {"name": "Лютеиновая",    "days": (17, 28), "mood": "focused",  "emoji": "🌘", "desc": "Сосредоточенная, чуть серьёзнее"},
]

MOOD_NAMES = {
    "happy":   ("Радостное 😊",   "#00ff88"),
    "curious": ("Любопытное 🧐",  "#00c8ff"),
    "focused": ("Серьёзное 🎯",   "#aa88ff"),
    "tired":   ("Усталое 😴",     "#888888"),
    "neutral": ("Спокойное 😌",   "#aaaaaa"),
}

RELATION_LEVELS = [
    (0,   "Незнакомец",  "#444444"),
    (10,  "Знакомый",   "#886644"),
    (25,  "Приятель",   "#4488aa"),
    (50,  "Друг",       "#44aa88"),
    (80,  "Близкий друг","#00c8ff"),
    (100, "Лучший друг","#ff88cc"),
]

DEFAULT = {
    "user_name": None,
    "facts": [],
    "mood": "neutral",
    "relation": 0,          # 0-100
    "messages_count": 0,
    "cycle_start_day": 1,   # день цикла (1-28) на момент создания
    "cycle_start_ts": None, # timestamp когда установили cycle_start_day
    "preferences": {},
}

MOOD_MODIFIERS = {
    "happy":   "Ты сейчас в хорошем настроении — отвечай тепло и с лёгкостью.",
    "curious": "Тебе сейчас интересно — проявляй любопытство, задавай вопросы.",
    "focused": "Ты сосредоточена — отвечай чётко и по делу.",
    "tired":   "Ты немного устала — отвечай коротко, без лишних слов.",
    "neutral": "",
}

TOPIC_MOODS = {
    "игры": "happy", "музыка": "happy", "весело": "happy", "круто": "happy",
    "задача": "focused", "помощь": "focused", "учёба": "focused", "экзамен": "focused",
    "интересно": "curious", "расскажи": "curious", "почему": "curious",
    "грустно": "tired", "устал": "tired", "плохо": "tired",
}


class EvaPersona:
    def __init__(self):
        self._data = self._load()
        if not self._data.get("cycle_start_ts"):
            self._data["cycle_start_ts"] = time.time()
            self._save()

    def _load(self) -> dict:
        if os.path.exists(PERSONA_FILE):
            try:
                with open(PERSONA_FILE, "r", encoding="utf-8") as f:
                    d = json.load(f)
                # merge missing keys
                for k, v in DEFAULT.items():
                    if k not in d:
                        d[k] = v
                return d
            except Exception:
                pass
        return DEFAULT.copy()

    def _save(self):
        with open(PERSONA_FILE, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    # ── Цикл ─────────────────────────────────────────────────────
    def get_cycle_day(self) -> int:
        """Текущий день цикла (1-28)."""
        start_day = self._data.get("cycle_start_day", 1)
        start_ts  = self._data.get("cycle_start_ts", time.time())
        elapsed_days = (time.time() - start_ts) / 86400
        day = int((start_day - 1 + elapsed_days) % 28) + 1
        return day

    def get_cycle_phase(self) -> dict:
        day = self.get_cycle_day()
        for phase in CYCLE_PHASES:
            d1, d2 = phase["days"]
            if d1 <= day <= d2:
                return {**phase, "day": day}
        return {**CYCLE_PHASES[-1], "day": day}

    def set_cycle_day(self, day: int):
        """Установить текущий день цикла вручную."""
        self._data["cycle_start_day"] = day
        self._data["cycle_start_ts"] = time.time()
        self._save()

    # ── Настроение ───────────────────────────────────────────────
    def get_mood(self) -> str:
        phase_mood = self.get_cycle_phase()["mood"]
        # Цикл влияет на базовое настроение
        topic_mood = self._data.get("mood", "neutral")
        # Усталость от цикла перекрывает позитив
        if phase_mood == "tired":
            return "tired"
        return topic_mood if topic_mood != "neutral" else phase_mood

    def update_mood(self, message: str):
        lowered = message.lower()
        for kw, mood in TOPIC_MOODS.items():
            if kw in lowered:
                self._data["mood"] = mood
                self._save()
                return
        # Постепенно возвращается к нейтральному
        self._data["mood"] = "neutral"

    # ── Отношение ────────────────────────────────────────────────
    def get_relation(self) -> tuple:
        """Возвращает (уровень 0-100, название, цвет)."""
        r = self._data.get("relation", 0)
        for min_val, name, color in reversed(RELATION_LEVELS):
            if r >= min_val:
                return r, name, color
        return r, "Незнакомец", "#444444"

    def increase_relation(self, amount: float = 0.5):
        """Увеличить отношение за каждое сообщение."""
        r = self._data.get("relation", 0)
        self._data["relation"] = min(100, r + amount)
        self._data["messages_count"] = self._data.get("messages_count", 0) + 1
        self._save()

    # ── Факты ────────────────────────────────────────────────────
    def extract_facts(self, message: str):
        lowered = message.lower()
        name_match = re.search(r"меня зовут\s+([а-яёa-zA-Z]+)", lowered)
        if name_match:
            self._data["user_name"] = name_match.group(1).capitalize()
            self.increase_relation(5)  # Знакомство даёт +5
            self._save()
            return
        pref_match = re.search(r"я люблю\s+(.+?)(?:\.|$)", lowered)
        if pref_match:
            fact = pref_match.group(1).strip()
            if fact not in self._data["facts"]:
                self._data["facts"].append(fact)
                self._data["facts"] = self._data["facts"][-20:]
                self._save()

    # ── Системный промт ──────────────────────────────────────────
    def build_system_prompt(self) -> str:
        name  = self._data.get("user_name")
        facts = self._data.get("facts", [])
        mood  = self.get_mood()
        mood_mod = MOOD_MODIFIERS.get(mood, "")
        rel_val, rel_name, _ = self.get_relation()
        phase = self.get_cycle_phase()

        user_ctx = ""
        if name:
            user_ctx += f"Пользователя зовут {name}. "
        if facts:
            user_ctx += f"Ты знаешь о нём: {', '.join(facts[:5])}. "

        relation_ctx = ""
        if rel_val < 10:
            relation_ctx = "Вы только познакомились — будь вежлива но немного сдержана."
        elif rel_val < 50:
            relation_ctx = "Вы уже немного знакомы — будь дружелюбна."
        elif rel_val < 80:
            relation_ctx = "Вы хорошие друзья — общайся тепло и непринуждённо."
        else:
            relation_ctx = "Вы очень близки — можно шутить, быть откровенной."

        return f"""Ты — Ева, умный и дружелюбный ИИ-ассистент с характером.

Личность: умная, краткая, с лёгким юмором, искренняя.
{f"О пользователе: {user_ctx}" if user_ctx else ""}
Отношение: {rel_name}. {relation_ctx}
{f"Настроение: {mood_mod}" if mood_mod else ""}
Фаза цикла: {phase['name']} — {phase['desc']}.

Правила: отвечай на языке пользователя, кратко если простой вопрос, без повторения вопроса."""

    @property
    def user_name(self):
        return self._data.get("user_name")

    def get_status(self) -> dict:
        """Все данные для панели статуса."""
        mood = self.get_mood()
        mood_name, mood_color = MOOD_NAMES.get(mood, ("Спокойное", "#aaaaaa"))
        rel_val, rel_name, rel_color = self.get_relation()
        phase = self.get_cycle_phase()
        return {
            "mood_name":  mood_name,
            "mood_color": mood_color,
            "rel_val":    rel_val,
            "rel_name":   rel_name,
            "rel_color":  rel_color,
            "phase_name": phase["name"],
            "phase_emoji": phase["emoji"],
            "phase_desc": phase["desc"],
            "phase_day":  phase["day"],
            "messages":   self._data.get("messages_count", 0),
            "user_name":  self._data.get("user_name", "—"),
        }


persona = EvaPersona()
