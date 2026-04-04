"""Plagiarism checking tool using Tavily API."""

import re
from typing import Any

from claude_agent_sdk import tool

from src.tools._client import get_tavily_client, missing_key_error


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
    client = get_tavily_client()
    if not client:
        return missing_key_error("TAVILY_API_KEY")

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
    matches = []

    for phrase in phrases_to_check:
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
