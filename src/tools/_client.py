"""Shared API client factories for tools."""

import os

from tavily import TavilyClient


def missing_key_error(key_name: str) -> dict:
    """Return a standardized MCP error response for a missing API key."""
    return {
        "content": [{"type": "text", "text": f"Error: {key_name} not set"}],
        "is_error": True,
    }


def get_tavily_client() -> TavilyClient | None:
    """Create a Tavily client from the environment, or None if the key is missing."""
    api_key = os.environ.get("TAVILY_API_KEY")
    if not api_key:
        return None
    return TavilyClient(api_key=api_key)
