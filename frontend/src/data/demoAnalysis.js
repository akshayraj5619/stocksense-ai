export const demoAnalysis = {
  query: "NVDA",
  symbol: "NVDA",
  generated_at: new Date().toISOString(),
  cached: true,
  data_quality: ["Demo view. Run an analysis to fetch live backend data."],
  overview: {
    name: "NVIDIA Corporation",
    current_price: 142.63,
    one_day_percent: 1.24,
    one_year_percent: 67.8,
    market_cap: 3480000000000,
    sector: "Technology",
    risk_score: 58,
    currency: "USD",
    asset_type: "EQUITY"
  },
  recommendation: {
    label: "BUY",
    confidence: 76,
    suggested_entry_price: "134.10 - 141.20",
    suggested_horizon: "12-36 months",
    sip_lump_sum: "Prefer staged accumulation; add lump sum only near support."
  },
  probabilities: {
    "Strong Rise": 24,
    "Moderate Rise": 31,
    Sideways: 21,
    "Moderate Fall": 15,
    "Major Fall": 9
  },
  history: Array.from({ length: 180 }, (_, index) => {
    const date = new Date();
    date.setDate(date.getDate() - (180 - index));
    const close = 92 + index * 0.28 + Math.sin(index / 7) * 6 + Math.cos(index / 19) * 3;
    return { date: date.toISOString().slice(0, 10), close: Number(close.toFixed(2)), volume: 600000 + index * 900 };
  }),
  technicals: {
    rsi: 61.4,
    macd: 2.18,
    macd_signal: 1.7,
    "50_dma": 132.3,
    "200_dma": 114.5,
    support: 128.7,
    resistance: 151.9,
    trend: "Bullish"
  },
  fundamentals: {
    pe: 48.9,
    roe: 72.1,
    debt: 10400000000,
    cash_flow: 32800000000,
    promoter_holding: 3.9,
    institutional_holding: 66.5,
    dividend_history: 0.03
  },
  macro_risks: {
    inflation_impact: 44,
    interest_rate_sensitivity: 61,
    war_risk: 46,
    supply_chain_risk: 68,
    oil_sensitivity: 32,
    election_sensitivity: 47,
    currency_sensitivity: 54
  },
  etf_fund: {
    is_applicable: false,
    expense_ratio: null,
    tracking_error: null,
    aum: null,
    underlying_holdings: [],
    commodity_exposure: "Not identified",
    liquidity: "High"
  },
  news_sentiment: {
    positive: 52,
    neutral: 33,
    negative: 15,
    summary: "Recent news skews constructive.",
    articles: [
      {
        title: "AI infrastructure demand keeps chip outlook resilient",
        source: "Demo Market Desk",
        url: "",
        published_at: "",
        sentiment: "positive"
      },
      {
        title: "Investors monitor valuation and supply concentration risks",
        source: "Demo Market Desk",
        url: "",
        published_at: "",
        sentiment: "neutral"
      }
    ]
  },
  ai_explanation: {
    bull_case: "Datacenter demand and pricing power can support above-market earnings growth.",
    bear_case: "Valuation compression, export controls, or supply-chain bottlenecks can pressure returns.",
    base_case: "The base case favors phased accumulation with risk controls around support levels.",
    summary: "BUY with a constructive long-term setup, tempered by valuation and geopolitical sensitivity."
  },
  final_score: 74
};

