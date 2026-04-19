from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


def _int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"Environment variable {name} must be an integer.") from exc


@dataclass(frozen=True)
class Settings:
    environment: str
    request_timeout_seconds: int
    llm_timeout_seconds: int
    pubmed_max_results: int
    clinical_trials_page_size: int
    openfda_limit: int
    europe_pmc_page_size: int
    patents_limit: int
    llm_provider: str
    llm_model: str
    anthropic_api_key: str | None
    anthropic_base_url: str
    openai_api_key: str | None
    openai_base_url: str
    minimax_api_key: str | None
    minimax_base_url: str
    uspto_api_key: str | None
    ncbi_api_key: str | None
    epo_client_key: str | None
    epo_client_secret: str | None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        environment=os.getenv("ENVIRONMENT", "development"),
        request_timeout_seconds=_int_env("REQUEST_TIMEOUT_SECONDS", 20),
        llm_timeout_seconds=_int_env("LLM_TIMEOUT_SECONDS", 90),
        pubmed_max_results=_int_env("PUBMED_MAX_RESULTS", 15),
        clinical_trials_page_size=_int_env("CLINICAL_TRIALS_PAGE_SIZE", 15),
        openfda_limit=_int_env("OPENFDA_LIMIT", 10),
        europe_pmc_page_size=_int_env("EUROPE_PMC_PAGE_SIZE", 10),
        patents_limit=_int_env("PATENTS_LIMIT", 10),
        llm_provider=os.getenv("LLM_PROVIDER", "anthropic"),
        llm_model=os.getenv("LLM_MODEL", "claude-sonnet-4-6"),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
        anthropic_base_url=os.getenv("ANTHROPIC_BASE_URL", "https://api.anthropic.com"),
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        openai_base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        minimax_api_key=os.getenv("MINIMAX_API_KEY"),
        minimax_base_url=os.getenv("MINIMAX_BASE_URL", "https://api.minimax.io/anthropic"),
        uspto_api_key=os.getenv("USPTO_API_KEY"),
        ncbi_api_key=os.getenv("NCBI_API_KEY"),
        epo_client_key=os.getenv("EPO_CLIENT_KEY"),
        epo_client_secret=os.getenv("EPO_CLIENT_SECRET"),
    )
