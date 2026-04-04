"""Multi-agent content generation system.

Entry point for the Chainlit application.

Usage:
    uv run chainlit run app.py [--watch]
"""

from src.db import ensure_tables  # noqa: F401 — registers @cl.data_layer
from src.auth import auth_callback  # noqa: F401 — registers @cl.password_auth_callback
from src.starters import set_starters  # noqa: F401 — registers @cl.set_starters
from src.handlers import (  # noqa: F401 — registers Chainlit event handlers
    on_chat_start,
    on_chat_resume,
    on_message,
    on_chat_end,
)

# Ensure database tables exist on startup
ensure_tables()
