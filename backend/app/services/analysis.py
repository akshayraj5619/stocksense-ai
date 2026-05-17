from __future__ import annotations

import hashlib
import json
import math
import time
from datetime import datetime, timezone
from typing import Any

from ..config import get_settings
from ..database import read_json, record_event, store_json
from .market_data import fetch_market_data
from .news import fetch_news_sentiment
from .openai_service import call_openai_analysis


RECOMMENDATIONS = ["STRONG BUY", "BUY", "HOLD", "WAIT", "REDUCE", "AVOID"]


def _cache_key(query: str) -> str:
    return hashlib.sha256(query.strip().lower().encode("utf-8")).hexdigest()


def _number(value: Any, default: float = 0) -> float:
    try:
        if value is None or (isinstance(value, float) and math.isnan(value)):
            return default
        if isinstance(value, str):
            cleaned = value.replace("%", "").strip()
            return float(cleaned)
        return float(value)
    except (TypeError, ValueError):
        return default


def _score_from_inputs(market: dict[str, Any], news: dict[str, Any]) -> float:
    overview = market["overview"]
    tech = market["technicals"]
    fundamentals = market["fundamentals"]

    score = 50.0
    one_year = _number(overview.get("one_year_percent"))
    one_day = _number(overview.get("one_day_percent"))
    rsi = _number(tech.get("rsi"), 50)
    pe = _number(fundamentals.get("pe"))
    roe = _number(fundamentals.get("roe"))
    risk = _number(overview.get("risk_score"), 55)
    sentiment_delta = _number(news.get("positive")) - _number(news.get("negative"))

    score += max(-14, min(14, one_year / 5))
    score += max(-4, min(4, one_day))
    score += max(-8, min(8, sentiment_delta / 5))
    score += 6 if tech.get("trend") == "Bullish" else -7 if tech.get("trend") == "Bearish" else 0
    score += 5 if 42 <= rsi <= 64 else -5 if rsi > 76 or rsi < 28 else 0
    score += 5 if roe >= 15 else 0
    score -= 4 if pe >= 60 else 0
    score -= max(0, (risk - 60) / 5)
    return round(max(0, min(100, score)), 1)


def _recommendation(score: float, risk: float) -> str:
    if score >= 82 and risk < 70:
        return "STRONG BUY"
    if score >= 68:
        return "BUY"
    if score >= 52:
        return "HOLD"
    if score >= 40:
        return "WAIT"
    if score >= 28:
        return "REDUCE"
    return "AVOID"


def _probabilities(score: float, risk: float) -> dict[str, float]:
    upside_bias = (score - 50) / 50
    risk_penalty = (risk - 45) / 100
    strong = max(4, 16 + upside_bias * 18 - risk_penalty * 7)
    moderate = max(8, 28 + upside_bias * 12 - risk_penalty * 5)
    sideways = max(12, 26 - abs(upside_bias) * 6)
    moderate_fall = max(7, 20 - upside_bias * 10 + risk_penalty * 10)
    major_fall = max(3, 10 - upside_bias * 8 + risk_penalty * 12)
    raw = [strong, moderate, sideways, moderate_fall, major_fall]
    total = sum(raw)
    labels = ["Strong Rise", "Moderate Rise", "Sideways", "Moderate Fall", "Major Fall"]
    return {label: round(value / total * 100, 1) for label, value in zip(labels, raw)}


def _normalize_probabilities(raw: Any, fallback: dict[str, float]) -> dict[str, float]:
    if not isinstance(raw, dict):
        return fallback

    aliases = {
        "strong_rise": "Strong Rise",
        "strong rise": "Strong Rise",
        "moderate_rise": "Moderate Rise",
        "moderate rise": "Moderate Rise",
        "sideways": "Sideways",
        "moderate_fall": "Moderate Fall",
        "moderate fall": "Moderate Fall",
        "major_fall": "Major Fall",
        "major fall": "Major Fall",
    }
    normalized = {label: 0.0 for label in fallback}
    for key, value in raw.items():
        label = aliases.get(str(key).strip().lower())
        if label:
            normalized[label] = max(0.0, _number(value))

    total = sum(normalized.values())
    if total <= 0:
        return fallback
    return {label: round(value / total * 100, 1) for label, value in normalized.items()}


def _entry_range(price: float | None, support: float | None) -> str:
    if not price:
        return "Wait for reliable price discovery"
    low_anchor = support if support and support < price else price * 0.94
    high_anchor = price * 0.99
    return f"{low_anchor:.2f} - {high_anchor:.2f}"


