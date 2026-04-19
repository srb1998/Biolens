from __future__ import annotations

import re


STOPWORDS = {
    "and",
    "in",
    "of",
    "for",
    "with",
    "the",
    "to",
    "on",
    "by",
    "from",
}


def build_query_variants(query: str) -> list[str]:
    normalized = " ".join(query.split())
    variants: list[str] = [normalized]

    keywords = extract_keywords(normalized)
    if keywords:
        variants.append(" ".join(keywords[:6]))

    target_tokens = [token for token in keywords if _is_target_token(token)]
    disease_tokens = [token for token in keywords if token not in target_tokens]

    if target_tokens and disease_tokens:
        variants.append(" ".join(target_tokens[:3] + disease_tokens[:4]))
        variants.append(" ".join(disease_tokens[:4] + target_tokens[:3]))

    if target_tokens:
        variants.append(" ".join(target_tokens[:3]))

    if disease_tokens:
        variants.append(" ".join(disease_tokens[:4]))

    return dedupe_preserve_order(variant for variant in variants if variant)


def extract_keywords(query: str) -> list[str]:
    tokens = re.findall(r"[A-Za-z0-9\\-]+", query)
    keywords: list[str] = []
    for token in tokens:
        lowered = token.lower()
        if lowered in STOPWORDS:
            continue
        if len(lowered) <= 2 and not any(char.isdigit() for char in lowered):
            continue
        keywords.append(token)
    return keywords


def dedupe_preserve_order(values) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        marker = value.lower()
        if marker in seen:
            continue
        seen.add(marker)
        ordered.append(value)
    return ordered


def _is_target_token(token: str) -> bool:
    lowered = token.lower()
    return any(char.isdigit() for char in lowered) or lowered.endswith("ib") or token.isupper()
