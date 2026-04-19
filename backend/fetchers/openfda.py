from __future__ import annotations

import httpx

from backend.config import get_settings
from backend.fetchers.query_utils import build_query_variants, extract_keywords
from backend.models import FetchResult


OPENFDA_URL = "https://api.fda.gov/drug/drugsfda.json"


async def fetch_openfda(query: str) -> FetchResult:
    settings = get_settings()
    try:
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
            for search_query in _build_openfda_queries(query):
                response = await client.get(
                    OPENFDA_URL,
                    params={"search": search_query, "limit": settings.openfda_limit},
                )
                if response.status_code == 404:
                    continue
                response.raise_for_status()
                payload = response.json()
                parsed = _parse_applications(payload.get("results", []), query)
                if parsed:
                    return FetchResult(source="openfda", status="ok", data=parsed)
        return FetchResult(source="openfda", status="ok", data=[])
    except Exception as exc:
        return FetchResult(
            source="openfda",
            status="error",
            message=f"OpenFDA fetch failed: {exc}",
            data=[],
        )


def _build_openfda_queries(query: str) -> list[str]:
    searches: list[str] = []
    for variant in build_query_variants(query):
        quoted = variant.replace('"', "")
        searches.append(f'products.brand_name:"{quoted}"')
        searches.append(f'products.active_ingredients.name:"{quoted}"')
    for token in extract_keywords(query):
        if len(token) >= 4:
            quoted = token.replace('"', "")
            searches.append(f'products.brand_name:"{quoted}"')
            searches.append(f'products.active_ingredients.name:"{quoted}"')
    return list(dict.fromkeys(searches))


def _parse_applications(applications: list[dict], query: str) -> list[dict]:
    query_terms = [term.lower() for term in extract_keywords(query) if len(term) >= 4]
    parsed = []
    for application in applications:
        relevant_products = []
        for product in application.get("products", []):
            haystack = [product.get("brand_name", "")]
            for ingredient in product.get("active_ingredients", []):
                haystack.append(ingredient.get("name", ""))
            joined = " ".join(haystack).lower()
            matched_terms = [term for term in query_terms if term in joined]
            if len(matched_terms) >= 2 or any(len(term) >= 6 for term in matched_terms):
                relevant_products.append(product)
        if not relevant_products:
            continue
        parsed.append(
            {
                "application_number": application.get("application_number"),
                "sponsor_name": application.get("sponsor_name"),
                "products": relevant_products,
                "submissions": application.get("submissions", [])[:5],
            }
        )
    return parsed