def _heuristic_ai(market: dict[str, Any], news: dict[str, Any], score: float, recommendation: str) -> dict[str, Any]:
    overview = market["overview"]
    tech = market["technicals"]
    risk = _number(overview.get("risk_score"), 55)
    probabilities = _probabilities(score, risk)
    price = overview.get("current_price")
    support = tech.get("support")

    if recommendation in {"STRONG BUY", "BUY"}:
        horizon = "12-36 months"
        sip = "Prefer staged accumulation; add lump sum only near support."
    elif recommendation in {"HOLD", "WAIT"}:
        horizon = "6-18 months"
        sip = "Use SIP or staggered entries until trend and valuation improve."
    else:
        horizon = "Review immediately"
        sip = "Avoid new lump sum; reduce exposure on rallies if already allocated."

    return {
        "recommendation": recommendation,
        "confidence": round(min(94, max(48, 52 + abs(score - 50) * 0.8 - max(0, risk - 65) * 0.25)), 1),
        "risk_score": risk,
        "entry_range": _entry_range(price, support),
        "investment_horizon": horizon,
        "sip_lump_sum": sip,
        "bull_case": f"{overview.get('name')} can outperform if the {overview.get('sector', 'asset')} backdrop improves and momentum remains {str(tech.get('trend')).lower()}.",
        "bear_case": "Downside risk increases if valuation, macro sensitivity, or headline flow deteriorate while price loses support.",
        "base_case": "Base case assumes measured returns with position sizing driven by risk score, trend confirmation, and valuation discipline.",
        "probabilities": probabilities,
        "summary": f"{recommendation} with a {score}/100 investment score. News is {news.get('summary', 'mixed').lower()} and technical trend is {tech.get('trend')}.",
    }


def _merge_openai(base: dict[str, Any], openai_payload: dict[str, Any] | None) -> dict[str, Any]:
    if not openai_payload:
        return base
    merged = dict(base)
    for key, value in openai_payload.items():
        if value not in (None, "", {}, []):
            merged[key] = value
    merged["recommendation"] = str(merged.get("recommendation", base["recommendation"])).upper()
    if merged["recommendation"] not in RECOMMENDATIONS:
        merged["recommendation"] = base["recommendation"]
    if "probabilities" not in merged or not isinstance(merged["probabilities"], dict):
        merged["probabilities"] = base["probabilities"]
    return merged


def analyze_asset(query: str, force_refresh: bool = False) -> dict[str, Any]:
    settings = get_settings()
    normalized_query = " ".join(query.strip().split())
    key = _cache_key(normalized_query)
    now = int(time.time())

    if not force_refresh:
        cached = read_json(key)
        if cached and now - int(cached["created_at"]) <= settings.cache_ttl_seconds:
            payload = json.loads(cached["payload"])
            payload["cached"] = True
            return payload

    market = fetch_market_data(normalized_query)
    news = fetch_news_sentiment(normalized_query, market.get("symbol"))
    score = _score_from_inputs(market, news)
    recommendation = _recommendation(score, _number(market["overview"].get("risk_score"), 55))
    heuristic = _heuristic_ai(market, news, score, recommendation)

    openai_context = {
        "market": market,
        "news_sentiment": news,
        "heuristic_analysis": heuristic,
        "final_score": score,
    }
    openai_payload, openai_warning = call_openai_analysis(openai_context)
    ai = _merge_openai(heuristic, openai_payload)
    probabilities = _normalize_probabilities(ai.get("probabilities"), heuristic["probabilities"])

    confidence = _number(ai.get("confidence"), heuristic["confidence"])
    risk = _number(ai.get("risk_score"), market["overview"]["risk_score"])
    final_score = round(max(0, min(100, score + (confidence - 65) * 0.06 - max(0, risk - 70) * 0.08)), 1)
    rec = str(ai.get("recommendation") or recommendation).upper()
    if rec not in RECOMMENDATIONS:
        rec = _recommendation(final_score, risk)

    data_quality = list(market.get("data_quality", [])) + list(news.get("data_quality", []))
    if openai_warning:
        data_quality.append(openai_warning)

    payload = {
        "query": normalized_query,
        "symbol": market.get("symbol"),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "cached": False,
        "data_quality": data_quality,
        "overview": {**market["overview"], "risk_score": risk},
        "recommendation": {
            "label": rec,
            "confidence": confidence,
            "suggested_entry_price": ai.get("entry_range") or heuristic["entry_range"],
            "suggested_horizon": ai.get("investment_horizon") or heuristic["investment_horizon"],
            "sip_lump_sum": ai.get("sip_lump_sum") or heuristic["sip_lump_sum"],
        },
        "probabilities": probabilities,
        "history": market["history"],
        "technicals": market["technicals"],
        "fundamentals": market["fundamentals"],
        "macro_risks": market["macro_risks"],
        "etf_fund": market["etf_fund"],
        "news_sentiment": {k: v for k, v in news.items() if k != "data_quality"},
        "ai_explanation": {
            "bull_case": ai.get("bull_case"),
            "bear_case": ai.get("bear_case"),
            "base_case": ai.get("base_case"),
            "summary": ai.get("summary"),
        },
        "final_score": final_score,
    }
    store_json(key, normalized_query, payload, now)
    record_event(normalized_query, market.get("symbol"), rec, final_score, now)
    return payload
