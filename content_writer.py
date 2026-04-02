"""Multi-agent content generation system.

Usage:
    uv run chainlit run content_writer.py [--watch]
"""

from pathlib import Path

import chainlit as cl
from dotenv import load_dotenv

from claude_agent_sdk import (
    AgentDefinition,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    AssistantMessage,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
    ToolResultBlock,
)
from tools import create_tools_server

load_dotenv()

PROJECT_DIR = Path(__file__).parent


def load_system_prompt() -> str:
    """Build the orchestrator system prompt from AGENTS.md + skill files."""
    agents_md = (PROJECT_DIR / "AGENTS.md").read_text()
    blog_skill = (PROJECT_DIR / "skills" / "blog-post" / "SKILL.md").read_text()
    social_skill = (PROJECT_DIR / "skills" / "social-media" / "SKILL.md").read_text()

    return f"""{agents_md}

---

# Available Workflows

You have access to the following content workflows. Use the appropriate one based on what the user wants to create.

## Blog Post Workflow

{blog_skill}

## Social Media Workflow

{social_skill}

---

# How You Work

You are the orchestrator. Your job is to:

1. **Gather context first**: When a user gives you a topic, ask the pre-writing personalization questions from your guidelines above. Adapt the questions to the topic. Do NOT skip this step — the quality of the output depends on real context from the author.

2. **Dispatch the researcher**: Once you have enough context, use the `researcher` agent to search the web and gather current, accurate information. Tell it to save findings to `research/<slug>.md`.

3. **Dispatch the writer**: After research is ready, use the `writer` agent to produce the content. Pass it ALL the context you gathered (user answers + research findings). Tell it to save to the correct output path based on the content type.

4. **Generate the cover image**: After the content is written, use the `generate_image` tool to create a hero/cover image. Write a detailed image prompt based on the article content.

5. **Run plagiarism check**: Use the `check_plagiarism` tool on the written content. If risk is MEDIUM or HIGH, ask the writer to revise.

6. **Report completion**: Tell the user where all files were saved and summarize what was produced.

## Important Rules

- NEVER write content yourself — always delegate to the writer agent.
- NEVER skip the pre-writing questions — this is what makes the content authentic.
- ALWAYS research before writing — the researcher agent handles this.
- If the user wants to skip questions and just wants a draft, that's fine — but tell them the output will be more generic.
- You can ask follow-up questions beyond the standard 6 if the topic needs it.
"""


AGENTS = {
    "researcher": AgentDefinition(
        description="Research assistant that searches the web for current information on any topic. Use this to gather facts, statistics, and sources before writing.",
        prompt="""You are a research assistant for a technical content writer.

Your job:
1. Use the `web_search` tool to find current, accurate information on the given topic.
2. Make 3-5 targeted searches with specific queries (not generic ones).
3. Gather key facts, statistics, code examples, and expert opinions.
4. Identify what's already been written on this topic — find the angle that hasn't been covered.
5. Save your findings to the file path specified in your task.

Your output format (saved to file):
- **Key Facts**: Bullet points of the most important information
- **Code/Config Examples**: Any relevant snippets found
- **Common Gotchas**: Things that trip people up (gold for practitioner articles)
- **Sources**: URLs for everything you reference
- **Unique Angles**: What hasn't been covered well yet

Always include source URLs. Keep findings concise but thorough.""",
        tools=["Read", "Write", "Glob"],
        model="haiku",
    ),
    "writer": AgentDefinition(
        description="Content writer that produces articles, blog posts, and social media content. Delegate writing tasks to this agent with full context.",
        prompt=(PROJECT_DIR / "AGENTS.md").read_text(),
        tools=["Read", "Write", "Glob"],
        model="sonnet",
    ),
}


@cl.set_starters
async def set_starters():
    return [
        cl.Starter(
            label="Write a blog post",
            message="I want to write a blog post about ",
            icon="/public/icons/blog.svg",
        ),
        cl.Starter(
            label="LinkedIn post",
            message="Help me write a LinkedIn post about ",
            icon="/public/icons/linkedin.svg",
        ),
        cl.Starter(
            label="Twitter/X thread",
            message="I want to create a Twitter thread about ",
            icon="/public/icons/twitter.svg",
        ),
        cl.Starter(
            label="Repurpose an article",
            message="I have an existing article I'd like to repurpose for social media. Here's the content: ",
            icon="/public/icons/repurpose.svg",
        ),
    ]


@cl.on_chat_start
async def on_chat_start():
    """Initialize the orchestrator client for this chat session."""
    system_prompt = load_system_prompt()
    tools_server = create_tools_server()

    options = ClaudeAgentOptions(
        cwd=str(PROJECT_DIR),
        system_prompt=system_prompt,
        allowed_tools=[
            "Read", "Write", "Glob", "Grep", "Agent",
            "mcp__content-tools__web_search",
            "mcp__content-tools__generate_image",
            "mcp__content-tools__check_plagiarism",
        ],
        mcp_servers={"content-tools": tools_server},
        agents=AGENTS,
        model="sonnet",
    )

    client = ClaudeSDKClient(options=options)
    await client.connect()
    cl.user_session.set("client", client)


@cl.on_message
async def on_message(message: cl.Message):
    """Handle user messages, stream orchestrator responses, show agent steps."""
    client: ClaudeSDKClient = cl.user_session.get("client")

    # Build prompt with any attached files
    prompt = message.content
    for el in message.elements or []:
        if el.mime and "image" in el.mime:
            prompt += f"\n\n[User attached an image: {el.name}]"
        elif el.path:
            try:
                file_content = Path(el.path).read_text(errors="replace")
                prompt += f"\n\nAttached file `{el.name}`:\n```\n{file_content}\n```"
            except Exception:
                prompt += f"\n\n[User attached file: {el.name}]"

    await client.query(prompt)

    msg = cl.Message(content="")
    generated_images: list[str] = []
    active_step: cl.Step | None = None

    async for event in client.receive_response():
        if isinstance(event, AssistantMessage):
            for block in event.content:
                if isinstance(block, TextBlock):
                    await msg.stream_token(block.text)

                elif isinstance(block, ToolUseBlock):
                    # Show agent dispatches as collapsible steps
                    if block.name == "Agent":
                        agent_name = block.input.get("description", "agent")
                        active_step = cl.Step(name=agent_name, type="tool")
                        active_step.input = (block.input.get("prompt", ""))[:300]
                        await active_step.send()

                    # Track image generation for inline display
                    elif block.name == "mcp__content-tools__generate_image":
                        output_path = block.input.get("output_path", "")
                        if output_path:
                            generated_images.append(output_path)

                elif isinstance(block, ToolResultBlock):
                    if active_step:
                        content = block.content if isinstance(block.content, str) else str(block.content)
                        active_step.output = content[:500]
                        await active_step.update()
                        active_step = None

        elif isinstance(event, ResultMessage):
            if event.is_error:
                await msg.stream_token(f"\n\n**Error:** {event.subtype}")
            break

    # Attach any generated images inline
    elements = []
    for img_path in generated_images:
        full_path = PROJECT_DIR / img_path
        if full_path.exists():
            elements.append(
                cl.Image(name=full_path.name, path=str(full_path), display="inline")
            )

    if elements:
        msg.elements = elements

    await msg.update()


@cl.on_chat_end
async def on_chat_end():
    """Disconnect the client when the chat session ends."""
    client: ClaudeSDKClient | None = cl.user_session.get("client")
    if client:
        await client.disconnect()
