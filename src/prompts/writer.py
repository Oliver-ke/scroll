"""Writer agent prompt, loaded from AGENTS.md."""

from src.config import PROJECT_DIR


def get_writer_prompt() -> str:
    """Load the writer agent system prompt from AGENTS.md."""
    return (PROJECT_DIR / "AGENTS.md").read_text()
