from __future__ import annotations

import math
from typing import Any

import requests

from ..config import get_settings


POSITIVE_TERMS = {
    "beats",
    "beat",
    "growth",
    "upgrade",
    "profit",
    "surge",
    "record",
    "strong",
    "buy",
    "expands",
    "approval",
    "outperform",
}

NEGATIVE_TERMS = {
    "miss",
    "downgrade",
    "loss",
    "fall",
    "falls",
    "probe",
    "lawsuit",
    "weak",
    "sell",
    "risk",
    "cuts",
    "warning",
    "decline",
}


def _classify(text: str) -> str:
    lower = text.lower()
    positive = sum(term in lower for term in POSITIVE_TERMS)
    negative = sum(term in lower for term in NEGATIVE_TERMS)
    if positive > negative:
        return "positive"
    if negative > positive:
        return "negative"
    return "neutral"


def fetch_news_sentiment(query: str, symbol: str | None) -> dict[str, Any]:
    settings = get_settings()
    search_term = symbol or query
    articles: list[dict[str, str]] = []
    data_quality: list[str] = []

    if settings.news_api_key:
        try:
            response = requests.get(
                "https://newsapi.org/v2/everything",
                params={
                    "q": search_term,
                    "language": "en",
                    "sortBy": "publishedAt",
                    "pageSize": 12,
                    "apiKey": settings.news_api_key,
                },
                timeout=8,
            )
            if response.status_code == 429:
                data_quality.append("NewsAPI rate limit reached; sentiment uses cached or heuristic defaults.")
            response.raise_for_status()
            for item in response.json().get("articles", []):
                articles.append(
                    {
                        "title": item.get("title") or "Untitled market update",
                        "source": (item.get("source") or {}).get("name") or "NewsAPI",
                        "url": item.get("url") or "",
                        "published_at": item.get("publishedAt") or "",
                        "description": item.get("description") or "",
                    }
                )
        except Exception as exc:  # External provider failures should not break analysis.
            data_quality.append(f"News fetch unavailable: {exc.__class__.__name__}.")
    else:
        data_quality.append("NEWS_API_KEY missing; news sentiment uses neutral heuristic defaults.")

    if not articles:
        articles = [
            {
                "title": f"{search_term} market coverage is limited in the configured news feed",
                "source": "StockSense heuristic",
                "url": "",
                "published_at": "",
                "description": "Add NEWS_API_KEY for live headlines and stronger sentiment analysis.",
            }
        ]

    counts = {"positive": 0, "neutral": 0, "negative": 0}
    for article in articles:
        sentiment = _classify(f"{article['title']} {article['description']}")
        counts[sentiment] += 1
        article["sentiment"] = sentiment

    total = max(1, sum(counts.values()))
    percentages = {
        "positive": round((counts["positive"] / total) * 100, 1),
        "neutral": round((counts["neutral"] / total) * 100, 1),
        "negative": round((counts["negative"] / total) * 100, 1),
    }
    net_score = percentages["positive"] - percentages["negative"]

    if math.isclose(percentages["neutral"], 100.0):
        summary = "Recent configured news coverage is sparse or balanced."
    elif net_score >= 20:
        summary = "Recent news skews constructive."
    elif net_score <= -20:
        summary = "Recent news skews cautious."
    else:
        summary = "Recent news is mixed."

    return {
        "positive": percentages["positive"],
        "neutral": percentages["neutral"],
        "negative": percentages["negative"],
        "summary": summary,
        "articles": articles[:8],
        "data_quality": data_quality,
    }

