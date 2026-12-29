"""Stock market analyser: quotes, moves and simple technicals from Yahoo Finance.

One tool, `stock`:
  query  — a company ("Reliance", "TCS"), a ticker ("RELIANCE.NS", "AAPL") or an index
           ("Nifty 50", "Sensex", "Bank Nifty").
  detail — "quote" (default: price, change, range, volume, 52-week band)
           or "analysis" (adds 1m/6m/1y returns, 20/50/200-day averages, RSI(14), trend).

Free Yahoo endpoints, no key. Indian names map to the NSE (.NS) ticker first; anything
unrecognised goes through Yahoo's search. The answer is data, never a recommendation.
"""

from __future__ import annotations

import logging
import math
from typing import Any

import httpx

logger = logging.getLogger(__name__)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "stock",
            "description": (
                "Look up a stock or market index and analyse it: price, day change, 52-week "
                "range, volume, and with detail='analysis' the 1/6/12-month returns, the "
                "20/50/200-day averages, RSI(14) and the trend. Use it whenever the user asks "
                "about a share price, a company's stock, Nifty, Sensex or the market."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Company name, ticker or index, e.g. Reliance, TCS, AAPL, Nifty 50",
                    },
                    "detail": {
                        "type": "string",
                        "enum": ["quote", "analysis"],
                        "description": "quote (default) or analysis",
                    },
                },
                "required": ["query"],
            },
        },
    },
]
NAMES = {t["function"]["name"] for t in TOOLS}

# The names people actually say, mapped to the NSE ticker. Anything else goes to search.
_ALIASES: dict[str, str] = {
    "nifty": "^NSEI",
    "nifty 50": "^NSEI",
    "nifty50": "^NSEI",
    "bank nifty": "^NSEBANK",
    "banknifty": "^NSEBANK",
    "sensex": "^BSESN",
    "bse": "^BSESN",
    "dow": "^DJI",
    "dow jones": "^DJI",
    "s&p 500": "^GSPC",
    "s&p500": "^GSPC",
    "nasdaq": "^IXIC",
    "reliance": "RELIANCE.NS",
    "tcs": "TCS.NS",
    "infosys": "INFY.NS",
    "infy": "INFY.NS",
    "hdfc bank": "HDFCBANK.NS",
    "hdfcbank": "HDFCBANK.NS",
    "icici": "ICICIBANK.NS",
    "icici bank": "ICICIBANK.NS",
    "sbi": "SBIN.NS",
    "state bank": "SBIN.NS",
    "bharti airtel": "BHARTIARTL.NS",
    "airtel": "BHARTIARTL.NS",
    "itc": "ITC.NS",
    "l&t": "LT.NS",
    "larsen": "LT.NS",
    "hul": "HINDUNILVR.NS",
    "hindustan unilever": "HINDUNILVR.NS",
    "kotak": "KOTAKBANK.NS",
    "axis bank": "AXISBANK.NS",
    "maruti": "MARUTI.NS",
    "sun pharma": "SUNPHARMA.NS",
    "tata motors": "TATAMOTORS.NS",
    "wipro": "WIPRO.NS",
    "hcl tech": "HCLTECH.NS",
    "hcltech": "HCLTECH.NS",
    "asian paints": "ASIANPAINT.NS",
    "titan": "TITAN.NS",
    "bajaj finance": "BAJFINANCE.NS",
    "adani": "ADANIENT.NS",
    "adani enterprises": "ADANIENT.NS",
    "ongc": "ONGC.NS",
    "ntpc": "NTPC.NS",
    "power grid": "POWERGRID.NS",
    "coal india": "COALINDIA.NS",
    "tata steel": "TATASTEEL.NS",
    "jsw steel": "JSWSTEEL.NS",
    "ultratech": "ULTRACEMCO.NS",
    "nestle": "NESTLEIND.NS",
    "tech mahindra": "TECHM.NS",
    "grasim": "GRASIM.NS",
    "m&m": "M&M.NS",
    "mahindra": "M&M.NS",
    "indusind": "INDUSINDBK.NS",
    "hero": "HEROMOTOCO.NS",
    "hero motocorp": "HEROMOTOCO.NS",
    "bajaj auto": "BAJAJ-AUTO.NS",
    "cipla": "CIPLA.NS",
    "dr reddy": "DRREDDY.NS",
    "divis": "DIVISLAB.NS",
    "divis lab": "DIVISLAB.NS",
    "eicher": "EICHERMOT.NS",
    "apollo hospitals": "APOLLOHOSP.NS",
    "britannia": "BRITANNIA.NS",
    "hdfc life": "HDFCLIFE.NS",
    "sbi life": "SBILIFE.NS",
    "vedanta": "VEDL.NS",
    "hindalco": "HINDALCO.NS",
    "bpcl": "BPCL.NS",
    "ioc": "IOC.NS",
    "apple": "AAPL",
    "microsoft": "MSFT",
    "google": "GOOGL",
    "alphabet": "GOOGL",
    "amazon": "AMZN",
    "tesla": "TSLA",
    "nvidia": "NVDA",
    "meta": "META",
    "netflix": "NFLX",
}

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36",
    "Accept": "application/json",
}


