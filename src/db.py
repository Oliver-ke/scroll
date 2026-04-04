"""Database setup for Chainlit's SQLAlchemy data layer.

Creates SQLite tables on startup. Safe to re-run — uses CREATE TABLE IF NOT EXISTS.
"""

import sqlite3

import chainlit as cl
from chainlit.data.sql_alchemy import SQLAlchemyDataLayer

from src.config import DB_PATH


def ensure_tables():
    """Create all required Chainlit tables if they don't exist."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            "id"          TEXT PRIMARY KEY,
            "identifier"  TEXT UNIQUE,
            "createdAt"   TEXT,
            "metadata"    TEXT
        );

        CREATE TABLE IF NOT EXISTS threads (
            "id"             TEXT PRIMARY KEY,
            "createdAt"      TEXT,
            "name"           TEXT,
            "userId"         TEXT,
            "userIdentifier" TEXT,
            "tags"           TEXT,
            "metadata"       TEXT
        );

        CREATE TABLE IF NOT EXISTS steps (
            "id"            TEXT PRIMARY KEY,
            "name"          TEXT,
            "type"          TEXT,
            "threadId"      TEXT,
            "parentId"      TEXT,
            "command"       TEXT,
            "modes"         TEXT,
            "streaming"     BOOLEAN,
            "waitForAnswer" BOOLEAN,
            "isError"       BOOLEAN,
            "metadata"      TEXT,
            "tags"          TEXT,
            "input"         TEXT,
            "output"        TEXT,
            "createdAt"     TEXT,
            "start"         TEXT,
            "end"           TEXT,
            "generation"    TEXT,
            "showInput"     TEXT,
            "defaultOpen"   BOOLEAN,
            "autoCollapse"  BOOLEAN,
            "language"      TEXT,
            "indent"        INTEGER
        );

        CREATE TABLE IF NOT EXISTS elements (
            "id"           TEXT PRIMARY KEY,
            "threadId"     TEXT,
            "type"         TEXT,
            "chainlitKey"  TEXT,
            "url"          TEXT,
            "objectKey"    TEXT,
            "name"         TEXT,
            "display"      TEXT,
            "size"         TEXT,
            "language"     TEXT,
            "page"         TEXT,
            "props"        TEXT,
            "autoPlay"     BOOLEAN,
            "playerConfig" TEXT,
            "forId"        TEXT,
            "mime"         TEXT
        );

        CREATE TABLE IF NOT EXISTS feedbacks (
            "id"       TEXT PRIMARY KEY,
            "forId"    TEXT,
            "threadId" TEXT,
            "value"    INTEGER,
            "comment"  TEXT
        );
    """)

    conn.commit()
    conn.close()


@cl.data_layer
def get_data_layer():
    """Provide the Chainlit data layer backed by SQLite."""
    return SQLAlchemyDataLayer(conninfo=f"sqlite+aiosqlite:///{DB_PATH}")
