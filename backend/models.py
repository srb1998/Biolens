from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class FetchResult(BaseModel):
    source: str
    status: Literal["ok", "error"]
    data: Any = Field(default_factory=list)
    message: str | None = None


class PatentSearchResult(BaseModel):
    patentsview: FetchResult
    epo_ops: FetchResult
    warnings: list[str] = Field(default_factory=list)


class ReportRequest(BaseModel):
    query: str = Field(min_length=3, max_length=200)
    include_openfda: bool = True
    include_europe_pmc: bool = True
    skip_synthesis: bool = False


class StructuredReport(BaseModel):
    query: str
    market_overview: str
    prior_art: str
    clinical_trials: str
    patent_landscape: str
    competitive_intel: str
    recommendations: str
    opportunity_score: int = Field(ge=1, le=10)
    data_gaps: list[str] = Field(default_factory=list)
    source_warnings: list[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SynthesisReportPayload(BaseModel):
    market_overview: str
    prior_art: str
    clinical_trials: str
    patent_landscape: str
    competitive_intel: str
    recommendations: str
    opportunity_score: int = Field(ge=1, le=10)
    data_gaps: list[str] = Field(default_factory=list)
    source_warnings: list[str] = Field(default_factory=list)


class RawResearchBundle(BaseModel):
    pubmed: FetchResult
    clinical_trials: FetchResult
    openfda: FetchResult | None = None
    europe_pmc: FetchResult | None = None
    patents: PatentSearchResult


class ReportResponse(BaseModel):
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    query: str
    status: Literal["fetched", "completed"]
    raw_data: RawResearchBundle
    report: StructuredReport | None = None