def _get_json(url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """One GET, JSON back. Kept separate so the tests can replace it."""
    with httpx.Client(timeout=8.0, headers=_HEADERS, follow_redirects=True) as c:
        r = c.get(url, params=params)
        r.raise_for_status()
        return r.json()


def resolve(query: str) -> str | None:
    """A spoken name or ticker -> the Yahoo symbol."""
    q = (query or "").strip().lower()
    if not q:
        return None
    if q in _ALIASES:
        return _ALIASES[q]
    if q.upper() in {v.upper() for v in _ALIASES.values()}:
        return q.upper()
    # looks like a ticker already: RELIANCE.NS, TCS, AAPL
    if q.isascii() and ("." in q or q.isupper() or len(q) <= 5) and " " not in q:
        up = q.upper()
        if "." in up:
            return up
        try:
            data = _get_json(
                f"https://query1.finance.yahoo.com/v8/finance/chart/{up}.NS", {"range": "1d", "interval": "1d"}
            )
            if data.get("chart", {}).get("result"):
                return f"{up}.NS"
        except Exception:
            pass
        return up
    try:
        data = _get_json(
            "https://query1.finance.yahoo.com/v1/finance/search", {"q": query, "quotesCount": 5, "newsCount": 0}
        )
        for item in data.get("quotes", []):
            sym = str(item.get("symbol") or "")
            if sym and item.get("quoteType") in ("EQUITY", "INDEX", "ETF", None):
                return sym
    except Exception:
        logger.debug("stock search failed", exc_info=True)
    return None


def _sma(values: list[float], n: int) -> float | None:
    if len(values) < n:
        return None
    return sum(values[-n:]) / n


def _rsi(closes: list[float], n: int = 14) -> float | None:
    if len(closes) <= n:
        return None
    gains = losses = 0.0
    for a, b in zip(closes[-n - 1 :], closes[-n:]):
        d = b - a
        if d >= 0:
            gains += d
        else:
            losses -= d
    if losses == 0:
        return 100.0
    rs = (gains / n) / (losses / n)
    return 100 - 100 / (1 + rs)


def _fmt(v: float | None, cur: str) -> str:
    if v is None:
        return "—"
    sign = "₹" if cur == "INR" else "$" if cur == "USD" else ""
    return f"{sign}{v:,.2f}"


def _pct(a: float | None, b: float | None) -> str:
    if a is None or not b:
        return "—"
    p = (a - b) / b * 100
    return f"{p:+.2f}%"


def analyse(symbol: str, detail: str = "quote") -> str:
    """The answer text for one symbol: quote, and with detail='analysis' the technicals."""
    data = _get_json(
        f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}",
        {"range": "1y", "interval": "1d"},
    )
    result = (data.get("chart", {}).get("result") or [None])[0]
    if not result:
        return f"I couldn't find a stock for {symbol}."
    meta = result.get("meta", {})
    cur = str(meta.get("currency") or "")
    name = meta.get("longName") or meta.get("shortName") or symbol
    price = meta.get("regularMarketPrice")
    prev = meta.get("chartPreviousClose") or meta.get("previousClose")
    closes = [float(c) for c in (result.get("indicators", {}).get("quote", [{}])[0].get("close") or []) if c]
    if price is None and closes:
        price = closes[-1]
    if prev is None and len(closes) > 1:
        prev = closes[-2]

    hi52 = meta.get("fiftyTwoWeekHigh") or (max(closes) if closes else None)
    lo52 = meta.get("fiftyTwoWeekLow") or (min(closes) if closes else None)
    vol = meta.get("regularMarketVolume")
    lines = [
        f"{name} ({symbol}): {_fmt(price, cur)} ({_pct(price, prev)} today)",
        f"Day range {_fmt(meta.get('regularMarketDayLow'), cur)} – {_fmt(meta.get('regularMarketDayHigh'), cur)} · "
        f"52-week {_fmt(lo52, cur)} – {_fmt(hi52, cur)}"
        + (f" · volume {vol:,}" if isinstance(vol, (int, float)) else ""),
    ]
    if detail == "analysis" and closes:
        r1m = closes[-21] if len(closes) > 21 else None
        r6m = closes[-126] if len(closes) > 126 else None
        r1y = closes[0] if len(closes) > 1 else None
        sma20, sma50, sma200 = _sma(closes, 20), _sma(closes, 50), _sma(closes, 200)
        rsi = _rsi(closes)
        lines.append(
            f"Returns: 1m {_pct(price, r1m)} · 6m {_pct(price, r6m)} · 1y {_pct(price, r1y)}"
        )
        lines.append(
            f"20-day avg {_fmt(sma20, cur)} · 50-day {_fmt(sma50, cur)} · 200-day {_fmt(sma200, cur)}"
            + (f" · RSI(14) {rsi:.0f}" if rsi is not None else "")
        )
        if price and sma50 and sma200:
            trend = (
                "uptrend (above both averages)"
                if price > sma50 > sma200
                else "downtrend (below both averages)"
                if price < sma50 < sma200
                else "mixed"
            )
            rsi_word = (
                "overbought" if rsi and rsi > 70 else "oversold" if rsi and rsi < 30 else "neutral"
            )
            lines.append(f"Trend: {trend}; momentum {rsi_word}.")
    lines.append("(Market data from Yahoo Finance; not investment advice.)")
    return "\n".join(lines)


def run(name: str, args: dict[str, Any], said: str) -> str:
    if name not in NAMES:
        raise KeyError(name)
    query = str(args.get("query") or args.get("symbol") or "").strip()
    detail = str(args.get("detail") or "quote").strip().lower()
    if not query:
        return "Which stock or index? Say a company name, a ticker, Nifty or Sensex."
    symbol = resolve(query)
    if not symbol:
        return f"I couldn't find a stock called {query}."
    try:
        return analyse(symbol, detail)
    except Exception as e:  # network, unknown symbol, a bad payload
        logger.debug("stock lookup failed for %s", symbol, exc_info=True)
        return f"I couldn't get market data for {query} right now ({type(e).__name__})."
