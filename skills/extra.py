"""
skills/extra.py — Блок 2: интернет данные + продуктивность
Курсы валют, крипта, новости, заметки, напоминания, калькулятор
"""

import asyncio
import json
import logging
import math
import os
import re
import sqlite3
import time
import urllib.request
from datetime import datetime, timedelta

from skill_manager import BaseSkill

logger = logging.getLogger(__name__)

NOTES_FILE = r"C:\jarvis\notes.json"


# ══════════════════════════════════════════════════════════════════
# КУРСЫ ВАЛЮТ
# ══════════════════════════════════════════════════════════════════
class CurrencySkill(BaseSkill):
    name = "currency"
    description = "Курс валют (ЦБ РФ)"
    keywords = [
        "курс", "доллар", "евро", "рубль", "валюта",
        "сколько стоит доллар", "сколько стоит евро",
        "dollar", "euro", "usd", "eur",
    ]

    async def execute(self, user_input: str) -> str:
        try:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, self._fetch)
        except Exception as e:
            return f"Не удалось получить курс: {e}"

    def _fetch(self) -> str:
        url = "https://www.cbr-xml-daily.ru/daily_json.js"
        with urllib.request.urlopen(url, timeout=5) as r:
            data = json.loads(r.read())
        v = data["Valute"]
        usd = v["USD"]["Value"]
        eur = v["EUR"]["Value"]
        cny = v["CNY"]["Value"]
        date = data["Date"][:10]
        return (
            f"Курсы ЦБ РФ на {date}:\n"
            f"💵 USD: {usd:.2f} ₽\n"
            f"💶 EUR: {eur:.2f} ₽\n"
            f"🇨🇳 CNY: {cny:.2f} ₽"
        )


# ══════════════════════════════════════════════════════════════════
# КРИПТА
# ══════════════════════════════════════════════════════════════════
class CryptoSkill(BaseSkill):
    name = "crypto"
    description = "Курс криптовалют"
    keywords = [
        "биткоин", "bitcoin", "btc", "эфир", "ethereum", "eth",
        "крипта", "crypto", "криптовалюта",
        "курс биткоина", "курс btc", "курс eth", "курс ethereum",
        "сколько стоит биткоин", "сколько стоит эфир",
        "dogecoin", "doge", "солана", "solana", "sol",
    ]

    COINS = {
        "btc": "bitcoin", "биткоин": "bitcoin", "bitcoin": "bitcoin",
        "eth": "ethereum", "эфир": "ethereum", "ethereum": "ethereum",
        "sol": "solana", "солана": "solana", "solana": "solana",
        "doge": "dogecoin", "dogecoin": "dogecoin", "доге": "dogecoin",
    }

    async def execute(self, user_input: str) -> str:
        lowered = user_input.lower()
        ids = set()
        for kw, coin_id in self.COINS.items():
            if kw in lowered:
                ids.add(coin_id)
        if not ids:
            ids = {"bitcoin", "ethereum", "solana"}

        try:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, self._fetch, list(ids))
        except Exception as e:
            return f"Не удалось получить курс крипты: {e}"

    def _fetch(self, ids: list) -> str:
        coins_str = ",".join(ids)
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={coins_str}&vs_currencies=usd,rub"
        with urllib.request.urlopen(url, timeout=6) as r:
            data = json.loads(r.read())
        lines = []
        icons = {"bitcoin": "₿", "ethereum": "Ξ", "solana": "◎", "dogecoin": "Ð"}
        for coin_id, prices in data.items():
            icon = icons.get(coin_id, "•")
            usd = prices.get("usd", "?")
            rub = prices.get("rub", "?")
            lines.append(f"{icon} {coin_id.capitalize()}: ${usd:,.0f} / {rub:,.0f} ₽")
        return "\n".join(lines) if lines else "Данные не получены."


# ══════════════════════════════════════════════════════════════════
# НОВОСТИ
# ══════════════════════════════════════════════════════════════════
class NewsSkill(BaseSkill):
    name = "news"
    description = "Последние новости (RSS)"
    keywords = [
        "новости", "что случилось", "последние новости",
        "что нового", "новостей", "news", "headlines",
    ]

    FEEDS = [
        "https://lenta.ru/rss/news",
        "https://www.rbc.ru/rss/news",
    ]

    async def execute(self, user_input: str) -> str:
        try:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, self._fetch)
        except Exception as e:
            return f"Не удалось получить новости: {e}"

    def _fetch(self) -> str:
        import xml.etree.ElementTree as ET
        for feed_url in self.FEEDS:
            try:
                req = urllib.request.Request(
                    feed_url,
                    headers={"User-Agent": "Mozilla/5.0"}
                )
                with urllib.request.urlopen(req, timeout=5) as r:
                    xml_data = r.read()
                root = ET.fromstring(xml_data)
                items = root.findall(".//item")[:5]
                lines = ["📰 Последние новости:\n"]
                for i, item in enumerate(items, 1):
                    title = item.findtext("title", "").strip()
                    if title:
                        lines.append(f"{i}. {title}")
                if len(lines) > 1:
                    return "\n".join(lines)
            except Exception:
                continue
        return "Не удалось загрузить новости."


