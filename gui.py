"""
gui.py — Jarvis Desktop Interface
Dark sci-fi terminal aesthetic with chat bubbles and animated thinking indicator.
Run: py -3.12 gui.py
"""

import asyncio
import threading
import tkinter as tk
from tkinter import scrolledtext, font
import sys
import os

# ─── Add jarvis folder to path ────────────────────────────────────
sys.path.insert(0, r"C:\jarvis")

from config import settings
from memory import Memory
from llm import LLMClient
from skill_manager import SkillManager
import eva_bridge
import tray_icon
import reminder_service
from skills.builtin import TimeSkill, TimerSkill, ClearMemorySkill, SystemInfoSkill, ListSkillsSkill, WeatherSkill
from skills.system import OpenAppSkill, SearchWebSkill, ScreenshotSkill, VolumeSkill, ClipboardSkill
from skills.extra import CurrencySkill, CryptoSkill, NewsSkill, NotesSkill, ReminderSkill, CalculatorSkill, NameSkill, DiarySkill, GamesSkill


# ─── Colors & Fonts ───────────────────────────────────────────────
BG          = "#080c10"
BG_PANEL    = "#0d1117"
BG_INPUT    = "#0d1520"
ACCENT      = "#00c8ff"
ACCENT_DIM  = "#004d66"
USER_COLOR  = "#e8f4f8"
BOT_COLOR   = "#00c8ff"
MUTED       = "#3a5060"
TEXT_MAIN   = "#c9d8e0"
TEXT_DIM    = "#3d5a6a"
BORDER      = "#0f2535"
GREEN       = "#00ff88"
RED         = "#ff4444"

FONT_MONO   = ("Consolas", 11)
FONT_MSG    = ("Consolas", 12)
FONT_TITLE  = ("Consolas", 14, "bold")
FONT_SMALL  = ("Consolas", 9)
FONT_INPUT  = ("Consolas", 13)


class JarvisGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("JARVIS")
        self.root.configure(bg=BG)
        self.root.geometry("900x680")
        self.root.minsize(700, 500)

        # Backend
        self.memory = Memory()
        # Eva launched after window ready (see main())
        self.llm = LLMClient(self.memory)
        self.skills = self._build_skills()
        self.thinking = False
        self._dot_count = 0
        self._dot_job = None

        self._build_ui()
        self._greet()

    # ─── UI Construction ──────────────────────────────────────────

    def _build_ui(self):
        # Top bar
        topbar = tk.Frame(self.root, bg=BG_PANEL, height=52)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)

        tk.Label(
            topbar, text="◈  JARVIS", font=FONT_TITLE,
            fg=ACCENT, bg=BG_PANEL, pady=14, padx=24
        ).pack(side="left")

        self.status_dot = tk.Label(topbar, text="●", font=("Consolas", 10), fg=GREEN, bg=BG_PANEL)
        self.status_dot.pack(side="right", padx=6)
        self.status_label = tk.Label(
            topbar, text="ONLINE", font=FONT_SMALL,
            fg=TEXT_DIM, bg=BG_PANEL, padx=4
        )
        self.status_label.pack(side="right")

        # Settings button in topbar
        self._settings_open = False
        settings_btn = tk.Button(
            topbar, text="⚙", font=("Consolas", 13),
            fg=TEXT_DIM, bg=BG_PANEL,
            activeforeground=ACCENT, activebackground=BG_PANEL,
            bd=0, cursor="hand2", padx=12,
            command=self._toggle_settings,
        )
        settings_btn.pack(side="right", padx=4)

        # Separator
        tk.Frame(self.root, bg=BORDER, height=1).pack(fill="x")

        # Settings panel (hidden by default)
        self._settings_frame = tk.Frame(self.root, bg=BG_PANEL, pady=12, padx=20)
        self._build_settings_panel()

        # Bottom bar — pack BEFORE chat so it's always visible
        tk.Frame(self.root, bg=BORDER, height=1).pack(side="bottom", fill="x")

        bottom = tk.Frame(self.root, bg=BG_INPUT, pady=14, padx=20)
        bottom.pack(side="bottom", fill="x")

        # Chat area — full width (Eva is separate window)
        chat_frame = tk.Frame(self.root, bg=BG)
        chat_frame.pack(fill="both", expand=True, padx=0, pady=0)
        self._chat_frame_ref = chat_frame

        self.chat = scrolledtext.ScrolledText(
            chat_frame,
            bg=BG,
            fg=TEXT_MAIN,
            font=FONT_MSG,
            wrap=tk.WORD,
            bd=0,
            highlightthickness=0,
            padx=28,
            pady=20,
            spacing1=4,
            spacing3=4,
            cursor="arrow",
            state="disabled",
            selectbackground=ACCENT_DIM,
        )
        self.chat.pack(fill="both", expand=True)

        # Style tags
        self.chat.tag_config("user_label", foreground=TEXT_DIM, font=FONT_SMALL)
        self.chat.tag_config("user_msg",   foreground=USER_COLOR, font=FONT_MSG, lmargin1=16, lmargin2=16)
        self.chat.tag_config("bot_label",  foreground=ACCENT, font=FONT_SMALL)
        self.chat.tag_config("bot_msg",    foreground=TEXT_MAIN, font=FONT_MSG, lmargin1=16, lmargin2=16)
        self.chat.tag_config("thinking",   foreground=MUTED, font=FONT_SMALL)
        self.chat.tag_config("divider",    foreground=TEXT_DIM)
        self.chat.tag_config("skill_msg",  foreground=GREEN, font=FONT_MSG, lmargin1=16, lmargin2=16)
        self.chat.tag_config("error_msg",  foreground=RED, font=FONT_MSG, lmargin1=16, lmargin2=16)

        # Input field
        input_frame = tk.Frame(bottom, bg=BG_INPUT)
        input_frame.pack(fill="x")

        self.prompt_label = tk.Label(
            input_frame, text="›", font=("Consolas", 18),
            fg=ACCENT, bg=BG_INPUT, padx=4
        )
        self.prompt_label.pack(side="left")

        self.entry = tk.Entry(
            input_frame,
            font=FONT_INPUT,
            bg=BG_INPUT,
            fg=USER_COLOR,
            insertbackground=ACCENT,
            bd=0,
            highlightthickness=0,
            relief="flat",
        )
        self.entry.pack(side="left", fill="x", expand=True, ipady=4)
        self.entry.bind("<Return>", self._on_send)
        self.entry.bind("<Up>", self._history_up)
        self.entry.focus()

        send_btn = tk.Button(
            input_frame,
            text="SEND",
            font=FONT_SMALL,
            fg=BG,
            bg=ACCENT,
            activebackground=BOT_COLOR,
            activeforeground=BG,
            bd=0,
            padx=16,
            pady=6,
            cursor="hand2",
            relief="flat",
            command=self._on_send,
        )
        send_btn.pack(side="right", padx=(10, 0))

        # Hint
        tk.Label(
            bottom,
            text="Enter — отправить  ·  Ctrl+C — выход  ·  'help' — список команд",
            font=FONT_SMALL,
            fg=TEXT_DIM,
            bg=BG_INPUT,
        ).pack(anchor="w", pady=(6, 0))

        # Input history
        self._history: list[str] = []
        self._history_idx = -1

    # ─── Greeting ─────────────────────────────────────────────────

    def _greet(self):
        self._append_bot(
            "Система запущена. Все модули активны.\n"
            "Напиши что-нибудь — я отвечу.\n"
            "Введи 'help' чтобы увидеть доступные команды.",
            tag="bot_msg"
        )

    # ─── Message rendering ────────────────────────────────────────

    def _append(self, text: str, tag: str):
        self.chat.config(state="normal")
        self.chat.insert("end", text, tag)
        self.chat.config(state="disabled")
        self.chat.see("end")

    def _append_user(self, text: str):
        self._append("\n  YOU  \n", "user_label")
        self._append(f"  {text}\n", "user_msg")

    def _append_bot(self, text: str, tag="bot_msg"):
        self._append("\n  JARVIS  \n", "bot_label")
        self._append(f"  {text}\n", tag)

    def _append_thinking(self):
        self.chat.config(state="normal")
        self.chat.insert("end", "\n  ", "bot_label")
        self._thinking_mark = self.chat.index("end")
        self.chat.insert("end", "  processing", "thinking")
        self.chat.config(state="disabled")
        self.chat.see("end")
        self._animate_dots()

    def _remove_thinking(self):
        if self._dot_job:
            self.root.after_cancel(self._dot_job)
            self._dot_job = None
        self.chat.config(state="normal")
        # Delete from thinking mark to end
        try:
            self.chat.delete(self._thinking_mark + "-2l", "end")
        except Exception:
            pass
        self.chat.config(state="disabled")

    def _animate_dots(self):
        dots = "." * (self._dot_count % 4)
        spaces = " " * (3 - self._dot_count % 4)
        try:
            self.chat.config(state="normal")
            # Find and update the thinking line
            start = self._thinking_mark
            line_end = self.chat.index(start + " lineend")
            self.chat.delete(start, line_end)
            self.chat.insert(start, f"  processing{dots}{spaces}", "thinking")
            self.chat.config(state="disabled")
        except Exception:
            pass
        self._dot_count += 1
        self._dot_job = self.root.after(400, self._animate_dots)

    def _set_status(self, text: str, color: str):
        self.status_label.config(text=text, fg=color)
        self.status_dot.config(fg=color)

    # ─── Input handling ───────────────────────────────────────────

    def _on_send(self, event=None):
        if self.thinking:
            return
        text = self.entry.get().strip()
        if not text:
            return

        self._history.insert(0, text)
        self._history_idx = -1
        self.entry.delete(0, "end")

        self._append_user(text)
        self._start_thinking(text)

    def _history_up(self, event=None):
        if self._history:
            self._history_idx = min(self._history_idx + 1, len(self._history) - 1)
            self.entry.delete(0, "end")
            self.entry.insert(0, self._history[self._history_idx])

    # ─── Async processing ─────────────────────────────────────────

    def _start_thinking(self, user_input: str):
        self.thinking = True
        self._set_status("THINKING", ACCENT)
        self._append_thinking()
        self.entry.config(state="disabled")
        eva_bridge.set_thinking()

        thread = threading.Thread(target=self._run_async, args=(user_input,), daemon=True)
        thread.start()

    def _run_async(self, user_input: str):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(self._process(user_input))
            if result == "[STREAM]":
                try:
                    loop.run_until_complete(self._process_stream(user_input))
                except Exception as e:
                    self.root.after(0, self._on_reply, f"[ERROR] {e}")
                finally:
                    self.root.after(0, self._finish_stream)
            else:
                self.root.after(0, self._on_reply, result)
        except Exception as e:
            self.root.after(0, self._on_reply, f"[ERROR] {e}")
        finally:
            loop.close()

    def _finish_stream(self):
        self.thinking = False
        self.entry.config(state="normal")
        self.entry.focus()
        self._set_status("ONLINE", GREEN)
        eva_bridge.set_speaking()
        self.root.after(3000, eva_bridge.set_idle)

    async def _process(self, user_input: str) -> str:
        # Try skills first
        result = await self.skills.dispatch(user_input)
        if result:
            return f"[SKILL] {result}"
        # Fall back to LLM
        return await self.llm.chat(user_input)

    def _on_reply(self, response: str):
        self._remove_thinking()
        self.thinking = False
        self.entry.config(state="normal")
        self.entry.focus()
        self._set_status("ONLINE", GREEN)
        eva_bridge.set_speaking()
        self.root.after(3000, eva_bridge.set_idle)

        if response.startswith("[SKILL] "):
            self._append_bot(response[8:], tag="skill_msg")
        elif response.startswith("[ERROR]"):
            self._append_bot(response, tag="error_msg")
        else:
            self._append_bot(response)

    # ─── Skills setup ─────────────────────────────────────────────

    def _build_skills(self) -> SkillManager:
        manager = SkillManager()
        manager.register(TimeSkill())
        manager.register(TimerSkill())
        manager.register(ClearMemorySkill(self.memory))
        manager.register(SystemInfoSkill())
        manager.register(SearchWebSkill())
        manager.register(CryptoSkill())
        manager.register(CurrencySkill())
        manager.register(NewsSkill())
        manager.register(NotesSkill())
        manager.register(ReminderSkill())
        manager.register(CalculatorSkill())
        manager.register(NameSkill())
        manager.register(OpenAppSkill())
        manager.register(WeatherSkill())
        manager.register(DiarySkill())
        manager.register(GamesSkill())
        manager.register(ScreenshotSkill())
        manager.register(VolumeSkill())
        manager.register(ClipboardSkill())
        manager.register(ListSkillsSkill(manager))
        return manager


    def _build_settings_panel(self):
        f = self._settings_frame

        tk.Label(f, text="НАСТРОЙКИ", font=("Consolas", 10, "bold"),
                 fg=ACCENT, bg=BG_PANEL).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0,10))

        # Eva model switcher
        tk.Label(f, text="Модель Евы:", font=FONT_SMALL,
                 fg=TEXT_DIM, bg=BG_PANEL).grid(row=1, column=0, sticky="w", padx=(0,8))

        self._eva_model = tk.StringVar(value="eva1")
        models = [("EVA 1", "eva1"), ("EVA 2", "eva2"), ("JARVIS", "jarvis")]
        for i, (label, val) in enumerate(models):
            tk.Radiobutton(
                f, text=label, variable=self._eva_model, value=val,
                font=FONT_SMALL, fg=TEXT_DIM, bg=BG_PANEL,
                selectcolor=BG_PANEL, activebackground=BG_PANEL,
                activeforeground=ACCENT,
                command=lambda v=val: eva_bridge.set_model(v),
            ).grid(row=1, column=i+1, padx=4)

        # Eva toggle
        tk.Label(f, text="Ева:", font=FONT_SMALL,
                 fg=TEXT_DIM, bg=BG_PANEL).grid(row=2, column=0, sticky="w", pady=(8,0))

        self._eva_enabled = tk.BooleanVar(value=True)
        tk.Checkbutton(
            f, text="Показывать", variable=self._eva_enabled,
            font=FONT_SMALL, fg=TEXT_DIM, bg=BG_PANEL,
            selectcolor=BG_PANEL, activebackground=BG_PANEL,
            command=self._toggle_eva,
        ).grid(row=2, column=1, columnspan=2, sticky="w", pady=(8,0))

        # TTS toggle
        tk.Label(f, text="Голос:", font=FONT_SMALL,
                 fg=TEXT_DIM, bg=BG_PANEL).grid(row=3, column=0, sticky="w", pady=(8,0))
        self._tts_enabled = tk.BooleanVar(value=False)
        tk.Checkbutton(
            f, text="Озвучивать ответы", variable=self._tts_enabled,
            font=FONT_SMALL, fg=TEXT_DIM, bg=BG_PANEL,
            selectcolor=BG_PANEL, activebackground=BG_PANEL,
        ).grid(row=3, column=1, columnspan=2, sticky="w", pady=(8,0))

        # Separator
        tk.Frame(f, bg=BORDER, height=1).grid(row=4, column=0, columnspan=4, sticky="ew", pady=(12,0))

        # Eva status
        tk.Label(f, text="СТАТУС ЕВЫ", font=("Consolas", 9, "bold"),
                 fg=ACCENT, bg=BG_PANEL).grid(row=5, column=0, columnspan=4, sticky="w", pady=(8,2))

        self._mood_label = tk.Label(f, text="Настроение: —", font=FONT_SMALL, fg=TEXT_DIM, bg=BG_PANEL)
        self._mood_label.grid(row=6, column=0, columnspan=4, sticky="w")

        self._rel_label = tk.Label(f, text="Отношение: —", font=FONT_SMALL, fg=TEXT_DIM, bg=BG_PANEL)
        self._rel_label.grid(row=7, column=0, columnspan=4, sticky="w")

        self._phase_label = tk.Label(f, text="Фаза: —", font=FONT_SMALL, fg=TEXT_DIM, bg=BG_PANEL)
        self._phase_label.grid(row=8, column=0, columnspan=4, sticky="w")

        self._msg_label = tk.Label(f, text="Сообщений: 0", font=FONT_SMALL, fg=TEXT_DIM, bg=BG_PANEL)
        self._msg_label.grid(row=9, column=0, columnspan=2, sticky="w")

        # Cycle day setter
        tk.Label(f, text="День цикла:", font=FONT_SMALL, fg=TEXT_DIM, bg=BG_PANEL).grid(
            row=10, column=0, sticky="w", pady=(6,0))
        self._cycle_var = tk.StringVar(value="14")
        tk.Entry(f, textvariable=self._cycle_var, width=4, bg=BG_INPUT,
                 fg=TEXT_MAIN, font=FONT_SMALL, insertbackground=ACCENT).grid(
            row=10, column=1, sticky="w", pady=(6,0))
        tk.Button(f, text="Задать", font=FONT_SMALL, fg=TEXT_DIM, bg=BG_PANEL,
                  bd=0, cursor="hand2",
                  command=self._set_cycle_day).grid(row=10, column=2, sticky="w", padx=4, pady=(6,0))

        # Separator 2
        tk.Frame(f, bg=BORDER, height=1).grid(row=11, column=0, columnspan=4, sticky="ew", pady=(10,0))

        # Clear memory button
        tk.Button(
            f, text="🗑 Очистить память", font=FONT_SMALL,
            fg=TEXT_DIM, bg=BG_PANEL,
            activeforeground=RED, activebackground=BG_PANEL,
            bd=0, cursor="hand2", pady=4,
            command=self._clear_memory_btn,
        ).grid(row=12, column=0, columnspan=2, sticky="w", pady=(8,0))

    def _show_reminder(self, text: str):
        """Show reminder as a message in chat."""
        self._append_bot(f"⏰ Напоминание: {text}", tag="skill_msg")
        # Win toast handled by reminder_service

    def _update_eva_status(self):
        """Update Eva status panel."""
        try:
            from eva_persona import persona
            s = persona.get_status()
            if hasattr(self, "_mood_label"):
                self._mood_label.config(text=f"Настроение: {s['mood_name']}", fg=s['mood_color'])
                self._rel_label.config(text=f"Отношение: {s['rel_name']} ({s['rel_val']:.0f}/100)", fg=s['rel_color'])
                self._phase_label.config(text=f"Фаза: {s['phase_emoji']} {s['phase_name']} (день {s['phase_day']})")
                self._msg_label.config(text=f"Сообщений: {s['messages']}")
        except Exception:
            pass
        self.root.after(10000, self._update_eva_status)  # обновлять каждые 10с

    def _toggle_settings(self):
        self._settings_open = not self._settings_open
        if self._settings_open:
            self._settings_frame.pack(before=self._chat_frame_ref, fill="x")
        else:
            self._settings_frame.pack_forget()

    def _toggle_eva(self):
        if self._eva_enabled.get():
            eva_bridge.launch()
        else:
            eva_bridge.kill()

    def _set_cycle_day(self):
        try:
            from eva_persona import persona
            day = int(self._cycle_var.get())
            if 1 <= day <= 28:
                persona.set_cycle_day(day)
                self._update_eva_status()
        except Exception:
            pass

    def _clear_memory_btn(self):
        self.memory.clear()
        self._append_bot("Память очищена.", tag="skill_msg")

    def on_close(self):
        eva_bridge.kill()
        if hasattr(self, '_tray') and self._tray:
            self._tray.stop()
        self.memory.close()
        self.root.destroy()

    def minimize_to_tray(self):
        """Hide window to tray."""
        self.root.withdraw()

    def restore_from_tray(self, icon=None, item=None):
        """Restore window from tray."""
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()


# ─── Entry point ──────────────────────────────────────────────────

def main():
    root = tk.Tk()
    app = JarvisGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)

    # Center window
    root.update_idletasks()
    w, h = 900, 680
    x = (root.winfo_screenwidth() - w) // 2
    y = (root.winfo_screenheight() - h) // 2
    root.geometry(f"{w}x{h}+{x}+{y}")

    # Setup tray icon
    app._tray = tray_icon.setup_tray(
        on_show=lambda icon, item: app.restore_from_tray(),
        on_quit=lambda icon, item: app.on_close(),
    )

    # Minimize to tray on X button (instead of closing)
    root.protocol("WM_DELETE_WINDOW", app.minimize_to_tray)

    # Start Eva status updates
    root.after(2000, app._update_eva_status)

    # Start reminder service
    reminder_service.start()
    reminder_service.register_callback(
        lambda text: app.root.after(0, lambda: app._show_reminder(text))
    )

    # Launch Eva window after main GUI is ready
    root.after(1500, eva_bridge.launch)

    root.mainloop()


if __name__ == "__main__":
    main()
