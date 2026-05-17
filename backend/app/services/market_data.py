from __future__ import annotations

import hashlib
import math
from datetime import datetime, timedelta, timezone
from typing import Any

import numpy as np
import pandas as pd
import requests
import yfinance as yf
from ta.momentum import RSIIndicator
from ta.trend import MACD, SMAIndicator

from ..config import get_settings


KNOWN_SYMBOLS = {
    "tcs": "TCS.NS",
    "tata consultancy services": "TCS.NS",
    "hdfc silver etf fof direct growth": "HDFCSILVER.NS",
    "hdfc silver etf": "HDFCSILVER.NS",
    "nvidia": "NVDA",
    "nvda": "NVDA",
    "sensex": "^BSESN",
    "nifty": "^NSEI",
    "nifty 50": "^NSEI",
    "s&p 500": "^GSPC",
    "sp500": "^GSPC",
    "nasdaq": "^IXIC",
}


def normalize_symbol(query: str) -> str:
    clean = " ".join(query.strip().split())
    lower = clean.lower()
    if lower in KNOWN_SYMBOLS:
        return KNOWN_SYMBOLS[lower]
    if clean.startswith("^"):
        return clean.upper()
    if " " not in clean and len(clean) <= 12:
        return clean.upper()
    return clean.upper().replace(" ", "-")


def _safe_float(value: Any, default: float | None = None) -> float | None:
    try:
        if value is None or (isinstance(value, float) and math.isnan(value)):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_round(value: Any, digits: int = 2, default: float | None = None) -> float | None:
    number = _safe_float(value, default)
    if number is None:
        return default
    return round(number, digits)


def _pct_change(first: float | None, last: float | None) -> float | None:
    if first in (None, 0) or last is None:
        return None
    return round(((last - first) / first) * 100, 2)


def _history_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if df.empty:
        return records
    history = df.reset_index()
    date_col = "Date" if "Date" in history.columns else history.columns[0]
    for _, row in history.tail(1300).iterrows():
        date_value = row[date_col]
        if hasattr(date_value, "date"):
            date_text = date_value.date().isoformat()
        else:
            date_text = str(date_value)[:10]
        close = _safe_round(row.get("Close"))
        volume = _safe_float(row.get("Volume"), 0) or 0
        if close is not None:
            records.append({"date": date_text, "close": close, "volume": int(volume)})
    return records


def _empty_market_payload(query: str, symbol: str) -> dict[str, Any]:
    seed = int(hashlib.sha256(query.encode("utf-8")).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed)
    end = datetime.now(timezone.utc).date()
    dates = [end - timedelta(days=idx) for idx in range(420)]
    dates.reverse()
    price = 100 + (seed % 70)
    closes = []
    for _ in dates:
        price = max(15, price * (1 + rng.normal(0.0005, 0.018)))
        closes.append(price)
    synthetic = pd.DataFrame({"Date": dates, "Close": closes, "Volume": rng.integers(100_000, 900_000, len(dates))})
    synthetic.set_index("Date", inplace=True)
    return _build_payload(query, symbol, {}, synthetic, ["Live market data unavailable; generated a synthetic baseline for UI continuity."])


def _alpha_vantage_daily(symbol: str) -> tuple[pd.DataFrame, list[str]]:
    settings = get_settings()
    messages: list[str] = []
    if not settings.alpha_vantage_api_key:
        return pd.DataFrame(), ["ALPHA_VANTAGE_API_KEY missing; fallback provider skipped."]
    try:
        response = requests.get(
            "https://www.alphavantage.co/query",
            params={
                "function": "TIME_SERIES_DAILY_ADJUSTED",
                "symbol": symbol,
                "apikey": settings.alpha_vantage_api_key,
                "outputsize": "full",
            },
            timeout=10,
        )
        if response.status_code == 429:
            return pd.DataFrame(), ["Alpha Vantage rate limit reached."]
        response.raise_for_status()
        payload = response.json()
        series = payload.get("Time Series (Daily)")
        if not series:
            note = payload.get("Note") or payload.get("Information") or "Alpha Vantage did not return daily prices."
            return pd.DataFrame(), [str(note)]
        rows = []
        for date_text, values in series.items():
            rows.append(
                {
                    "Date": pd.to_datetime(date_text),
                    "Open": float(values["1. open"]),
                    "High": float(values["2. high"]),
                    "Low": float(values["3. low"]),
                    "Close": float(values["5. adjusted close"]),
                    "Volume": float(values["6. volume"]),
                }
            )
        df = pd.DataFrame(rows).sort_values("Date").set_index("Date")
        return df, ["Used Alpha Vantage fallback for historical prices."]
    except Exception as exc:
        messages.append(f"Alpha Vantage fallback unavailable: {exc.__class__.__name__}.")
        return pd.DataFrame(), messages


