from __future__ import annotations

import json

from backend.models import SynthesisReportPayload


def parse_synthesis_payload(text: str) -> SynthesisReportPayload:
    raw = _load_json(text)
    for key in [
        "market_overview",
        "prior_art",
        "clinical_trials",
        "patent_landscape",
        "competitive_intel",
        "recommendations",
    ]:
        raw[key] = _normalize_text(raw.get(key))
    raw["data_gaps"] = _normalize_list(raw.get("data_gaps"))
    raw["source_warnings"] = _normalize_list(raw.get("source_warnings"))
    return SynthesisReportPayload.model_validate(raw)


def _load_json(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()
    return json.loads(cleaned)


def _normalize_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        text = _clean_text(value)
        if not text:
            return []
        parts = []
        for line in text.splitlines():
            cleaned = line.strip().lstrip("-*•").strip()
            if cleaned:
                parts.append(cleaned)
        return parts or [text]
    return [str(value).strip()]


def _normalize_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return _clean_text(value)
    if isinstance(value, list):
        lines = []
        for item in value:
            normalized = _normalize_text(item)
            if normalized:
                lines.append(f"- {normalized}")
        return _clean_text("\n".join(lines))
    if isinstance(value, dict):
        lines = []
        for key, item in value.items():
            label = str(key).replace("_", " ").strip().title()
            normalized = _normalize_text(item)
            if normalized:
                if "\n" in normalized:
                    lines.append(f"{label}:\n{normalized}")
                else:
                    lines.append(f"{label}: {normalized}")
        return _clean_text("\n".join(lines))
    return _clean_text(str(value).strip())


def _clean_text(value: str) -> str:
    text = value.replace("\r\n", "\n").replace("\r", "\n").strip()
    return text.replace("â€¢", "- ")
