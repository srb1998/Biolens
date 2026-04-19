from __future__ import annotations

import base64
from typing import Any

import httpx

from backend.config import get_settings
from backend.models import FetchResult, PatentSearchResult


PATENTSVIEW_URL = "https://search.patentsview.org/api/v1/patent/"
EPO_TOKEN_URL = "https://ops.epo.org/3.2/auth/accesstoken"
EPO_SEARCH_URL = "https://ops.epo.org/3.2/rest-services/published-data/search"


async def fetch_patentsview(query: str) -> FetchResult:
    _ = query
    return FetchResult(
        source="patentsview",
        status="error",
        message=(
            "PatentsView migrated to the USPTO Open Data Portal on March 20, 2026. "
            "BioLens needs a USPTO Open Data Portal API key and migration to the newer USPTO patent search APIs."
        ),
        data=[],
    )


async def fetch_epo_ops(query: str) -> FetchResult:
    settings = get_settings()
    if not settings.epo_client_key or not settings.epo_client_secret:
        return FetchResult(
            source="epo_ops",
            status="error",
            message="EPO OPS credentials missing.",
            data=[],
        )

    try:
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
            token = await _get_epo_token(
                client=client,
                client_key=settings.epo_client_key,
                client_secret=settings.epo_client_secret,
            )
            response = await client.get(
                EPO_SEARCH_URL,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/json, application/xml;q=0.9, text/xml;q=0.8",
                },
                params={"q": f'txt="{query}"', "Range": f"1-{settings.patents_limit}"},
            )
            response.raise_for_status()
            return FetchResult(
                source="epo_ops",
                status="ok",
                data=_build_epo_payload(response),
            )
    except Exception as exc:
        return FetchResult(
            source="epo_ops",
            status="error",
            message=f"EPO OPS fetch failed: {exc}",
            data=[],
        )


async def fetch_all_patents(query: str) -> PatentSearchResult:
    patentsview = await fetch_patentsview(query)
    epo_ops = await fetch_epo_ops(query)
    warnings = [
        result.message
        for result in (patentsview, epo_ops)
        if result.status == "error" and result.message
    ]
    return PatentSearchResult(
        patentsview=patentsview,
        epo_ops=epo_ops,
        warnings=warnings,
    )


async def _get_epo_token(
    client: httpx.AsyncClient,
    client_key: str,
    client_secret: str,
) -> str:
    credentials = base64.b64encode(f"{client_key}:{client_secret}".encode("utf-8")).decode(
        "utf-8"
    )
    response = await client.post(
        EPO_TOKEN_URL,
        headers={
            "Authorization": f"Basic {credentials}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        content="grant_type=client_credentials",
    )
    response.raise_for_status()
    payload = response.json()
    return payload["access_token"]


def _build_epo_payload(response: httpx.Response) -> dict[str, Any]:
    content_type = response.headers.get("content-type", "")
    if "json" in content_type:
        return response.json()
    return {
        "content_type": content_type,
        "raw_preview": response.text[:4000],
    }
