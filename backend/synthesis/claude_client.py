from __future__ import annotations

import httpx

from backend.config import Settings
from backend.models import RawResearchBundle, StructuredReport
from backend.synthesis.parsing import parse_synthesis_payload
from backend.synthesis.prompt import SYSTEM_PROMPT, build_synthesis_prompt


class AnthropicSynthesisClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def generate_report(self, query: str, bundle: RawResearchBundle) -> StructuredReport:
        if not self.settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is not configured.")

        payload = {
            "model": self.settings.llm_model,
            "max_tokens": 2200,
            "system": SYSTEM_PROMPT,
            "messages": [
                {
                    "role": "user",
                    "content": build_synthesis_prompt(query, bundle),
                }
            ],
        }

        async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
            response = await client.post(
                f"{self.settings.anthropic_base_url.rstrip('/')}/v1/messages",
                headers={
                    "x-api-key": self.settings.anthropic_api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        content_blocks = data.get("content", [])
        text = "\n".join(block.get("text", "") for block in content_blocks if block.get("type") == "text")
        parsed = parse_synthesis_payload(text)
        return StructuredReport(query=query, **parsed.model_dump())
