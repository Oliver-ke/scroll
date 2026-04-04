"""Web search tool using Tavily API."""

from typing import Any

from claude_agent_sdk import tool

from src.tools._client import get_tavily_client, missing_key_error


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
    client = get_tavily_client()
    if not client:
        return missing_key_error("TAVILY_API_KEY")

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