def _support_resistance(close: pd.Series) -> tuple[float | None, float | None]:
    if close.empty:
        return None, None
    recent = close.tail(90)
    support = recent.quantile(0.15)
    resistance = recent.quantile(0.85)
    return _safe_round(support), _safe_round(resistance)


def _technicals(df: pd.DataFrame) -> dict[str, Any]:
    if df.empty or "Close" not in df:
        return {
            "rsi": None,
            "macd": None,
            "macd_signal": None,
            "50_dma": None,
            "200_dma": None,
            "support": None,
            "resistance": None,
            "trend": "Unavailable",
        }

    close = df["Close"].dropna()
    rsi = RSIIndicator(close=close, window=14).rsi().iloc[-1] if len(close) >= 15 else None
    macd_calc = MACD(close=close) if len(close) >= 35 else None
    macd = macd_calc.macd().iloc[-1] if macd_calc else None
    macd_signal = macd_calc.macd_signal().iloc[-1] if macd_calc else None
    dma_50 = SMAIndicator(close=close, window=50).sma_indicator().iloc[-1] if len(close) >= 50 else close.tail(50).mean()
    dma_200 = SMAIndicator(close=close, window=200).sma_indicator().iloc[-1] if len(close) >= 200 else close.mean()
    support, resistance = _support_resistance(close)
    last = close.iloc[-1]

    if last > dma_50 > dma_200 and (macd is None or macd >= (macd_signal or macd)):
        trend = "Bullish"
    elif last < dma_50 < dma_200:
        trend = "Bearish"
    else:
        trend = "Neutral"

    return {
        "rsi": _safe_round(rsi),
        "macd": _safe_round(macd),
        "macd_signal": _safe_round(macd_signal),
        "50_dma": _safe_round(dma_50),
        "200_dma": _safe_round(dma_200),
        "support": support,
        "resistance": resistance,
        "trend": trend,
    }


def _fundamentals(info: dict[str, Any]) -> dict[str, Any]:
    return {
        "pe": _safe_round(info.get("trailingPE") or info.get("forwardPE")),
        "roe": _safe_round((_safe_float(info.get("returnOnEquity"), 0) or 0) * 100),
        "debt": _safe_round(info.get("totalDebt")),
        "cash_flow": _safe_round(info.get("freeCashflow") or info.get("operatingCashflow")),
        "promoter_holding": _safe_round((_safe_float(info.get("heldPercentInsiders"), 0) or 0) * 100),
        "institutional_holding": _safe_round((_safe_float(info.get("heldPercentInstitutions"), 0) or 0) * 100),
        "dividend_history": _safe_round((_safe_float(info.get("dividendYield"), 0) or 0) * 100),
    }


def _etf_fund(info: dict[str, Any], query: str) -> dict[str, Any]:
    asset_type = str(info.get("quoteType") or "").upper()
    looks_like_fund = any(term in query.lower() for term in ["etf", "fund", "fof", "index"]) or asset_type in {"ETF", "MUTUALFUND"}
    return {
        "is_applicable": looks_like_fund,
        "expense_ratio": _safe_round(info.get("annualReportExpenseRatio") or info.get("netExpenseRatio")),
        "tracking_error": _safe_round(info.get("trackingError")),
        "aum": _safe_round(info.get("totalAssets")),
        "underlying_holdings": info.get("holdings") or info.get("topHoldings") or [],
        "commodity_exposure": "Silver/commodity linked" if "silver" in query.lower() else "Not identified",
        "liquidity": "High" if (_safe_float(info.get("averageVolume"), 0) or 0) > 500_000 else "Moderate",
    }


