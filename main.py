"""
main.py — Jarvis entry point.

Supports two modes:
  - Text mode (default): type in terminal, Jarvis replies in terminal + TTS
  - Voice mode (--voice): speak into mic, Jarvis listens and replies

Run:
    python main.py           # Text mode
    python main.py --voice   # Voice mode
"""

import asyncio
import logging
import sys
import argparse

from rich.console import Console
from rich.prompt import Prompt
from rich.panel import Panel
from rich.text import Text

# ─── Jarvis modules ───────────────────────────────────────────────
from config import settings
from memory import Memory
from llm import LLMClient
from tts import TTSClient
from skill_manager import SkillManager
from skills.builtin import (
    TimeSkill,
    TimerSkill,
    ClearMemorySkill,
    SystemInfoSkill,
    ListSkillsSkill,
)

# ─── Logging setup ────────────────────────────────────────────────
logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("jarvis")

console = Console()


# ─── Setup ────────────────────────────────────────────────────────

def build_skill_manager(memory: Memory) -> SkillManager:
    """Register all skills and return the manager."""
    manager = SkillManager()
    manager.register(TimeSkill())
    manager.register(TimerSkill())
    manager.register(ClearMemorySkill(memory))
    manager.register(SystemInfoSkill())
    manager.register(ListSkillsSkill(manager))
    return manager


# ─── Main loop ────────────────────────────────────────────────────

async def process_input(
    user_input: str,
    llm: LLMClient,
    tts: TTSClient,
    skills: SkillManager,
) -> None:
    """Handle one turn of conversation: skills → LLM → TTS → print."""
    user_input = user_input.strip()
    if not user_input:
        return

    # Check skills first
    response = await skills.dispatch(user_input)

    # Fall back to LLM
    if response is None:
        console.print(f"[dim]Thinking...[/dim]")
        response = await llm.chat(user_input)

    # Print response
    console.print(Panel(
        Text(response, style="bold white"),
        title=f"[cyan]{settings.jarvis_name}[/cyan]",
        border_style="cyan",
    ))

    # Speak response
    await tts.speak(response)


async def text_loop(llm: LLMClient, tts: TTSClient, skills: SkillManager) -> None:
    """Interactive text input loop."""
    console.print(Panel(
        f"[bold cyan]{settings.jarvis_name} is ready.[/bold cyan]\n"
        "[dim]Type your message and press Enter. Ctrl+C to exit.[/dim]",
        border_style="cyan"
    ))

    while True:
        try:
            user_input = Prompt.ask("[bold yellow]You[/bold yellow]")
            if user_input.lower() in ("exit", "quit", "bye"):
                console.print("[dim]Goodbye.[/dim]")
                break
            await process_input(user_input, llm, tts, skills)
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Shutting down.[/dim]")
            break


async def voice_loop(llm: LLMClient, tts: TTSClient, skills: SkillManager) -> None:
    """Voice input loop using microphone + Whisper."""
    from audio import AudioRecorder
    from stt import STTClient

    recorder = AudioRecorder()
    stt = STTClient()

    console.print(Panel(
        f"[bold cyan]{settings.jarvis_name} is listening.[/bold cyan]\n"
        "[dim]Speak into your microphone. Ctrl+C to exit.[/dim]",
        border_style="cyan"
    ))

    while True:
        try:
            console.print("[dim]🎙️  Listening...[/dim]")
            wav_bytes = await recorder.record()
            if not wav_bytes:
                continue

            user_input = await stt.transcribe(wav_bytes)
            if not user_input:
                continue

            console.print(f"[bold yellow]You:[/bold yellow] {user_input}")
            await process_input(user_input, llm, tts, skills)

        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Shutting down.[/dim]")
            break


# ─── Entry point ──────────────────────────────────────────────────

async def main() -> None:
    parser = argparse.ArgumentParser(description="Jarvis AI Assistant")
    parser.add_argument("--voice", action="store_true", help="Use voice input instead of text")
    parser.add_argument("--no-tts", action="store_true", help="Disable text-to-speech output")
    args = parser.parse_args()

    # Init core components
    memory = Memory()
    llm = LLMClient(memory)
    tts = TTSClient() if not args.no_tts else _SilentTTS()
    skills = build_skill_manager(memory)

    if args.voice:
        await voice_loop(llm, tts, skills)
    else:
        await text_loop(llm, tts, skills)

    memory.close()


class _SilentTTS:
    """Dummy TTS that does nothing — used with --no-tts flag."""
    async def speak(self, text: str) -> None:
        pass


if __name__ == "__main__":
    asyncio.run(main())
