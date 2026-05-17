from typing import Any

from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=180, examples=["NVDA"])
    force_refresh: bool = False


class AnalyzeResponse(BaseModel):
    query: str
    symbol: str
    generated_at: str
    cached: bool
    data_quality: list[str]
    overview: dict[str, Any]
    recommendation: dict[str, Any]
    probabilities: dict[str, float]
    history: list[dict[str, Any]]
    technicals: dict[str, Any]
    fundamentals: dict[str, Any]
    macro_risks: dict[str, float]
    etf_fund: dict[str, Any]
    news_sentiment: dict[str, Any]
    ai_explanation: dict[str, Any]
    final_score: float

