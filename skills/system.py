"""
skills/system.py — Системные скиллы Jarvis.
"""

import asyncio
import logging
import os
import re
import subprocess

from skill_manager import BaseSkill

logger = logging.getLogger(__name__)


class OpenAppSkill(BaseSkill):
    name = "open_app"
    description = "Открывает программы и сайты"
    keywords = [
        "открой", "запусти", "открыть", "запустить",
        "open", "launch", "start", "run",
    ]

    APPS = {
        "браузер": "start msedge",
        "хром": r'start "" "C:\Program Files\Google\Chrome\Application\chrome.exe"',
        "chrome": r'start "" "C:\Program Files\Google\Chrome\Application\chrome.exe"',
        "firefox": r'start "" "C:\Program Files\Mozilla Firefox\firefox.exe"',
        "фаерфокс": r'start "" "C:\Program Files\Mozilla Firefox\firefox.exe"',
        "edge": "start msedge",
        "калькулятор": "calc",
        "calculator": "calc",
        "блокнот": "notepad",
        "notepad": "notepad",
        "проводник": "explorer",
        "explorer": "explorer",
        "диспетчер задач": "taskmgr",
        "task manager": "taskmgr",
        "настройки": "start ms-settings:",
        "командная строка": "start cmd",
        "cmd": "start cmd",
        "powershell": "start powershell",
        "paint": "mspaint",
        "пейнт": "mspaint",
        "telegram": r'start "" "%APPDATA%\Telegram Desktop\Telegram.exe"',
        "телеграм": r'start "" "%APPDATA%\Telegram Desktop\Telegram.exe"',
        "discord": r'start "" "%LOCALAPPDATA%\Discord\Update.exe" --processStart Discord.exe',
        "дискорд": r'start "" "%LOCALAPPDATA%\Discord\Update.exe" --processStart Discord.exe',
        "spotify": r'start "" "%APPDATA%\Spotify\Spotify.exe"',
        "спотифай": r'start "" "%APPDATA%\Spotify\Spotify.exe"',
        "steam": r'start "" "C:\Program Files (x86)\Steam\steam.exe"',
        "стим": r'start "" "C:\Program Files (x86)\Steam\steam.exe"',
        "vscode": r'start "" "%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"',
        "youtube": "start https://youtube.com",
        "ютуб": "start https://youtube.com",
        "google": "start https://google.com",
        "гугл": "start https://google.com",
        "вконтакте": "start https://vk.com",
        "twitch": "start https://twitch.tv",
        "wikipedia": "start https://wikipedia.org",
        "википедия": "start https://wikipedia.org",
        "github": "start https://github.com",
        "гитхаб": "start https://github.com",
    }

    async def execute(self, user_input: str) -> str:
        lowered = user_input.lower()

        command = None
        matched_name = None

        # Ищем по словарю — целое слово (чтобы "вк" не совпало с "включи")
        for keyword, cmd in self.APPS.items():
            if re.search(r'\b' + re.escape(keyword) + r'\b', lowered):
                command = cmd
                matched_name = keyword
                break

        # Если не нашли — попробуем URL
        if not command:
            url_match = re.search(r'(https?://\S+|www\.\S+)', lowered)
            if url_match:
                command = f"start {url_match.group(1)}"
                matched_name = url_match.group(1)

        if not command:
            return (
                "Не знаю что открыть. Попробуй:\n"
                "'открой браузер', 'открой калькулятор', 'открой youtube'"
            )

        loop = asyncio.get_event_loop()
        success = await loop.run_in_executor(None, self._run, command)

        if success:
            return f"Открываю {matched_name}."
        return f"Не удалось открыть {matched_name}."

    def _run(self, command: str) -> bool:
        try:
            subprocess.Popen(command, shell=True)
            return True
        except Exception as e:
            logger.error("OpenApp error: %s", e)
            return False


