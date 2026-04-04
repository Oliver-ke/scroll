"""Agent definitions and SDK client configuration."""

from claude_agent_sdk import AgentDefinition, ClaudeAgentOptions

from src.config import PROJECT_DIR
from src.prompts import RESEARCHER_PROMPT, get_writer_prompt, load_system_prompt
from src.tools import create_tools_server

AGENTS = {
    "researcher": AgentDefinition(
        description="Research assistant that searches the web for current information on any topic. Use this to gather facts, statistics, and sources before writing.",
        prompt=RESEARCHER_PROMPT,
        tools=["Read", "Write", "Glob"],
        model="haiku",
    ),
    "writer": AgentDefinition(
        description="Content writer that produces articles, blog posts, and social media content. Delegate writing tasks to this agent with full context.",
        prompt=get_writer_prompt(),
        tools=["Read", "Write", "Glob"],
        model="sonnet",
    ),
}


def build_options(resume: str | None = None) -> ClaudeAgentOptions:
    """Build ClaudeAgentOptions, optionally resuming a previous SDK session."""
    return ClaudeAgentOptions(
        cwd=str(PROJECT_DIR),
        system_prompt=load_system_prompt(),
        allowed_tools=[
            "Read", "Write", "Glob", "Grep", "Agent",
            "mcp__content-tools__web_search",
            "mcp__content-tools__generate_image",
            "mcp__content-tools__check_plagiarism",
        ],
        mcp_servers={"content-tools": create_tools_server()},
        agents=AGENTS,
        model="sonnet",
        resume=resume,
        permission_mode="acceptEdits",
    )
