from __future__ import annotations

import httpx

from backend.config import Settings
from backend.models import RawResearchBundle, StructuredReport
from backend.synthesis.parsing import parse_synthesis_payload
from backend.synthesis.prompt import SYSTEM_PROMPT, build_synthesis_prompt


class MiniMaxSynthesisClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def generate_report(self, query: str, bundle: RawResearchBundle) -> StructuredReport:
        if not self.settings.minimax_api_key:
            raise ValueError("MINIMAX_API_KEY is not configured.")

        prompt = build_synthesis_prompt(query, bundle)
        last_error: Exception | None = None

        for attempt in range(2):
            text = await self._request_text(prompt)
            try:
                parsed = parse_synthesis_payload(text)
                return StructuredReport(query=query, **parsed.model_dump())
            except Exception as exc:
                last_error = exc
                try:
                    repaired_text = await self._repair_text(text)
                    parsed = parse_synthesis_payload(repaired_text)
                    return StructuredReport(query=query, **parsed.model_dump())
                except Exception:
                    pass
                prompt = (
                    build_synthesis_prompt(query, bundle)
                    + "\n\nIMPORTANT: Your previous reply was invalid JSON. "
                    + "Return strict valid JSON only. Do not wrap it in markdown fences."
                )

        raise ValueError(f"MiniMax returned invalid structured output: {last_error}")

    async def _request_text(self, prompt: str) -> str:
        payload = {
            "model": self.settings.llm_model,
            "max_tokens": 2200,
            "system": SYSTEM_PROMPT,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt,
                        }
                    ],
                }
            ],
        }

        async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
            response = await client.post(
                f"{self.settings.minimax_base_url.rstrip('/')}/v1/messages",
                headers={
                    "x-api-key": self.settings.minimax_api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        content_blocks = data.get("content", [])
        return "\n".join(block.get("text", "") for block in content_blocks if block.get("type") == "text")

    async def _repair_text(self, broken_text: str) -> str:
        repair_prompt = (
            "The following content was intended to be a JSON object for a biotech report but is malformed. "
            "Repair it into strict valid JSON only. Preserve the meaning, keep it concise, and ensure the keys are: "
            "market_overview, prior_art, clinical_trials, patent_landscape, competitive_intel, recommendations, "
            "opportunity_score, data_gaps, source_warnings.\n\n"
            f"MALFORMED_JSON:\n{broken_text}"
        )
        return await self._request_text(repair_prompt)