def _macro_risks(info: dict[str, Any], symbol: str, technicals: dict[str, Any], volatility: float) -> dict[str, float]:
    sector = str(info.get("sector") or "").lower()
    beta = _safe_float(info.get("beta"), 1) or 1
    is_energy = "energy" in sector or "oil" in symbol.lower()
    is_tech = "technology" in sector or symbol.upper() in {"NVDA", "AMD", "MSFT", "AAPL"}
    is_financial = "financial" in sector or "bank" in sector
    is_commodity = any(term in symbol.lower() for term in ["silver", "gold", "oil"])

    base = min(90, max(10, 35 + volatility * 250))
    return {
        "inflation_impact": round(min(95, base + (18 if is_commodity else 6)), 1),
        "interest_rate_sensitivity": round(min(95, base + (20 if is_financial else 12 if is_tech else 5)), 1),
        "war_risk": round(min(95, base + (16 if is_energy or is_commodity else 7)), 1),
        "supply_chain_risk": round(min(95, base + (20 if is_tech else 8)), 1),
        "oil_sensitivity": round(min(95, base + (24 if is_energy else 14 if is_commodity else 6)), 1),
        "election_sensitivity": round(min(95, base + 10), 1),
        "currency_sensitivity": round(min(95, base + max(0, (beta - 1) * 15)), 1),
    }


def _risk_score(technicals: dict[str, Any], volatility: float, beta: float | None) -> float:
    score = 40 + volatility * 300
    if beta:
        score += max(0, beta - 1) * 12
    rsi = technicals.get("rsi")
    if rsi and (rsi > 72 or rsi < 30):
        score += 8
    if technicals.get("trend") == "Bearish":
        score += 10
    return round(min(100, max(0, score)), 1)


def _build_payload(query: str, symbol: str, info: dict[str, Any], history_df: pd.DataFrame, data_quality: list[str]) -> dict[str, Any]:
    close = history_df["Close"].dropna() if not history_df.empty and "Close" in history_df else pd.Series(dtype=float)
    last = _safe_float(close.iloc[-1]) if not close.empty else None
    prev = _safe_float(close.iloc[-2]) if len(close) >= 2 else None
    one_year_ref = _safe_float(close.iloc[-252]) if len(close) >= 253 else (_safe_float(close.iloc[0]) if not close.empty else None)
    returns = close.pct_change().dropna()
    volatility = _safe_float(returns.tail(90).std(), 0.02) or 0.02
    tech = _technicals(history_df)
    beta = _safe_float(info.get("beta"), 1)

    overview = {
        "name": info.get("longName") or info.get("shortName") or query,
        "current_price": _safe_round(last or info.get("currentPrice") or info.get("regularMarketPrice")),
        "one_day_percent": _pct_change(prev, last),
        "one_year_percent": _pct_change(one_year_ref, last),
        "market_cap": _safe_round(info.get("marketCap")),
        "sector": info.get("sector") or info.get("category") or "Index/Fund",
        "risk_score": _risk_score(tech, volatility, beta),
        "currency": info.get("currency") or "USD",
        "asset_type": info.get("quoteType") or "EQUITY",
    }

    return {
        "query": query,
        "symbol": symbol,
        "overview": overview,
        "history": _history_records(history_df),
        "technicals": tech,
        "fundamentals": _fundamentals(info),
        "macro_risks": _macro_risks(info, symbol, tech, volatility),
        "etf_fund": _etf_fund(info, query),
        "market_context": {
            "volatility_90d": round(volatility * 100, 2),
            "beta": _safe_round(beta),
            "data_points": int(len(history_df)),
        },
        "data_quality": data_quality,
    }


def fetch_market_data(query: str) -> dict[str, Any]:
    symbol = normalize_symbol(query)
    data_quality: list[str] = []
    info: dict[str, Any] = {}
    history_df = pd.DataFrame()

    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info or {}
        history_df = ticker.history(period="10y", interval="1d", auto_adjust=False)
        if history_df.empty:
            data_quality.append("yfinance returned no history; trying Alpha Vantage fallback.")
    except Exception as exc:
        data_quality.append(f"yfinance unavailable: {exc.__class__.__name__}.")

    if history_df.empty:
        history_df, alpha_messages = _alpha_vantage_daily(symbol)
        data_quality.extend(alpha_messages)

    if history_df.empty:
        return _empty_market_payload(query, symbol)

    history_df = history_df.replace([np.inf, -np.inf], np.nan).dropna(subset=["Close"])
    return _build_payload(query, symbol, info, history_df, data_quality)
