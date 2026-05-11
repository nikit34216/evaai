"""
llm.py — Unified LLM wrapper supporting Anthropic Claude and OpenAI.

Both providers expose the same interface: send a list of messages,
get a string reply. Conversation history is injected automatically
from Memory. Switch provider by changing LLM_PROVIDER in .env.
"""

import logging
from abc import ABC, abstractmethod
from typing import AsyncIterator

from config import settings
from memory import Memory

logger = logging.getLogger(__name__)

try:
    from eva_persona import persona as _persona
except ImportError:
    _persona = None

def get_system_prompt() -> str:
    if _persona:
        return _persona.build_system_prompt()
    return """Ты — Ева, умный и дружелюбный ИИ-ассистент. Отвечай кратко и по делу на языке пользователя."""


# ─── Abstract base ────────────────────────────────────────────────

class BaseLLM(ABC):
    """Common interface every LLM provider must implement."""

    @abstractmethod
    async def ask(self, messages: list[dict]) -> str:
        """Send messages and return a complete response string."""
        ...

    @abstractmethod
    async def stream(self, messages: list[dict]) -> AsyncIterator[str]:
        """Send messages and yield response chunks as they arrive."""
        ...


# ─── Anthropic ────────────────────────────────────────────────────

class AnthropicLLM(BaseLLM):
    """Claude via the Anthropic SDK."""

    def __init__(self) -> None:
        import anthropic
        self._client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        self._model = settings.anthropic_model
        logger.info("AnthropicLLM ready — model: %s", self._model)

    async def ask(self, messages: list[dict]) -> str:
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=1024,
            system=get_system_prompt(),
            messages=messages,
        )
        return response.content[0].text

    async def stream(self, messages: list[dict]) -> AsyncIterator[str]:
        async with self._client.messages.stream(
            model=self._model,
            max_tokens=1024,
            system=get_system_prompt(),
            messages=messages,
        ) as stream:
            async for text in stream.text_stream:
                yield text


# ─── OpenAI ───────────────────────────────────────────────────────

class OpenAILLM(BaseLLM):
    """GPT via the OpenAI SDK."""

    def __init__(self) -> None:
        from openai import AsyncOpenAI
        self._client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            base_url="https://openrouter.ai/api/v1",
        )
        self._model = settings.openai_model
        logger.info("OpenAILLM ready — model: %s", self._model)

    async def ask(self, messages: list[dict]) -> str:
        all_messages = [{"role": "system", "content": get_system_prompt()}] + messages
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=all_messages,
        )
        return response.choices[0].message.content or ""

    async def stream(self, messages: list[dict]) -> AsyncIterator[str]:
        all_messages = [{"role": "system", "content": get_system_prompt()}] + messages
        stream = await self._client.chat.completions.create(
            model=self._model,
            messages=all_messages,
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta


# ─── Factory + high-level interface ───────────────────────────────

def _create_llm() -> BaseLLM:
    provider = settings.llm_provider.lower()
    if provider == "anthropic":
        return AnthropicLLM()
    if provider == "openai":
        return OpenAILLM()
    raise ValueError(f"Unknown LLM_PROVIDER: '{provider}'. Use 'anthropic' or 'openai'.")


class LLMClient:
    """
    High-level LLM client that wires the provider to Memory.

    Usage:
        client = LLMClient(memory)
        reply = await client.chat("What time is it?")
    """

    def __init__(self, memory: Memory) -> None:
        self._llm = _create_llm()
        self._memory = memory

    async def chat(self, user_message: str) -> str:
        """
        Save user message, call LLM with full history, save and return reply.
        """
        # Update Eva persona
        if _persona:
            _persona.extract_facts(user_message)
            _persona.update_mood(user_message)
            _persona.increase_relation(0.5)

        self._memory.add("user", user_message)
        context = self._memory.get_context()

        try:
            reply = await self._llm.ask(context)
        except Exception as exc:
            logger.error("LLM request failed: %s", exc)
            reply = "Sorry, I ran into an error. Please try again."

        self._memory.add("assistant", reply)
        return reply

    async def chat_stream(self, user_message: str) -> AsyncIterator[str]:
        """
        Same as chat() but yields reply chunks as they stream in.
        Full reply is saved to memory once streaming is done.
        """
        self._memory.add("user", user_message)
        context = self._memory.get_context()

        full_reply: list[str] = []
        try:
            async for chunk in self._llm.stream(context):
                full_reply.append(chunk)
                yield chunk
        except Exception as exc:
            logger.error("LLM stream failed: %s", exc)
            yield "Sorry, I ran into an error."
            return

        self._memory.add("assistant", "".join(full_reply))
