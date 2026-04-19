# BioLens

BioLens is an AI-powered biotech research assistant for generating competitive landscape reports from live scientific and clinical data.

The current backend fetches evidence from:
- PubMed E-utilities
- ClinicalTrials.gov v2
- OpenFDA
- Europe PMC
- Patent sources with graceful fallback

It then sends the merged research bundle to a configurable LLM provider and produces a structured report plus PDF output.

## Current Status

Implemented:
- FastAPI backend with `/health` and `/api/reports/generate`
- Async research bundle assembly
- Multi-provider synthesis layer
  - MiniMax M2.7
  - OpenAI
  - Anthropic
- PDF report generation
- Sample report script

Working data sources:
- PubMed
- ClinicalTrials.gov v2
- OpenFDA
- Europe PMC

Still pending / partial:
- Patent landscape migration
  - PatentsView legacy access is no longer usable
  - USPTO Open Data Portal migration is needed for current US patent access
  - EPO OPS credentials are needed for EU / PCT / global patent coverage

## Project Structure

```text
biolens/
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── models.py
│   ├── fetchers/
│   ├── synthesis/
│   └── reports/
├── scripts/
│   └── generate_sample_reports.py
├── frontend/
├── tests/
└── generated_reports/
```

## Tech Stack

- Python
- FastAPI
- Requests / HTTPX
- Pydantic
- ReportLab
- MiniMax / OpenAI / Anthropic

## Environment Variables

Create a root `.env` file in `E:\biolens\.env`.

Common:

```env
ENVIRONMENT=development
REQUEST_TIMEOUT_SECONDS=20
LLM_TIMEOUT_SECONDS=90

LLM_PROVIDER=minimax
LLM_MODEL=MiniMax-M2.7
```

LLM providers:

```env
MINIMAX_API_KEY=
MINIMAX_BASE_URL=https://api.minimax.io/anthropic

OPENAI_API_KEY=
OPENAI_BASE_URL=https://api.openai.com/v1

ANTHROPIC_API_KEY=
ANTHROPIC_BASE_URL=https://api.anthropic.com
```

Research APIs:

```env
NCBI_API_KEY=
USPTO_API_KEY=
EPO_CLIENT_KEY=
EPO_CLIENT_SECRET=

PUBMED_MAX_RESULTS=15
CLINICAL_TRIALS_PAGE_SIZE=15
OPENFDA_LIMIT=10
EUROPE_PMC_PAGE_SIZE=10
PATENTS_LIMIT=10
```

## Local Setup

Install dependencies:

```powershell
python -m pip install -r backend\requirements.txt
```

Run the API:

```powershell
$env:PYTHONPATH="E:\biolens"
uvicorn backend.main:app --reload
```

API docs:

- `http://127.0.0.1:8000/docs`

## Generate Sample Reports

```powershell
$env:PYTHONPATH="E:\biolens"
python scripts\generate_sample_reports.py
```

Current sample targets:
- `KRAS G12C inhibitors in non-small cell lung cancer`
- `FLT3 inhibitors in acute myeloid leukemia`

## Example Request

```json
{
  "query": "KRAS G12C inhibitors in non-small cell lung cancer",
  "include_openfda": true,
  "include_europe_pmc": true,
  "skip_synthesis": false
}
```

## Roadmap

- Migrate patent fetching to current USPTO ODP APIs
- Add EPO OPS integration for global/PCT patent coverage
- Improve report grounding and section formatting further
- Add Streamlit MVP frontend
- Add persistence, auth, and report history

## Notes

- `.gitignore` currently excludes the root `.env`, generated PDFs, caches, and the local blueprint PDF.
- The project currently expects environment variables to live in the root `.env` file.
- If you want to publish sample PDFs or the blueprint intentionally, remove those lines from `.gitignore` before pushing.
