"""
skill_manager.py — Plugin system for Jarvis skills.

Skills are small modules in the skills/ folder. Each skill registers
itself with a name, description, and trigger keywords. The manager
checks user input against keywords before falling back to the LLM.

Adding a new skill:
    1. Create skills/my_skill.py
    2. Subclass BaseSkill
    3. Import and register it in skill_manager.py
"""

import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


# ─── Base class ───────────────────────────────────────────────────

class BaseSkill(ABC):
    """
    Every skill must inherit from this and implement:
    - name: unique identifier
    - description: one-line description for debugging
    - keywords: list of trigger words (lowercase)
    - execute(): the actual skill logic
    """

    name: str = ""
    description: str = ""
    keywords: list[str] = []

    @abstractmethod
    async def execute(self, user_input: str) -> str:
        """
        Run the skill and return a response string.
        Return empty string "" to fall through to LLM.
        """
        ...

    def matches(self, user_input: str) -> bool:
        """Return True if any keyword appears in the user input."""
        lowered = user_input.lower()
        return any(kw in lowered for kw in self.keywords)


# ─── Manager ──────────────────────────────────────────────────────

class SkillManager:
    """
    Holds all registered skills and dispatches user input to them.

    Skills are checked in registration order.
    First matching skill wins. If none match, returns None
    and the caller should fall back to the LLM.

    Usage:
        manager = SkillManager()
        result = await manager.dispatch("set a timer for 5 minutes")
        if result is None:
            result = await llm.chat(user_input)
    """

    def __init__(self) -> None:
        self._skills: list[BaseSkill] = []

    def register(self, skill: BaseSkill) -> None:
        """Register a skill instance."""
        self._skills.append(skill)
        logger.info("Skill registered: %s (%s)", skill.name, ", ".join(skill.keywords))

    async def dispatch(self, user_input: str) -> str | None:
        """
        Find the first matching skill and execute it.
        Returns None if no skill matches.
        """
        for skill in self._skills:
            if skill.matches(user_input):
                logger.info("Skill matched: %s", skill.name)
                try:
                    result = await skill.execute(user_input)
                    if result:
                        return result
                except Exception as exc:
                    logger.error("Skill '%s' raised an error: %s", skill.name, exc)
        return None

    def list_skills(self) -> list[dict]:
        """Return info about all registered skills."""
        return [{"name": s.name, "description": s.description, "keywords": s.keywords} for s in self._skills]
