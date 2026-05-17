import { useMemo, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  AlertCircle,
  BarChart3,
  Brain,
  CheckCircle2,
  LineChart as LineChartIcon,
  Moon,
  RefreshCw,
  Search,
  ShieldAlert,
  Sun,
  TrendingUp,
  WalletCards
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";
import { analyzeAsset } from "./api/client";
import { demoAnalysis } from "./data/demoAnalysis";
import { LoadingAnalysis } from "./components/LoadingAnalysis";
import { MetricCard } from "./components/MetricCard";

const rangeOptions = [
  { label: "1M", days: 31 },
  { label: "6M", days: 183 },
  { label: "1Y", days: 365 },
  { label: "5Y", days: 1825 },
  { label: "MAX", days: Infinity }
];

const probabilityColors = ["#0f9f8c", "#2865d8", "#f7b733", "#ef8a4c", "#ef5b5b"];

const recommendationStyles = {
  "STRONG BUY": "bg-emerald-600 text-white",
  BUY: "bg-teal text-white",
  HOLD: "bg-cobalt text-white",
  WAIT: "bg-amber text-ink",
  REDUCE: "bg-orange-500 text-white",
  AVOID: "bg-coral text-white"
};

function formatNumber(value, options = {}) {
  if (value === null || value === undefined || value === "") return "N/A";
  const number = Number(value);
  if (Number.isNaN(number)) return String(value);
  if (Math.abs(number) >= 1_000_000_000_000) return `${(number / 1_000_000_000_000).toFixed(2)}T`;
  if (Math.abs(number) >= 1_000_000_000) return `${(number / 1_000_000_000).toFixed(2)}B`;
  if (Math.abs(number) >= 1_000_000) return `${(number / 1_000_000).toFixed(2)}M`;
  return new Intl.NumberFormat("en-US", {
    maximumFractionDigits: options.digits ?? 2
  }).format(number);
}

function pct(value) {
  if (value === null || value === undefined) return "N/A";
  const number = Number(value);
  if (Number.isNaN(number)) return value;
  return `${number > 0 ? "+" : ""}${number.toFixed(2)}%`;
}

function scoreColor(score) {
  if (score >= 70) return "bg-teal";
  if (score >= 45) return "bg-amber";
  return "bg-coral";
}

function riskColor(value) {
  if (value >= 70) return "#ef5b5b";
  if (value >= 45) return "#f7b733";
  return "#0f9f8c";
}

function Stat({ label, value, tone }) {
  return (
    <div className="min-w-0 rounded-md border border-slate-200 bg-slate-50 px-3 py-2 dark:border-slate-800 dark:bg-slate-950">
      <p className="break-words text-xs text-slate-500 dark:text-slate-400">{label}</p>
      <p className={`mt-1 break-words text-sm font-semibold leading-snug ${tone || ""}`}>{value}</p>
    </div>
  );
}

function ScoreMeter({ score }) {
  const value = Math.max(0, Math.min(100, Number(score) || 0));
  return (
    <div className="space-y-3">
      <div className="flex items-end justify-between">
        <div>
          <p className="text-xs uppercase text-slate-500 dark:text-slate-400">Investment Score</p>
          <p className="text-4xl font-bold">{value.toFixed(0)}</p>
        </div>
        <span className="text-sm text-slate-500 dark:text-slate-400">0-100</span>
      </div>
      <div className="h-3 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${value}%` }}
          className={`h-full rounded-full ${scoreColor(value)}`}
        />
      </div>
      <div className="grid grid-cols-3 text-xs text-slate-500 dark:text-slate-400">
        <span>Red</span>
        <span className="text-center">Yellow</span>
        <span className="text-right">Green</span>
      </div>
    </div>
  );
}

function Gauge({ label, value }) {
  const number = Math.max(0, Math.min(100, Number(value) || 0));
  const background = `conic-gradient(${riskColor(number)} ${number * 3.6}deg, rgba(148,163,184,0.18) 0deg)`;
  return (
    <div className="flex items-center gap-3 rounded-md border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950">
      <div className="grid h-14 w-14 shrink-0 place-items-center rounded-full" style={{ background }}>
        <div className="grid h-10 w-10 place-items-center rounded-full bg-white text-xs font-bold dark:bg-slate-900">{number.toFixed(0)}</div>
      </div>
      <p className="text-sm font-medium leading-snug">{label}</p>
    </div>
  );
}

function SearchBar({ onAnalyze, loading }) {
  const [query, setQuery] = useState("NVDA");

  const submit = (event) => {
    event.preventDefault();
    onAnalyze(query);
  };

  return (
    <form onSubmit={submit} className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-3 shadow-soft dark:border-slate-800 dark:bg-slate-900 sm:flex-row">
      <label className="relative flex min-h-12 flex-1 items-center">
        <Search className="pointer-events-none absolute left-4 text-slate-400" size={20} />
        <input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Enter stock / ETF"
          className="h-12 w-full rounded-md border border-slate-200 bg-slate-50 pl-12 pr-4 text-base outline-none transition focus:border-cobalt focus:bg-white focus:ring-4 focus:ring-cobalt/10 dark:border-slate-800 dark:bg-slate-950 dark:focus:bg-slate-950"
        />
      </label>
      <button
        type="submit"
        disabled={loading}
        className="inline-flex h-12 items-center justify-center gap-2 rounded-md bg-ink px-6 font-semibold text-white transition hover:bg-cobalt disabled:cursor-not-allowed disabled:opacity-60 dark:bg-teal dark:hover:bg-cobalt"
      >
        {loading ? <RefreshCw className="animate-spin" size={18} /> : <BarChart3 size={18} />}
        Analyze
      </button>
    </form>
  );
}

function OverviewCard({ overview }) {
  return (
    <MetricCard title="Overview Card" className="lg:col-span-2">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="min-w-0">
          <p className="break-words text-2xl font-bold">{overview.name}</p>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            {overview.asset_type} • {overview.sector}
          </p>
        </div>
        <div className="text-left lg:text-right">
          <p className="text-xs uppercase text-slate-500 dark:text-slate-400">Current Price</p>
          <p className="text-3xl font-bold">
            {overview.currency} {formatNumber(overview.current_price)}
          </p>
        </div>
      </div>
      <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-5">
        <Stat label="1 day %" value={pct(overview.one_day_percent)} tone={Number(overview.one_day_percent) >= 0 ? "text-teal" : "text-coral"} />
        <Stat label="1 year %" value={pct(overview.one_year_percent)} tone={Number(overview.one_year_percent) >= 0 ? "text-teal" : "text-coral"} />
        <Stat label="Market cap" value={formatNumber(overview.market_cap)} />
        <Stat label="Sector" value={overview.sector} />
        <Stat label="Risk score" value={`${formatNumber(overview.risk_score, { digits: 1 })}/100`} />
      </div>
    </MetricCard>
  );
}

function RecommendationCard({ recommendation }) {
  const style = recommendationStyles[recommendation.label] || "bg-slate-700 text-white";
  return (
    <MetricCard title="AI Recommendation Card">
      <div className="space-y-4">
        <div className={`inline-flex min-h-14 items-center rounded-md px-4 text-xl font-black ${style}`}>
          {recommendation.label}
        </div>
        <div className="grid gap-3">
          <Stat label="Confidence %" value={`${formatNumber(recommendation.confidence, { digits: 1 })}%`} />
          <Stat label="Suggested entry price" value={recommendation.suggested_entry_price} />
          <Stat label="Suggested horizon" value={recommendation.suggested_horizon} />
          <Stat label="SIP/Lump sum recommendation" value={recommendation.sip_lump_sum} />
        </div>
      </div>
    </MetricCard>
  );
}

function ProbabilityCard({ probabilities }) {
  const data = Object.entries(probabilities || {}).map(([name, value]) => ({ name, value: Number(value) || 0 }));
  return (
    <MetricCard title="Probability Card" className="lg:col-span-2">
      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 10, right: 8, left: -18, bottom: 20 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="rgba(148,163,184,0.25)" />
            <XAxis dataKey="name" tick={{ fontSize: 11 }} interval={0} angle={-12} textAnchor="end" height={56} />
            <YAxis tickFormatter={(value) => `${value}%`} tick={{ fontSize: 12 }} />
            <Tooltip formatter={(value) => [`${value}%`, "Chance"]} cursor={{ fill: "rgba(148,163,184,0.12)" }} />
            <Bar dataKey="value" radius={[6, 6, 0, 0]}>
              {data.map((_, index) => (
                <Cell key={index} fill={probabilityColors[index % probabilityColors.length]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </MetricCard>
  );
}

function HistoricalPerformance({ history }) {
  const [range, setRange] = useState("1Y");
  const filtered = useMemo(() => {
    const selected = rangeOptions.find((item) => item.label === range) || rangeOptions[2];
    if (selected.days === Infinity) return history;
    return history.slice(Math.max(0, history.length - selected.days));
  }, [history, range]);

  return (
    <MetricCard title="Historical Performance" className="lg:col-span-3">
      <div className="mb-4 flex flex-wrap gap-2">
        {rangeOptions.map((option) => (
          <button
            key={option.label}
            onClick={() => setRange(option.label)}
            className={`h-9 rounded-md px-3 text-sm font-semibold transition ${
              range === option.label
                ? "bg-ink text-white dark:bg-teal"
                : "bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300"
            }`}
          >
            {option.label}
          </button>
        ))}
      </div>
      <div className="h-80">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={filtered} margin={{ top: 10, right: 14, left: -18, bottom: 0 }}>
            <defs>
              <linearGradient id="priceFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#0f9f8c" stopOpacity={0.36} />
                <stop offset="95%" stopColor="#0f9f8c" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="rgba(148,163,184,0.25)" />
            <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={28} />
            <YAxis tick={{ fontSize: 12 }} domain={["dataMin", "dataMax"]} />
            <Tooltip formatter={(value) => [formatNumber(value), "Close"]} />
            <Area type="monotone" dataKey="close" stroke="#0f9f8c" strokeWidth={2.5} fill="url(#priceFill)" />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </MetricCard>
  );
}

function TechnicalIndicators({ technicals }) {
  const rows = [
    ["RSI", technicals.rsi],
    ["MACD", technicals.macd],
    ["50 DMA", technicals["50_dma"]],
    ["200 DMA", technicals["200_dma"]],
    ["Support", technicals.support],
    ["Resistance", technicals.resistance],
    ["Trend", technicals.trend]
  ];
  return (
    <MetricCard title="Technical Indicators">
      <div className="space-y-2">
        {rows.map(([label, value]) => (
          <div key={label} className="flex items-center justify-between gap-4 rounded-md bg-slate-50 px-3 py-2 dark:bg-slate-950">
            <span className="text-sm text-slate-500 dark:text-slate-400">{label}</span>
            <span className="min-w-0 break-words text-right text-sm font-semibold">{typeof value === "number" ? formatNumber(value) : value || "N/A"}</span>
          </div>
        ))}
      </div>
    </MetricCard>
  );
}

function FundamentalAnalysis({ fundamentals }) {
  const items = [
    ["P/E", fundamentals.pe],
    ["ROE", fundamentals.roe ? `${formatNumber(fundamentals.roe)}%` : "N/A"],
    ["Debt", formatNumber(fundamentals.debt)],
    ["Cash flow", formatNumber(fundamentals.cash_flow)],
    ["Promoter holding", fundamentals.promoter_holding ? `${formatNumber(fundamentals.promoter_holding)}%` : "N/A"],
    ["Institutional holding", fundamentals.institutional_holding ? `${formatNumber(fundamentals.institutional_holding)}%` : "N/A"],
    ["Dividend history", fundamentals.dividend_history ? `${formatNumber(fundamentals.dividend_history)}%` : "N/A"]
  ];
  return (
    <MetricCard title="Fundamental Analysis">
      <div className="grid grid-cols-2 gap-2">
        {items.map(([label, value]) => (
          <Stat key={label} label={label} value={value} />
        ))}
      </div>
    </MetricCard>
  );
}

function MacroRisk({ macroRisks }) {
  const labels = {
    inflation_impact: "Inflation impact",
    interest_rate_sensitivity: "Interest rate sensitivity",
    war_risk: "War risk",
    supply_chain_risk: "Supply chain risk",
    oil_sensitivity: "Oil sensitivity",
    election_sensitivity: "Election sensitivity",
    currency_sensitivity: "Currency sensitivity"
  };
  return (
    <MetricCard title="Macro & Geopolitical Risk" className="lg:col-span-2">
      <div className="grid gap-3 sm:grid-cols-2">
        {Object.entries(labels).map(([key, label]) => (
          <Gauge key={key} label={label} value={macroRisks[key]} />
        ))}
      </div>
    </MetricCard>
  );
}

function EtfFundSection({ etfFund }) {
  const holdings = Array.isArray(etfFund.underlying_holdings) ? etfFund.underlying_holdings.slice(0, 4) : [];
  return (
    <MetricCard title="ETF/Fund Section">
      <div className="grid gap-2">
        <Stat label="Expense ratio" value={etfFund.expense_ratio ? `${formatNumber(etfFund.expense_ratio)}%` : "N/A"} />
        <Stat label="Tracking error" value={etfFund.tracking_error ? `${formatNumber(etfFund.tracking_error)}%` : "N/A"} />
        <Stat label="AUM" value={formatNumber(etfFund.aum)} />
        <Stat label="Commodity exposure" value={etfFund.commodity_exposure || "N/A"} />
        <Stat label="Liquidity" value={etfFund.liquidity || "N/A"} />
        <div className="rounded-md border border-slate-200 bg-slate-50 px-3 py-2 dark:border-slate-800 dark:bg-slate-950">
          <p className="text-xs text-slate-500 dark:text-slate-400">Underlying holdings</p>
          <p className="mt-1 text-sm font-semibold">{holdings.length ? holdings.map((item) => item.symbol || item.name || item).join(", ") : "Provider data unavailable"}</p>
        </div>
      </div>
    </MetricCard>
  );
}

function NewsSentiment({ news }) {
  const data = [
    { name: "Positive", value: news.positive, color: "#0f9f8c" },
    { name: "Neutral", value: news.neutral, color: "#f7b733" },
    { name: "Negative", value: news.negative, color: "#ef5b5b" }
  ];
  return (
    <MetricCard title="News & Sentiment" className="lg:col-span-2">
      <div className="grid gap-4 lg:grid-cols-[0.9fr_1.1fr]">
        <div className="h-56">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data} margin={{ top: 18, right: 18, left: -18, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="rgba(148,163,184,0.25)" />
              <XAxis dataKey="name" tick={{ fontSize: 12 }} />
              <YAxis tickFormatter={(value) => `${value}%`} tick={{ fontSize: 12 }} />
              <Tooltip formatter={(value) => [`${value}%`, "Sentiment"]} />
              <Line type="monotone" dataKey="value" stroke="#2865d8" strokeWidth={3} dot={{ r: 5 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <div className="space-y-3">
          <div className="grid grid-cols-3 gap-2">
            {data.map((item) => (
              <div key={item.name} className="rounded-md bg-slate-50 p-3 dark:bg-slate-950">
                <p className="text-xs text-slate-500 dark:text-slate-400">{item.name}</p>
                <p className="mt-1 text-lg font-bold" style={{ color: item.color }}>
                  {formatNumber(item.value)}%
                </p>
              </div>
            ))}
          </div>
          <p className="text-sm text-slate-600 dark:text-slate-300">{news.summary}</p>
          <div className="space-y-2">
            {(news.articles || []).slice(0, 3).map((article, index) => (
              <div key={`${article.title}-${index}`} className="rounded-md border border-slate-200 p-3 text-sm dark:border-slate-800">
                <p className="font-semibold leading-snug">{article.title}</p>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{article.source} • {article.sentiment || "neutral"}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </MetricCard>
  );
}

function AiExplanation({ explanation }) {
  return (
    <MetricCard title="AI Explanation Panel" className="lg:col-span-3">
      <div className="grid gap-3 lg:grid-cols-3">
        <div className="rounded-md bg-emerald-50 p-4 dark:bg-emerald-950/30">
          <p className="mb-2 flex items-center gap-2 text-sm font-bold text-emerald-700 dark:text-emerald-300">
            <CheckCircle2 size={16} /> Bull case
          </p>
          <p className="text-sm leading-6">{explanation.bull_case}</p>
        </div>
        <div className="rounded-md bg-slate-50 p-4 dark:bg-slate-950">
          <p className="mb-2 flex items-center gap-2 text-sm font-bold text-cobalt dark:text-blue-300">
            <Brain size={16} /> Base case
          </p>
          <p className="text-sm leading-6">{explanation.base_case}</p>
        </div>
        <div className="rounded-md bg-red-50 p-4 dark:bg-red-950/30">
          <p className="mb-2 flex items-center gap-2 text-sm font-bold text-red-700 dark:text-red-300">
            <ShieldAlert size={16} /> Bear case
          </p>
          <p className="text-sm leading-6">{explanation.bear_case}</p>
        </div>
      </div>
      <p className="mt-4 rounded-md border border-slate-200 bg-white p-4 text-sm leading-6 dark:border-slate-800 dark:bg-slate-950">{explanation.summary}</p>
    </MetricCard>
  );
}

function Header({ darkMode, onToggleDark }) {
  return (
    <header className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
      <div>
        <div className="flex items-center gap-3">
          <div className="grid h-11 w-11 place-items-center rounded-md bg-ink text-white dark:bg-teal">
            <TrendingUp size={23} />
          </div>
          <div>
            <h1 className="text-3xl font-black md:text-4xl">StockSense AI</h1>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">Institutional-style analysis for stocks, ETFs, funds, and indices.</p>
          </div>
        </div>
      </div>
      <button
        onClick={onToggleDark}
        className="inline-flex h-11 items-center justify-center gap-2 rounded-md border border-slate-200 bg-white px-4 text-sm font-semibold shadow-sm transition hover:border-cobalt dark:border-slate-800 dark:bg-slate-900"
      >
        {darkMode ? <Sun size={18} /> : <Moon size={18} />}
        {darkMode ? "Light" : "Dark"}
      </button>
    </header>
  );
}

function DataQuality({ messages, cached }) {
  if (!messages?.length && !cached) return null;
  return (
    <div className="rounded-lg border border-amber/40 bg-amber/10 p-4 text-sm text-amber-950 dark:text-amber-100">
      <div className="flex items-start gap-3">
        <AlertCircle className="mt-0.5 shrink-0" size={18} />
        <div>
          <p className="font-semibold">{cached ? "Cached analysis loaded" : "Data quality notes"}</p>
          <p className="mt-1">{messages?.slice(0, 3).join(" ")}</p>
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const [analysis, setAnalysis] = useState(demoAnalysis);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [darkMode, setDarkMode] = useState(false);

  const handleAnalyze = async (query) => {
    if (!query.trim()) return;
    setLoading(true);
    setError("");
    try {
      const payload = await analyzeAsset(query);
      setAnalysis(payload);
    } catch (err) {
      setError(err.message || "Analysis failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className={darkMode ? "dark" : ""}>
      <main className="min-h-screen bg-mist text-ink transition-colors dark:bg-slate-950 dark:text-slate-100">
        <div className="market-grid fixed inset-0 pointer-events-none opacity-60 dark:opacity-30" />
        <div className="relative mx-auto flex w-full max-w-7xl flex-col gap-6 px-4 py-5 sm:px-6 lg:px-8">
          <Header darkMode={darkMode} onToggleDark={() => setDarkMode((value) => !value)} />
          <SearchBar onAnalyze={handleAnalyze} loading={loading} />
          <AnimatePresence>
            {error && (
              <motion.div
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800 dark:border-red-900 dark:bg-red-950/40 dark:text-red-200"
              >
                {error}
              </motion.div>
            )}
          </AnimatePresence>
          {loading && <LoadingAnalysis />}
          <DataQuality messages={analysis.data_quality} cached={analysis.cached} />
          <section className="grid gap-4 lg:grid-cols-3">
            <OverviewCard overview={analysis.overview} />
            <RecommendationCard recommendation={analysis.recommendation} />
            <MetricCard title="Final Score">
              <ScoreMeter score={analysis.final_score} />
            </MetricCard>
            <ProbabilityCard probabilities={analysis.probabilities} />
            <TechnicalIndicators technicals={analysis.technicals} />
            <HistoricalPerformance history={analysis.history} />
            <FundamentalAnalysis fundamentals={analysis.fundamentals} />
            <MacroRisk macroRisks={analysis.macro_risks} />
            <EtfFundSection etfFund={analysis.etf_fund} />
            <NewsSentiment news={analysis.news_sentiment} />
            <AiExplanation explanation={analysis.ai_explanation} />
          </section>
          <footer className="flex flex-col gap-2 border-t border-slate-200 py-5 text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400 sm:flex-row sm:items-center sm:justify-between">
            <span>Research dashboard only. Not financial advice.</span>
            <span className="inline-flex items-center gap-2">
              <WalletCards size={14} /> Backend: FastAPI • Frontend: Vite
            </span>
          </footer>
        </div>
      </main>
    </div>
  );
}
