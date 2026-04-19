from __future__ import annotations

import asyncio

import requests

from backend.config import get_settings
from backend.fetchers.query_utils import build_query_variants
from backend.models import FetchResult


EUROPE_PMC_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"


async def fetch_europe_pmc(query: str) -> FetchResult:
    settings = get_settings()
    try:
        for variant in build_query_variants(query):
            payload = await asyncio.to_thread(_get_json, variant, settings)
            results = payload.get("resultList", {}).get("result", [])
            if results:
                return FetchResult(source="europe_pmc", status="ok", data=_parse_results(results))
        return FetchResult(source="europe_pmc", status="ok", data=[])
    except Exception as exc:
        return FetchResult(
            source="europe_pmc",
            status="error",
            message=f"Europe PMC fetch failed: {exc}",
            data=[],
        )


def _get_json(query: str, settings) -> dict:
    response = requests.get(
        EUROPE_PMC_URL,
        params={
            "query": query,
            "format": "json",
            "pageSize": settings.europe_pmc_page_size,
            "resultType": "core",
        },
        headers={"User-Agent": "BioLens/0.1 (+local-dev)"},
        timeout=settings.request_timeout_seconds,
    )
    response.raise_for_status()
    return response.json()


def _parse_results(results: list[dict]) -> list[dict]:
    parsed = []
    for record in results:
        parsed.append(
            {
                "id": record.get("id"),
                "source": record.get("source"),
                "title": record.get("title"),
                "author_string": record.get("authorString"),
                "journal": record.get("journalTitle"),
                "pub_year": record.get("pubYear"),
                "abstract": record.get("abstractText"),
                "url": record.get("fullTextUrlList", {}).get("fullTextUrl", []),
            }
        )
    return parsed