class SearchWebSkill(BaseSkill):
    name = "search_web"
    description = "Поиск в Google или YouTube"
    keywords = [
        "найди в гугле", "загугли", "поищи", "найди в интернете",
        "search google", "найди на ютубе", "поищи на ютубе",
        "search youtube",
    ]

    async def execute(self, user_input: str) -> str:
        import urllib.parse
        lowered = user_input.lower()

        if any(w in lowered for w in ["ютуб", "youtube"]):
            query = self._extract_query(user_input, [
                "найди на ютубе", "поищи на ютубе", "search youtube",
            ])
            if query:
                url = f"https://youtube.com/results?search_query={urllib.parse.quote(query)}"
                subprocess.Popen(f"start {url}", shell=True)
                return f"Ищу на YouTube: {query}"

        query = self._extract_query(user_input, [
            "найди в гугле", "загугли", "поищи", "найди в интернете", "search google",
        ])
        if query:
            url = f"https://google.com/search?q={urllib.parse.quote(query)}"
            subprocess.Popen(f"start {url}", shell=True)
            return f"Ищу в Google: {query}"

        return "Что искать? Например: 'загугли погода Ростов'"

    def _extract_query(self, text: str, prefixes: list) -> str:
        lowered = text.lower()
        for prefix in sorted(prefixes, key=len, reverse=True):
            if prefix in lowered:
                idx = lowered.index(prefix) + len(prefix)
                return text[idx:].strip(" :–-")
        return ""


class ScreenshotSkill(BaseSkill):
    name = "screenshot"
    description = "Делает скриншот экрана"
    keywords = [
        "скриншот", "сделай скриншот", "снимок экрана",
        "screenshot", "take screenshot",
    ]

    async def execute(self, user_input: str) -> str:
        try:
            import pyautogui
            from datetime import datetime

            folder = os.path.join(os.path.expanduser("~"), "Pictures", "Jarvis")
            os.makedirs(folder, exist_ok=True)
            filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            filepath = os.path.join(folder, filename)

            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, lambda: pyautogui.screenshot().save(filepath))

            return f"Скриншот сохранён:\n{filepath}"
        except Exception as e:
            return f"Ошибка: {e}"


class VolumeSkill(BaseSkill):
    name = "volume"
    description = "Управляет громкостью системы"
    keywords = [
        "громкость", "сделай громче", "сделай тише", "убавь звук",
        "прибавь звук", "выключи звук", "включи звук", "без звука",
        "volume", "louder", "quieter", "mute", "unmute",
        "громче", "тише",
    ]

    NIRCMD = r"C:\jarvis\nircmd.exe"

    def _nircmd(self, *args) -> None:
        subprocess.Popen([self.NIRCMD] + list(args))

    async def execute(self, user_input: str) -> str:
        lowered = user_input.lower()

        if any(w in lowered for w in ["выключи звук", "без звука", "mute"]):
            self._nircmd("mutesysvolume", "1")
            return "Звук выключен. 🔇"

        if any(w in lowered for w in ["включи звук", "unmute"]):
            self._nircmd("mutesysvolume", "0")
            return "Звук включён. 🔊"

        num_match = re.search(r'(\d+)', user_input)
        if num_match:
            level = max(0, min(100, int(num_match.group(1))))
            vol = int(level * 655.35)
            self._nircmd("setsysvolume", str(vol))
            return f"Громкость: {level}%. 🔊"

        if any(w in lowered for w in ["громче", "louder", "прибавь"]):
            self._nircmd("changesysvolume", "6553")
            return "Громче. 🔊"

        if any(w in lowered for w in ["тише", "quieter", "убавь"]):
            self._nircmd("changesysvolume", "-6553")
            return "Тише. 🔉"

        return "Попробуй: 'громче', 'тише', 'выключи звук', 'громкость 50'"


class ClipboardSkill(BaseSkill):
    name = "clipboard"
    description = "Читает буфер обмена"
    keywords = [
        "что в буфере", "буфер обмена", "clipboard", "что скопировано",
    ]

    async def execute(self, user_input: str) -> str:
        try:
            import tkinter as tk
            root = tk.Tk()
            root.withdraw()
            content = root.clipboard_get()
            root.destroy()
            if content:
                preview = content[:300] + ("..." if len(content) > 300 else "")
                return f"В буфере обмена:\n{preview}"
            return "Буфер обмена пуст."
        except Exception:
            return "Буфер обмена пуст или недоступен."
