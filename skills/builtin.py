"""
skills/builtin.py — Встроенные скиллы Jarvis.
Поддержка русского и английского языка.
"""

import asyncio
import datetime
import platform
import logging
import re

from skill_manager import BaseSkill

logger = logging.getLogger(__name__)


class TimeSkill(BaseSkill):
    name = "time"
    description = "Говорит текущее время и дату"
    keywords = [
        "сколько время", "который час", "сколько времени", "какое время",
        "какой сейчас час", "текущее время", "какая дата", "какое сегодня",
        "какой сегодня день", "сегодняшняя дата", "какое число",
        "what time", "what's the time", "current time", "what date",
        "today's date", "what day",
    ]

    async def execute(self, user_input: str) -> str:
        now = datetime.datetime.now()
        months = [
            "", "января", "февраля", "марта", "апреля", "мая", "июня",
            "июля", "августа", "сентября", "октября", "ноября", "декабря"
        ]
        days = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
        time_str = now.strftime("%H:%M")
        day_name = days[now.weekday()]
        date_str = f"{now.day} {months[now.month]} {now.year}"
        return f"Сейчас {time_str}. {day_name}, {date_str}."


class TimerSkill(BaseSkill):
    name = "timer"
    description = "Устанавливает таймер"
    keywords = [
        "таймер", "поставь таймер", "установи таймер", "напомни через",
        "timer", "set a timer", "remind me in", "countdown",
    ]

    async def execute(self, user_input: str) -> str:
        seconds = self._parse_duration(user_input)
        if seconds is None:
            return "Не понял продолжительность. Попробуй: 'поставь таймер на 5 минут'."
        asyncio.create_task(self._run_timer(seconds))
        hours, remainder = divmod(seconds, 3600)
        minutes, secs = divmod(remainder, 60)
        parts = []
        if hours: parts.append(f"{hours} ч")
        if minutes: parts.append(f"{minutes} мин")
        if secs: parts.append(f"{secs} сек")
        return f"Таймер установлен на {' '.join(parts)}. ⏱"

    async def _run_timer(self, seconds: int) -> None:
        await asyncio.sleep(seconds)
        print("\n⏰ JARVIS: Время вышло!\n")

    def _parse_duration(self, text: str) -> int | None:
        text = text.lower()
        total = 0
        patterns = [
            (r"(\d+)\s*(?:час|hour|ч(?:\s|$))", 3600),
            (r"(\d+)\s*(?:минут|мин|minute|min)", 60),
            (r"(\d+)\s*(?:секунд|сек|second|sec)", 1),
        ]
        found = False
        for pattern, multiplier in patterns:
            match = re.search(pattern, text)
            if match:
                total += int(match.group(1)) * multiplier
                found = True
        return total if found else None


class ClearMemorySkill(BaseSkill):
    name = "clear_memory"
    description = "Очищает историю разговора"
    keywords = [
        "очисти память", "забудь всё", "сбрось разговор", "начни заново",
        "очисти историю", "новый разговор",
        "clear memory", "forget everything", "reset conversation", "start over",
    ]

    def __init__(self, memory) -> None:
        self._memory = memory

    async def execute(self, user_input: str) -> str:
        self._memory.clear()
        return "Память очищена. Начинаем с чистого листа."


class SystemInfoSkill(BaseSkill):
    name = "system_info"
    description = "Показывает загрузку CPU и ОЗУ"
    keywords = [
        "системная информация", "загрузка процессора", "использование памяти",
        "сколько памяти", "оперативная память", "состояние системы", "нагрузка",
        "system info", "cpu usage", "ram usage", "memory usage", "system status",
    ]

    async def execute(self, user_input: str) -> str:
        try:
            import psutil
            cpu = psutil.cpu_percent(interval=0.5)
            ram = psutil.virtual_memory()
            ram_used = ram.used // (1024 ** 2)
            ram_total = ram.total // (1024 ** 2)
            return (
                f"CPU: {cpu}%  |  "
                f"ОЗУ: {ram_used} МБ / {ram_total} МБ ({ram.percent}%)"
            )
        except ImportError:
            return f"Установи psutil: pip install psutil\nОС: {platform.system()} {platform.release()}"


class WeatherSkill(BaseSkill):
    name = "weather"
    description = "Погода в Ростове-на-Дону"
    keywords = [
        "погода", "какая погода", "температура на улице", "прогноз погоды",
        "будет дождь", "холодно ли", "тепло ли",
        "weather", "temperature", "forecast",
    ]

    async def execute(self, user_input: str) -> str:
        try:
            import urllib.request, json
            url = "https://wttr.in/Rostov-on-Don?format=j1"
            with urllib.request.urlopen(url, timeout=5) as resp:
                data = json.loads(resp.read())
            cur = data["current_condition"][0]
            temp = cur["temp_C"]
            feels = cur["FeelsLikeC"]
            desc = cur["weatherDesc"][0]["value"]
            humidity = cur["humidity"]
            wind = cur["windspeedKmph"]
            translations = {
                "Clear": "Ясно", "Sunny": "Солнечно", "Partly cloudy": "Переменная облачность",
                "Cloudy": "Облачно", "Overcast": "Пасмурно", "Light rain": "Лёгкий дождь",
                "Moderate rain": "Умеренный дождь", "Heavy rain": "Сильный дождь",
                "Light snow": "Лёгкий снег", "Fog": "Туман", "Thunder": "Гроза",
            }
            desc_ru = translations.get(desc, desc)
            return (
                f"Ростов-на-Дону: {desc_ru}\n"
                f"Температура: {temp}°C (ощущается как {feels}°C)\n"
                f"Влажность: {humidity}%  |  Ветер: {wind} км/ч"
            )
        except Exception as e:
            return f"Не удалось получить погоду: {e}"


class ListSkillsSkill(BaseSkill):
    name = "list_skills"
    description = "Список всех команд"
    keywords = [
        "что ты умеешь", "список команд", "помощь", "помоги",
        "что можешь", "доступные команды", "команды", "возможности",
        "list skills", "what can you do", "help", "capabilities",
    ]

    def __init__(self, skill_manager) -> None:
        self._manager = skill_manager

    async def execute(self, user_input: str) -> str:
        return (
            "Вот что я умею:\n\n"
            "⏰  который час / сколько время\n"
            "⏱  таймер на 5 минут\n"
            "🌤  погода\n"
            "💻  состояние системы\n"
            "🗑  очисти память\n"
            "❓  что ты умеешь\n\n"
            "Для всего остального — просто напиши, отвечу через ИИ."
        )
