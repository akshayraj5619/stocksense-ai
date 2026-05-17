from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .database import init_db
from .schemas import AnalyzeRequest, AnalyzeResponse
from .services.analysis import analyze_asset
from .services.rate_limit import RateLimiter

settings = get_settings()
rate_limiter = RateLimiter(settings.rate_limit_per_minute)

app = FastAPI(
    title="StockSense AI API",
    version="1.0.0",
    description="AI-assisted stock, ETF, fund, and index analysis API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}


@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze(payload: AnalyzeRequest, request: Request) -> dict:
    client = request.client.host if request.client else "anonymous"
    if not rate_limiter.allow(client):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit reached. Please wait a minute before trying again.",
        )
    try:
        return analyze_asset(payload.query, payload.force_refresh)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Analysis failed: {exc.__class__.__name__}",
        ) from exc

