"""Prompt definitions for all agents."""

from src.prompts.orchestrator import load_system_prompt
from src.prompts.researcher import RESEARCHER_PROMPT
from src.prompts.writer import get_writer_prompt

__all__ = ["load_system_prompt", "RESEARCHER_PROMPT", "get_writer_prompt"]
