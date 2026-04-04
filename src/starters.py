"""Chainlit conversation starters."""

import chainlit as cl


@cl.set_starters
async def set_starters():
    """Define quick-start options shown at the beginning of a new chat."""
    return [
        cl.Starter(
            label="Write a blog post",
            message="I want to write a blog post. Let's figure out the topic together.",
            icon="/public/icons/blog.svg",
        ),
        cl.Starter(
            label="LinkedIn post",
            message="I want to write a LinkedIn post. Ask me what it should be about.",
            icon="/public/icons/linkedin.svg",
        ),
        cl.Starter(
            label="Twitter/X thread",
            message="I want to create a Twitter thread. Help me pick a topic and angle.",
            icon="/public/icons/twitter.svg",
        ),
        cl.Starter(
            label="Repurpose an article",
            message="I have an existing article I'd like to repurpose for social media. I'll paste the content next.",
            icon="/public/icons/repurpose.svg",
        ),
    ]