# ══════════════════════════════════════════════════════════════════
# ЗАМЕТКИ
# ══════════════════════════════════════════════════════════════════
class NotesSkill(BaseSkill):
    name = "notes"
    description = "Сохранение и просмотр заметок"
    keywords = [
        "запомни", "запиши", "заметка", "сохрани",
        "что я запомнил", "мои заметки", "покажи заметки",
        "удали заметку", "очисти заметки",
        "remember", "note", "my notes",
    ]

    def _load(self) -> list:
        if os.path.exists(NOTES_FILE):
            with open(NOTES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        return []

    def _save(self, notes: list):
        with open(NOTES_FILE, "w", encoding="utf-8") as f:
            json.dump(notes, f, ensure_ascii=False, indent=2)

    async def execute(self, user_input: str) -> str:
        lowered = user_input.lower()

        # Показать заметки
        if any(w in lowered for w in ["что я запомнил", "мои заметки", "покажи", "my notes"]):
            notes = self._load()
            if not notes:
                return "Заметок пока нет."
            lines = ["📝 Твои заметки:\n"]
            for i, n in enumerate(notes, 1):
                lines.append(f"{i}. [{n['date']}] {n['text']}")
            return "\n".join(lines)

        # Очистить все
        if any(w in lowered for w in ["очисти заметки", "удали все заметки"]):
            self._save([])
            return "Все заметки удалены."

        # Удалить конкретную
        del_match = re.search(r"удали заметку\s*(\d+)", lowered)
        if del_match:
            idx = int(del_match.group(1)) - 1
            notes = self._load()
            if 0 <= idx < len(notes):
                removed = notes.pop(idx)
                self._save(notes)
                return f"Удалена заметка: {removed['text']}"
            return "Заметка с таким номером не найдена."

        # Добавить заметку
        text = ""
        for prefix in ["запомни:", "запомни ", "запиши:", "запиши ", "заметка:", "сохрани:"]:
            if prefix in lowered:
                idx = lowered.index(prefix) + len(prefix)
                text = user_input[idx:].strip()
                break

        if not text:
            # Всё что после ключевого слова
            for kw in ["запомни", "запиши", "заметка", "сохрани"]:
                if kw in lowered:
                    idx = lowered.index(kw) + len(kw)
                    text = user_input[idx:].strip().lstrip(": ")
                    break

        if text:
            notes = self._load()
            notes.append({
                "text": text,
                "date": datetime.now().strftime("%d.%m %H:%M")
            })
            self._save(notes)
            return f"Запомнила: «{text}» 📝"

        return "Что запомнить? Например: 'запомни: позвонить маме'"


# ══════════════════════════════════════════════════════════════════
# НАПОМИНАНИЯ
# ══════════════════════════════════════════════════════════════════
class ReminderSkill(BaseSkill):
    name = "reminder"
    description = "Напоминания по времени"
    keywords = [
        "напомни", "напомни мне", "напоминание",
        "remind", "reminder", "через",
    ]

    async def execute(self, user_input: str) -> str:
        import reminder_service
        lowered = user_input.lower()

        # "напомни в 18:00 текст"
        time_match = re.search(r"в\s+(\d{1,2})[:\.](\d{2})", lowered)
        if time_match:
            h, m = int(time_match.group(1)), int(time_match.group(2))
            now = datetime.now()
            target = now.replace(hour=h, minute=m, second=0, microsecond=0)
            if target <= now:
                target += timedelta(days=1)

            text_match = re.search(r"в\s+\d{1,2}[:.]\d{2}\s+(.+)", user_input, re.IGNORECASE)
            reminder_text = text_match.group(1).strip() if text_match else "Напоминание!"

            reminder_service.add_reminder(target.timestamp(), reminder_text)
            return f"⏰ Напомню в {h:02d}:{m:02d}: «{reminder_text}»"

        # "напомни через 30 минут текст"
        dur_match = re.search(r"через\s+(\d+)\s*(минут|час|секунд|мин|ч(?:\s|$))", lowered)
        if dur_match:
            val = int(dur_match.group(1))
            unit = dur_match.group(2)
            if "час" in unit or unit.startswith("ч"):
                delay = val * 3600
                unit_str = f"{val} ч"
            elif "секунд" in unit:
                delay = val
                unit_str = f"{val} сек"
            else:
                delay = val * 60
                unit_str = f"{val} мин"

            parts = re.split(r"через\s+\d+\s*\w+", user_input, flags=re.IGNORECASE)
            reminder_text = parts[-1].strip().lstrip(": ") if len(parts) > 1 else "Напоминание!"
            if not reminder_text:
                reminder_text = "Напоминание!"

            fire_at = time.time() + delay
            reminder_service.add_reminder(fire_at, reminder_text)
            return f"⏰ Напомню через {unit_str}: «{reminder_text}»"

        return "Не понял время. Попробуй: 'напомни в 18:30 позвонить' или 'напомни через 20 минут'"


# ══════════════════════════════════════════════════════════════════
# КАЛЬКУЛЯТОР
# ══════════════════════════════════════════════════════════════════
class CalculatorSkill(BaseSkill):
    name = "calculator"
    description = "Математические вычисления"
    keywords = [
        "сколько будет", "посчитай", "вычисли", "калькулятор",
        "сколько это", "calculate", "compute",
        "процент", "процента", "%",
    ]

    SAFE_NAMES = {
        k: v for k, v in math.__dict__.items()
        if not k.startswith("_")
    }

    async def execute(self, user_input: str) -> str:
        lowered = user_input.lower()

        # Процент: "15% от 3400" или "сколько будет 15% от 3400"
        pct_match = re.search(r"(\d+(?:[.,]\d+)?)\s*%\s*(?:от|of)\s*(\d+(?:[.,]\d+)?)", lowered)
        if pct_match:
            pct = float(pct_match.group(1).replace(",", "."))
            base = float(pct_match.group(2).replace(",", "."))
            result = base * pct / 100
            return f"{pct}% от {base:,.0f} = {result:,.2f}"

        # Выражение: убираем текстовый мусор
        expr = user_input
        for phrase in [
            "сколько будет", "посчитай", "вычисли", "сколько это",
            "calculate", "compute", "калькулятор",
        ]:
            expr = re.sub(phrase, "", expr, flags=re.IGNORECASE)

        expr = expr.strip().rstrip("?").strip()
        expr = expr.replace(",", ".").replace("х", "*").replace("×", "*").replace("÷", "/").replace("^", "**")

        # Безопасное вычисление
        try:
            result = eval(expr, {"__builtins__": {}}, self.SAFE_NAMES)
            # Форматирование
            if isinstance(result, float) and result == int(result):
                result = int(result)
            return f"= {result:,}" if isinstance(result, (int, float)) else f"= {result}"
        except Exception:
            return f"Не могу вычислить: «{expr}». Пример: 'посчитай 2 + 2 * 10'"


# ══════════════════════════════════════════════════════════════════
# ИМЯ ПОЛЬЗОВАТЕЛЯ
# ══════════════════════════════════════════════════════════════════
class NameSkill(BaseSkill):
    name = "user_name"
    description = "Запоминает имя пользователя"
    keywords = [
        "меня зовут", "моё имя", "мое имя",
        "my name is", "call me",
    ]

    async def execute(self, user_input: str) -> str:
        import re
        patterns = [
            r"меня зовут\s+([а-яёa-zА-ЯЁA-Z]+)",
            r"моё имя\s+([а-яёa-zА-ЯЁA-Z]+)",
            r"мое имя\s+([а-яёa-zА-ЯЁA-Z]+)",
            r"my name is\s+([a-zA-Z]+)",
            r"call me\s+([a-zA-Z]+)",
        ]
        name = None
        for pattern in patterns:
            m = re.search(pattern, user_input, re.IGNORECASE)
            if m:
                name = m.group(1).capitalize()
                break

        if name:
            try:
                from eva_persona import persona
                persona._data["user_name"] = name
                persona._save()
            except Exception:
                pass
            return f"Запомнила! Приятно познакомиться, {name} 😊"

        return "Как тебя зовут?"


# ══════════════════════════════════════════════════════════════════
# ДНЕВНИК ЕВЫ
# ══════════════════════════════════════════════════════════════════
class DiarySkill(BaseSkill):
    name = "diary"
    description = "Дневник Евы — события дня"
    keywords = [
        "дневник", "что сегодня было", "что происходило",
        "запиши в дневник", "что было на этой неделе",
        "diary", "what happened today",
    ]

    async def execute(self, user_input: str) -> str:
        try:
            from eva_diary import diary
        except ImportError:
            return "Дневник недоступен."

        lowered = user_input.lower()

        if any(w in lowered for w in ["запиши в дневник", "запиши:", "в дневник"]):
            text = re.sub(
                r"запиши в дневник|запиши|в дневник", "", user_input,
                flags=re.IGNORECASE
            ).strip().lstrip(": ")
            if text:
                diary.add_event(text)
                return f"Записала в дневник: «{text}» 📔"
            return "Что записать?"

        if any(w in lowered for w in ["неделе", "неделю", "week"]):
            return diary.get_week()

        return diary.get_today()


# ══════════════════════════════════════════════════════════════════
# ИГРЫ
# ══════════════════════════════════════════════════════════════════
class GamesSkill(BaseSkill):
    name = "games"
    description = "Запуск игр"
    keywords = [
        "сыграем в дурака", "поиграем в дурака", "дурак",
        "сыграем в карты", "карточная игра",
        "play durak", "card game",
    ]

    async def execute(self, user_input: str) -> str:
        import subprocess, sys
        script = r"C:\jarvis\durak.py"
        subprocess.Popen([sys.executable, script])
        return "Запускаю игру в Дурака! 🃏"
