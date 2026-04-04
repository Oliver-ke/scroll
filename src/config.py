"""Shared configuration: paths and environment loading."""

from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_DIR = Path(__file__).parent.parent
DB_PATH = PROJECT_DIR / ".data" / "chat.db"
