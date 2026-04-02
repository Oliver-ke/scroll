"""Custom MCP tools for the content generation pipeline."""

import os
import re
from pathlib import Path
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool
from google import genai
from google.genai import types
from tavily import TavilyClient


@tool(
    name="web_search",
    description="Search the web for current information on a topic. Returns structured results with titles, URLs, and content snippets.",
    input_schema={
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query",
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum number of results to return (default: 5)",
                "default": 5,
            },
        },
        "required": ["query"],
    },
)
async def web_search(args: dict[str, Any]) -> dict[str, Any]:
    api_key = os.environ.get("TAVILY_API_KEY")
    if not api_key:
        return {
            "content": [{"type": "text", "text": "Error: TAVILY_API_KEY not set"}],
            "is_error": True,
        }

    client = TavilyClient(api_key=api_key)
    results = client.search(
        query=args["query"],
        max_results=args.get("max_results", 5),
        include_raw_content=False,
    )

    formatted = []
    for r in results.get("results", []):
        formatted.append(f"**{r['title']}**\n{r['url']}\n{r['content']}\n")

    return {
        "content": [{"type": "text", "text": "\n---\n".join(formatted) or "No results found."}]
    }


@tool(
    name="generate_image",
    description="Generate a cover image using Google Gemini. Saves the image to the specified output path.",
    input_schema={
        "type": "object",
        "properties": {
            "prompt": {
                "type": "string",
                "description": "Detailed image generation prompt describing the desired image",
            },
            "output_path": {
                "type": "string",
                "description": "File path to save the image (e.g., blogs/my-post/hero.png)",
            },
            "aspect_ratio": {
                "type": "string",
                "description": "Aspect ratio: '16:9' for blog heroes, '1:1' for social media (default: 16:9)",
                "default": "16:9",
            },
        },
        "required": ["prompt", "output_path"],
    },
)
async def generate_image(args: dict[str, Any]) -> dict[str, Any]:
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return {
            "content": [{"type": "text", "text": "Error: GOOGLE_API_KEY not set"}],
            "is_error": True,
        }

    output_path = Path(args["output_path"])
    output_path.parent.mkdir(parents=True, exist_ok=True)

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-2.5-flash-image",
        contents=args["prompt"],
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(
                aspect_ratio=args.get("aspect_ratio", "16:9"),
            ),
        ),
    )

    for part in response.parts:
        if part.inline_data:
            image = part.as_image()
            image.save(str(output_path))
            return {
                "content": [{"type": "text", "text": f"Image saved to {output_path}"}]
            }

    return {
        "content": [{"type": "text", "text": "Error: No image was generated. Try a different prompt."}],
        "is_error": True,
    }


@tool(
    name="check_plagiarism",
    description="Check content for potential plagiarism by searching distinctive phrases on the web. Returns a risk level (LOW/MEDIUM/HIGH).",
    input_schema={
        "type": "object",
        "properties": {
            "content": {
                "type": "string",
                "description": "The full text content to check for plagiarism",
            },
        },
        "required": ["content"],
    },
)
async def check_plagiarism(args: dict[str, Any]) -> dict[str, Any]:
    api_key = os.environ.get("TAVILY_API_KEY")
    if not api_key:
        return {
            "content": [{"type": "text", "text": "Error: TAVILY_API_KEY not set"}],
            "is_error": True,
        }

    text = args["content"]

    # Extract distinctive sentences (10+ words, not code blocks)
    text_without_code = re.sub(r"```[\s\S]*?```", "", text)
    sentences = re.split(r"[.!?]\s+", text_without_code)
    candidates = [s.strip() for s in sentences if len(s.split()) >= 10]

    if not candidates:
        return {
            "content": [{"type": "text", "text": "RESULT: LOW risk\nNot enough prose content to check."}]
        }

    # Check up to 5 phrases
    phrases_to_check = candidates[:5]
    client = TavilyClient(api_key=api_key)
    matches = []

    for phrase in phrases_to_check:
        # Quote the phrase for exact-match searching
        results = client.search(query=f'"{phrase}"', max_results=3)
        hits = results.get("results", [])
        if hits:
            matches.append({
                "phrase": phrase[:80] + "..." if len(phrase) > 80 else phrase,
                "sources": [h["url"] for h in hits[:2]],
            })

    # Assess risk
    match_ratio = len(matches) / len(phrases_to_check)
    if match_ratio == 0:
        risk = "LOW"
        summary = "No exact matches found. Content appears original."
    elif match_ratio < 0.4:
        risk = "MEDIUM"
        summary = f"{len(matches)}/{len(phrases_to_check)} phrases had web matches. Review flagged sections."
    else:
        risk = "HIGH"
        summary = f"{len(matches)}/{len(phrases_to_check)} phrases matched. Significant rewriting needed."

    details = [f"RESULT: {risk} risk", summary, ""]
    if matches:
        details.append("Flagged phrases:")
        for m in matches:
            details.append(f'  - "{m["phrase"]}"')
            for src in m["sources"]:
                details.append(f"    Source: {src}")

    return {"content": [{"type": "text", "text": "\n".join(details)}]}


def create_tools_server():
    """Create the MCP server with all custom tools."""
    return create_sdk_mcp_server(
        name="content-tools",
        tools=[web_search, generate_image, check_plagiarism],
    )
