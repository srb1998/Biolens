from __future__ import annotations

import asyncio
import re
from pathlib import Path

from backend.config import get_settings
from backend.fetchers.clinical_trials import fetch_clinical_trials
from backend.fetchers.europe_pmc import fetch_europe_pmc
from backend.fetchers.openfda import fetch_openfda
from backend.fetchers.patents import fetch_all_patents
from backend.fetchers.pubmed import fetch_pubmed
from backend.models import RawResearchBundle, ReportResponse
from backend.reports.renderer import render_report_pdf
from backend.synthesis.service import SynthesisService


OUTPUT_DIR = Path(__file__).resolve().parent.parent / "generated_reports"
TARGETS = [
    "KRAS G12C inhibitors in non-small cell lung cancer",
    "FLT3 inhibitors in acute myeloid leukemia",
]


async def build_report(query: str) -> Path:
    results = await asyncio.gather(
        fetch_pubmed(query),
        fetch_clinical_trials(query),
        fetch_all_patents(query),
        fetch_openfda(query),
        fetch_europe_pmc(query),
    )
    bundle = RawResearchBundle(
        pubmed=results[0],
        clinical_trials=results[1],
        patents=results[2],
        openfda=results[3],
        europe_pmc=results[4],
    )
    report = await SynthesisService(get_settings()).generate_report(query, bundle)
    response = ReportResponse(
        query=query,
        status="completed",
        raw_data=bundle,
        report=report,
    )
    output_path = OUTPUT_DIR / f"{slugify(query)}.pdf"
    render_report_pdf(response, output_path)
    return output_path


async def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for target in TARGETS:
        path = await build_report(target)
        print(path)


def slugify(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-")


if __name__ == "__main__":
    asyncio.run(main())
