"""Image generation tool using Google Gemini."""

import os
from pathlib import Path
from typing import Any

from claude_agent_sdk import tool
from google import genai
from google.genai import types

from src.tools._client import missing_key_error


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
                "description": "File path to save the image (e.g., content/blogs/my-post/hero.png)",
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
        return missing_key_error("GOOGLE_API_KEY")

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
