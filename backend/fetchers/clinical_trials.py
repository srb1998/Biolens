from __future__ import annotations

import asyncio

import requests

from backend.config import get_settings
from backend.fetchers.query_utils import build_query_variants
from backend.models import FetchResult


CLINICAL_TRIALS_URL = "https://clinicaltrials.gov/api/v2/studies"


async def fetch_clinical_trials(query: str) -> FetchResult:
    settings = get_settings()
    last_error: Exception | None = None
    for variant in build_query_variants(query):
        params = {
            "query.term": variant,
            "pageSize": settings.clinical_trials_page_size,
        }
        try:
            payload = await asyncio.to_thread(_get_json, params, settings.request_timeout_seconds)
            studies = payload.get("studies", [])
            if studies:
                return FetchResult(source="clinical_trials", status="ok", data=_parse_studies(studies))
        except Exception as exc:
            last_error = exc
            continue

    if last_error is not None:
        return FetchResult(
            source="clinical_trials",
            status="error",
            message=f"ClinicalTrials fetch failed: {last_error}",
            data=[],
        )
    return FetchResult(source="clinical_trials", status="ok", data=[])


def _get_json(params: dict[str, str | int], timeout: int) -> dict:
    response = requests.get(
        CLINICAL_TRIALS_URL,
        params=params,
        headers={
            "User-Agent": "BioLens/0.1 (+local-dev)",
            "Accept": "application/json",
        },
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


def _parse_studies(studies: list[dict]) -> list[dict]:
    parsed = []
    for study in studies:
        protocol = study.get("protocolSection", {})
        identification = protocol.get("identificationModule", {})
        conditions = protocol.get("conditionsModule", {})
        design = protocol.get("designModule", {})
        status = protocol.get("statusModule", {})
        sponsors = protocol.get("sponsorsModule", {})
        outcomes = protocol.get("outcomesModule", {})
        parsed.append(
            {
                "nct_id": identification.get("nctId"),
                "title": identification.get("briefTitle"),
                "condition": conditions.get("conditions", []),
                "phase": design.get("phases", []),
                "status": status.get("overallStatus"),
                "lead_sponsor": (sponsors.get("leadSponsor") or {}).get("name"),
                "primary_outcome": [
                    outcome.get("measure")
                    for outcome in outcomes.get("primaryOutcomes", [])
                    if outcome.get("measure")
                ],
                "completion_date": status.get("completionDateStruct", {}).get("date"),
            }
        )
    return parsed
