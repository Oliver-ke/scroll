"""Chainlit event handlers for the multi-agent content system."""

import json
from pathlib import Path

import chainlit as cl
import chainlit.data
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeSDKClient,
    ResultMessage,
    TextBlock,
    ToolResultBlock,
    ToolUseBlock,
)

from src.agents import build_options
from src.config import PROJECT_DIR
from src.storage import sync_content_to_s3


@cl.on_chat_start
async def on_chat_start():
    """Initialize the orchestrator client for a new chat session."""
    client = ClaudeSDKClient(options=build_options())
    await client.connect()
    cl.user_session.set("client", client)


@cl.on_chat_resume
async def on_chat_resume(thread: cl.types.ThreadDict):
    """Resume a previous chat by reconnecting to the stored SDK session."""
    metadata = thread.get("metadata") or {}
    if isinstance(metadata, str):
        metadata = json.loads(metadata)
    sdk_session_id = metadata.get("sdk_session_id")

    client = ClaudeSDKClient(options=build_options(resume=sdk_session_id))
    await client.connect()
    cl.user_session.set("client", client)
    if sdk_session_id:
        cl.user_session.set("sdk_session_id", sdk_session_id)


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
    await msg.send()
    generated_images: list[str] = []
    active_step: cl.Step | None = None
    sdk_session_id: str | None = cl.user_session.get("sdk_session_id")

    async for event in client.receive_response():
        if isinstance(event, AssistantMessage):
            if event.session_id and not sdk_session_id:
                sdk_session_id = event.session_id

            for block in event.content:
                if isinstance(block, TextBlock):
                    await msg.stream_token(block.text)

                elif isinstance(block, ToolUseBlock):
                    if block.name == "Agent":
                        agent_name = block.input.get("description", "agent")
                        active_step = cl.Step(name=agent_name, type="tool")
                        active_step.input = (block.input.get("prompt", ""))[:300]
                        await active_step.send()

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
            if event.session_id and not sdk_session_id:
                sdk_session_id = event.session_id
            if event.is_error:
                await msg.stream_token(f"\n\n**Error:** {event.subtype}")
            break

    # Persist SDK session ID to thread metadata for future resume
    if sdk_session_id and not cl.user_session.get("sdk_session_id"):
        cl.user_session.set("sdk_session_id", sdk_session_id)
        data_layer = chainlit.data._data_layer
        if data_layer:
            await data_layer.update_thread(
                thread_id=cl.context.session.thread_id,
                metadata={"sdk_session_id": sdk_session_id},
            )

    # Sync generated content to S3
    sync_content_to_s3()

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
