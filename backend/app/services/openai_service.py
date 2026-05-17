from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from ..config import get_settings


SYSTEM_PROMPT = """You are StockSense AI, an institutional investment analyst.
Return only valid JSON. Do not include markdown.
Use cautious, research-oriented language. Do not claim certainty or provide personal financial advice."""


USER_PROMPT = """Analyze this asset as an institutional analyst.

Consider:

Historical performance
Technical indicators
Fundamentals
Macroeconomics
Geopolitical risks
News sentiment
Sector outlook
ETF metrics
Valuation
Risk

Return JSON:

{
"recommendation":"",
"confidence":"",
"risk_score":"",
"entry_range":"",
"investment_horizon":"",
"bull_case":"",
"bear_case":"",
"base_case":"",
"probabilities":{},
"summary":""
}
"""


def _extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.replace("json\n", "", 1)
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end >= start:
        text = text[start : end + 1]
    return json.loads(text)


def call_openai_analysis(context: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    settings = get_settings()
    if not settings.openai_api_key:
        return None, "OPENAI_API_KEY missing; using deterministic institutional-style analysis."

    try:
        client = OpenAI(api_key=settings.openai_api_key)
        completion = client.chat.completions.create(
            model=settings.openai_model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"{USER_PROMPT}\n\nAsset context JSON:\n{json.dumps(context, default=str)[:18000]}",
                },
            ],
            temperature=0.25,
        )
        content = completion.choices[0].message.content or "{}"
        return _extract_json(content), None
    except Exception as exc:
        return None, f"OpenAI analysis unavailable: {exc.__class__.__name__}."

