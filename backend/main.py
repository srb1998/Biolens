from __future__ import annotations

import asyncio

from fastapi import FastAPI, HTTPException

from backend.config import get_settings
from backend.fetchers.clinical_trials import fetch_clinical_trials
from backend.fetchers.europe_pmc import fetch_europe_pmc
from backend.fetchers.openfda import fetch_openfda
from backend.fetchers.patents import fetch_all_patents
from backend.fetchers.pubmed import fetch_pubmed
from backend.models import RawResearchBundle, ReportRequest, ReportResponse
from backend.synthesis.service import SynthesisService


app = FastAPI(title="BioLens API", version="0.1.0")


@app.get("/health")
async def healthcheck() -> dict[str, str]:
    settings = get_settings()
    return {
        "status": "ok",
        "environment": settings.environment,
        "llm_provider": settings.llm_provider,
    }


@app.post("/api/reports/generate", response_model=ReportResponse)
async def generate_report(request: ReportRequest) -> ReportResponse:
    pubmed_task = fetch_pubmed(request.query)
    clinical_trials_task = fetch_clinical_trials(request.query)
    patents_task = fetch_all_patents(request.query)
    openfda_task = fetch_openfda(request.query) if request.include_openfda else None
    europe_pmc_task = fetch_europe_pmc(request.query) if request.include_europe_pmc else None

    results = await asyncio.gather(
        pubmed_task,
        clinical_trials_task,
        patents_task,
        *(task for task in [openfda_task, europe_pmc_task] if task is not None),
    )

    pubmed = results[0]
    clinical_trials = results[1]
    patents = results[2]
    cursor = 3
    openfda = results[cursor] if openfda_task is not None else None
    if openfda_task is not None:
        cursor += 1
    europe_pmc = results[cursor] if europe_pmc_task is not None else None

    bundle = RawResearchBundle(
        pubmed=pubmed,
        clinical_trials=clinical_trials,
        patents=patents,
        openfda=openfda,
        europe_pmc=europe_pmc,
    )

    if request.skip_synthesis:
        return ReportResponse(
            query=request.query,
            status="fetched",
            raw_data=bundle,
        )

    settings = get_settings()
    try:
        report = await SynthesisService(settings).generate_report(request.query, bundle)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Synthesis failed: {exc}") from exc

    return ReportResponse(
        query=request.query,
        status="completed",
        raw_data=bundle,
        report=report,
    )
