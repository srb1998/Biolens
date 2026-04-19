from __future__ import annotations

from backend.config import Settings
from backend.models import RawResearchBundle, StructuredReport
from backend.synthesis.claude_client import AnthropicSynthesisClient
from backend.synthesis.minimax_client import MiniMaxSynthesisClient
from backend.synthesis.openai_client import OpenAISynthesisClient


class SynthesisService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def generate_report(self, query: str, bundle: RawResearchBundle) -> StructuredReport:
        provider = self.settings.llm_provider.lower()
        if provider == "anthropic":
            return await AnthropicSynthesisClient(self.settings).generate_report(query, bundle)
        if provider == "openai":
            return await OpenAISynthesisClient(self.settings).generate_report(query, bundle)
        if provider == "minimax":
            return await MiniMaxSynthesisClient(self.settings).generate_report(query, bundle)
        raise ValueError(f"Unsupported LLM provider: {self.settings.llm_provider}")
