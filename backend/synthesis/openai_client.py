from __future__ import annotations

import httpx

from backend.config import Settings
from backend.models import RawResearchBundle, StructuredReport
from backend.synthesis.parsing import parse_synthesis_payload
from backend.synthesis.prompt import SYSTEM_PROMPT, build_synthesis_prompt, get_report_schema


class OpenAISynthesisClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def generate_report(self, query: str, bundle: RawResearchBundle) -> StructuredReport:
        if not self.settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not configured.")

        payload = {
            "model": self.settings.llm_model,
            "instructions": SYSTEM_PROMPT,
            "input": build_synthesis_prompt(query, bundle),
            "store": False,
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "biolens_report",
                    "strict": True,
                    "schema": get_report_schema(),
                }
            },
        }

        async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
            response = await client.post(
                f"{self.settings.openai_base_url.rstrip('/')}/responses",
                headers={
                    "Authorization": f"Bearer {self.settings.openai_api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        refusal = data.get("refusal")
        if refusal:
            raise ValueError(f"OpenAI refused the request: {refusal}")

        text = _extract_output_text(data)
        parsed = parse_synthesis_payload(text)
        return StructuredReport(query=query, **parsed.model_dump())


def _extract_output_text(data: dict) -> str:
    for item in data.get("output", []):
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if content.get("type") == "output_text" and content.get("text"):
                return content["text"]
    raise ValueError("OpenAI response did not include output_text content.")
