from __future__ import annotations

import xml.etree.ElementTree as ET

import httpx

from backend.config import get_settings
from backend.models import FetchResult


SEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
FETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


async def fetch_pubmed(query: str) -> FetchResult:
    settings = get_settings()
    params = {
        "db": "pubmed",
        "term": query,
        "retmode": "json",
        "retmax": settings.pubmed_max_results,
        "sort": "relevance",
    }
    if settings.ncbi_api_key:
        params["api_key"] = settings.ncbi_api_key

    try:
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
            search_response = await client.get(SEARCH_URL, params=params)
            search_response.raise_for_status()
            search_payload = search_response.json()
            id_list = search_payload.get("esearchresult", {}).get("idlist", [])
            if not id_list:
                return FetchResult(source="pubmed", status="ok", data=[])

            fetch_params = {
                "db": "pubmed",
                "id": ",".join(id_list),
                "retmode": "xml",
                "rettype": "abstract",
            }
            if settings.ncbi_api_key:
                fetch_params["api_key"] = settings.ncbi_api_key

            fetch_response = await client.get(FETCH_URL, params=fetch_params)
            fetch_response.raise_for_status()

        root = ET.fromstring(fetch_response.text)
        articles: list[dict[str, str | None]] = []
        for article in root.findall(".//PubmedArticle"):
            pmid = article.findtext(".//PMID")
            title = article.findtext(".//ArticleTitle")
            abstract_parts = [
                node.text.strip()
                for node in article.findall(".//Abstract/AbstractText")
                if node.text
            ]
            journal = article.findtext(".//Journal/Title")
            articles.append(
                {
                    "pmid": pmid,
                    "title": title,
                    "journal": journal,
                    "abstract": " ".join(abstract_parts),
                    "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else None,
                }
            )

        return FetchResult(source="pubmed", status="ok", data=articles)
    except Exception as exc:
        return FetchResult(
            source="pubmed",
            status="error",
            message=f"PubMed fetch failed: {exc}",
            data=[],
        )
