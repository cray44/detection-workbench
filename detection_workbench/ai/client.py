from typing import Optional

import anthropic

from ..config import WorkbenchConfig


def call(
    cfg: WorkbenchConfig,
    system: str,
    user: str,
    max_tokens: int = 2048,
) -> str:
    """Call the Anthropic API with prompt caching on the system prompt.

    The system prompt is sent as a cache_control=ephemeral block — it stays
    in the prompt cache for 5 minutes, covering back-to-back calls within
    a session (hypothesis then critique, or repeated critiques).
    """
    if not cfg.api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY not set — export it before running AI commands"
        )

    client = anthropic.Anthropic(api_key=cfg.api_key)

    message = client.messages.create(
        model=cfg.model,
        max_tokens=max_tokens,
        system=[
            {
                "type": "text",
                "text": system,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": user}],
    )

    return message.content[0].text
