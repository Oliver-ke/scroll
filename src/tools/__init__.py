"""Custom MCP tools for the content generation pipeline."""

from claude_agent_sdk import create_sdk_mcp_server

from src.tools.image import generate_image
from src.tools.plagiarism import check_plagiarism
from src.tools.web_search import web_search


def create_tools_server():
    """Create the MCP server with all custom tools."""
    return create_sdk_mcp_server(
        name="content-tools",
        tools=[web_search, generate_image, check_plagiarism],
    )


__all__ = ["create_tools_server", "web_search", "generate_image", "check_plagiarism"]
