# StockSense AI

StockSense AI is a responsive investment-analysis dashboard for stocks, ETFs, mutual funds, and indices. Users enter an asset name or ticker, and the app combines market data, technical indicators, fundamentals, news sentiment, macro risk heuristics, and optional OpenAI analysis into a structured recommendation.

## Stack

- Frontend: React, Vite, TailwindCSS, Recharts, Framer Motion
- Backend: FastAPI, OpenAI API, yfinance, Alpha Vantage fallback, NewsAPI, pandas, numpy, ta, requests
- Database: SQLite cache
- Deploy: Vercel frontend, Render backend

## Project Structure

```text
frontend/
  src/
    api/
    components/
    data/
backend/
  app/
    services/
requirements.txt
Dockerfile
.env.example
```

## Local Setup

1. Copy environment variables:

```bash
cp .env.example .env
```

2. Install and run the backend:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.app.main:app --reload --port 8000
```

3. Install and run the frontend:

```bash
cd frontend
npm install
npm run dev
```

4. Open `http://localhost:5173`.

The app works without API keys by using yfinance when available and deterministic fallback analytics. Add `OPENAI_API_KEY`, `NEWS_API_KEY`, and `ALPHA_VANTAGE_API_KEY` for richer output.

## API

### `POST /api/analyze`

```json
{
  "query": "NVDA",
  "force_refresh": false
}
```

Returns overview data, AI recommendation, probabilities, historical performance, technical indicators, fundamentals, macro risk gauges, ETF/fund metrics, news sentiment, final score, and cache metadata.

## Deployment

### Backend on Render

- Runtime: Python 3.12
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`
- Add environment variables from `.env.example`.

### Frontend on Vercel

- Root directory: `frontend`
- Build command: `npm run build`
- Output directory: `dist`
- Add `VITE_API_BASE_URL` pointing at the Render backend URL.

## Notes

This app is for research and education. It is not financial advice. Production use should add authentication, stronger quote-provider contracts, audit logging, compliance review, and portfolio-specific suitability checks.

