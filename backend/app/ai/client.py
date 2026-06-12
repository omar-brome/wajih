"""Thin wrapper around the Anthropic SDK.

Every call streams (timeout protection) and enforces a JSON Schema via
structured outputs, so responses are guaranteed parseable — no regex rescue.

When no ANTHROPIC_API_KEY is configured (or DEMO_MODE=true), calls are served
from canned schema-valid payloads in mock.py, streamed with realistic pacing —
the full app works without a key for demos and screenshots.
"""
import asyncio
import json
import logging
from collections.abc import AsyncIterator
from typing import Any

from anthropic import AsyncAnthropic

from app.ai.mock import mock_response
from app.config import settings

logger = logging.getLogger("wajih.ai")

DEMO_MODE = settings.demo_mode or not settings.anthropic_api_key

client: AsyncAnthropic | None = None
if DEMO_MODE:
    logger.warning(
        "Wajih is running in AI DEMO MODE (no ANTHROPIC_API_KEY): coaching responses are "
        "canned samples. Set ANTHROPIC_API_KEY for real coaching."
    )
else:
    client = AsyncAnthropic(api_key=settings.anthropic_api_key)

_DEMO_CHUNK_CHARS = 18
_DEMO_CHUNK_DELAY_S = 0.025  # ~700 chars/s: fast, but visibly streaming


def _request_kwargs(
    system: str, prompt: str, schema: dict, max_tokens: int, thinking: bool
) -> dict[str, Any]:
    kwargs: dict[str, Any] = {
        "model": settings.anthropic_model,
        "max_tokens": max_tokens,
        "system": system,
        "messages": [{"role": "user", "content": prompt}],
        "output_config": {"format": {"type": "json_schema", "schema": schema}},
    }
    if thinking:
        kwargs["thinking"] = {"type": "adaptive"}
    return kwargs


def _final_text(message: Any) -> str:
    return next(block.text for block in message.content if block.type == "text")


async def complete_json(
    *, system: str, prompt: str, schema: dict, max_tokens: int = 4096, thinking: bool = False
) -> dict:
    """One-shot structured call; streams under the hood, returns the parsed object."""
    if DEMO_MODE:
        await asyncio.sleep(1.2)  # plausible thinking pause for demos
        return mock_response(schema, prompt)
    async with client.messages.stream(
        **_request_kwargs(system, prompt, schema, max_tokens, thinking)
    ) as stream:
        message = await stream.get_final_message()
    return json.loads(_final_text(message))


async def stream_json(
    *, system: str, prompt: str, schema: dict, max_tokens: int = 4096
) -> AsyncIterator[tuple[str, Any]]:
    """Yields ("delta", text_chunk) as the JSON is generated, then ("complete", parsed_dict)."""
    if DEMO_MODE:
        payload = mock_response(schema, prompt)
        text = json.dumps(payload, ensure_ascii=False)
        await asyncio.sleep(0.6)
        for i in range(0, len(text), _DEMO_CHUNK_CHARS):
            yield "delta", text[i : i + _DEMO_CHUNK_CHARS]
            await asyncio.sleep(_DEMO_CHUNK_DELAY_S)
        yield "complete", payload
        return
    async with client.messages.stream(
        **_request_kwargs(system, prompt, schema, max_tokens, thinking=False)
    ) as stream:
        async for text in stream.text_stream:
            yield "delta", text
        message = await stream.get_final_message()
    yield "complete", json.loads(_final_text(message))
