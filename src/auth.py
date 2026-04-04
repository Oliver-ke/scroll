"""Chainlit authentication callback."""

import os

import chainlit as cl


@cl.password_auth_callback
async def auth_callback(username: str, password: str):
    """Validate user credentials against the CHAT_PASSWORD env var."""
    expected = os.environ.get("CHAT_PASSWORD", "admin")
    if password == expected:
        return cl.User(identifier=username, metadata={"role": "admin"})
    return None
