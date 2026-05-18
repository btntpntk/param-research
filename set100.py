"""User-provided SET100 universe.

Replace TICKERS with the real list. SECTORS is optional.
"""

TICKERS: list[str] = [
    "PTT.BK",
    "CPALL.BK",
    "ADVANC.BK",
    "AOT.BK",
    "BBL.BK",
]

SECTORS: dict[str, str] | None = {
    "PTT.BK": "Energy",
    "CPALL.BK": "Consumer Staples",
    "ADVANC.BK": "Communications",
    "AOT.BK": "Industrials",
    "BBL.BK": "Financials",
}
