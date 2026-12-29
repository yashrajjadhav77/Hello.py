"""Tests for the stock market analyser (the `stock` tool)."""

from __future__ import annotations

from jarvis.server import jarvis_brain as brain
from jarvis.server import stocks


def _chart(price: float = 1500.0, prev: float = 1480.0) -> dict:
    closes = [1000 + i * 5 for i in range(250)]  # a rising year
    closes[-1] = price
    closes[-2] = prev
    return {
        "chart": {
            "result": [
                {
                    "meta": {
                        "currency": "INR",
                        "longName": "Reliance Industries Limited",
                        "regularMarketPrice": price,
                        "chartPreviousClose": prev,
                        "fiftyTwoWeekHigh": max(closes),
                        "fiftyTwoWeekLow": min(closes),
                        "regularMarketVolume": 123456,
                        "regularMarketDayLow": price * 0.99,
                        "regularMarketDayHigh": price * 1.01,
                    },
                    "indicators": {"quote": [{"close": closes}]},
                }
            ]
        }
    }


def test_aliases_resolve_to_nse_tickers(monkeypatch) -> None:
    assert stocks.resolve("Reliance") == "RELIANCE.NS"
    assert stocks.resolve("nifty 50") == "^NSEI"
    assert stocks.resolve("Sensex") == "^BSESN"
    assert stocks.resolve("TCS.NS") == "TCS.NS"


def test_quote_answers_with_price_and_change(monkeypatch) -> None:
    monkeypatch.setattr(stocks, "_get_json", lambda url, params=None: _chart())
    out = stocks.run("stock", {"query": "Reliance"}, "")
    assert "Reliance Industries" in out and "₹1,500.00" in out
    assert "today" in out and "52-week" in out and "not investment advice" in out


def test_analysis_adds_technicals(monkeypatch) -> None:
    monkeypatch.setattr(stocks, "_get_json", lambda url, params=None: _chart())
    out = stocks.run("stock", {"query": "Reliance", "detail": "analysis"}, "")
    assert "Returns:" in out and "20-day avg" in out and "RSI(14)" in out
    assert "Trend:" in out


def test_unknown_query_says_so(monkeypatch) -> None:
    monkeypatch.setattr(stocks, "_get_json", lambda url, params=None: {})
    assert "couldn't find" in stocks.run("stock", {"query": "zzzz"}, "").lower()
    assert "Which stock" in stocks.run("stock", {"query": ""}, "")


def test_network_failure_is_handled(monkeypatch) -> None:
    def boom(url, params=None):
        raise RuntimeError("offline")

    monkeypatch.setattr(stocks, "_get_json", boom)
    out = stocks.run("stock", {"query": "Reliance"}, "")
    assert "couldn't get market data" in out.lower()


def test_the_tool_is_offered() -> None:
    names = {t["function"]["name"] for t in brain._tools()}
    assert "stock" in names
    assert "stock" in brain._guard_prompt()
