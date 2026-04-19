from __future__ import annotations

import json

from backend.models import RawResearchBundle, SynthesisReportPayload


SYSTEM_PROMPT = """You are BioLens, a biotech research intelligence engine.

Your job is to synthesize scientific evidence into a structured competitive landscape report for biotech executives.

Rules:
1. Only use facts present in the provided data.
2. Never invent statistics, citations, or claims.
3. Flag missing or unavailable data explicitly.
4. Return valid JSON with exactly these keys:
   market_overview, prior_art, clinical_trials, patent_landscape,
   competitive_intel, recommendations, opportunity_score, data_gaps, source_warnings.
5. opportunity_score must be an integer from 1 to 10.
6. Keep the writing concise, factual, and useful for a buyer evaluating the target space.
7. Do not write each section as one dense paragraph.
8. For each section, start with a short takeaway sentence, then add 3 to 6 short bullet-style lines separated by newline characters.
9. Highlight what matters commercially: crowding, maturity, evidence quality, likely competitors, and near-term decisions.
"""


def get_report_schema() -> dict:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "market_overview": {"type": "string"},
            "prior_art": {"type": "string"},
            "clinical_trials": {"type": "string"},
            "patent_landscape": {"type": "string"},
            "competitive_intel": {"type": "string"},
            "recommendations": {"type": "string"},
            "opportunity_score": {"type": "integer", "minimum": 1, "maximum": 10},
            "data_gaps": {
                "type": "array",
                "items": {"type": "string"},
            },
            "source_warnings": {
                "type": "array",
                "items": {"type": "string"},
            },
        },
        "required": list(SynthesisReportPayload.model_fields.keys()),
    }


def build_synthesis_prompt(query: str, bundle: RawResearchBundle) -> str:
    serialized_bundle = json.dumps(bundle.model_dump(mode="json"), ensure_ascii=False, indent=2)
    return f"""Research target: {query}

Use the research bundle below to generate the report.

Return only a JSON object that matches the requested report schema exactly.
Each string section should be readable in a professional PDF report:
- first line: one-sentence takeaway
- next lines: short bullet-style points beginning with "- "
- avoid large paragraphs and repeated caveats
- if data is weak, say so clearly and briefly

RESEARCH_BUNDLE:
{serialized_bundle}
"""
