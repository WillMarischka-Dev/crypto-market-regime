"""Public Binance daily candle loader + synthetic multi-regime generator."""

from __future__ import annotations

import numpy as np
import pandas as pd
import requests

BINANCE_KLINES_URL = "https://data-api.binance.vision/api/v3/klines"


def fetch_binance_daily(symbol: str = "BTCUSDT", days: int = 365, timeout: int = 15) -> pd.DataFrame:
    resp = requests.get(
        BINANCE_KLINES_URL,
        params={"symbol": symbol.upper(), "interval": "1d", "limit": min(days, 1000)},
        timeout=timeout,
    )
    resp.raise_for_status()
    rows = resp.json()
    data = [
        {
            "timestamp": pd.to_datetime(int(r[0]), unit="ms", utc=True),
            "open": float(r[1]),
            "high": float(r[2]),
            "low": float(r[3]),
            "close": float(r[4]),
            "volume": float(r[5]),
        }
        for r in rows
    ]
    return pd.DataFrame(data).set_index("timestamp")


def generate_multi_regime_ohlcv(days: int = 360, seed: int = 11, start_price: float = 100.0) -> pd.DataFrame:
    """Create a synthetic OHLCV series that cycles through uptrend, range, stress, and downtrend."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2025-01-01", periods=days, freq="1D", tz="UTC")
    rets = np.zeros(days)
    q = days // 4
    rets[:q] = rng.normal(0.0055, 0.018, size=q)                  # TREND_UP
    rets[q : 2 * q] = rng.normal(0.0, 0.012, size=q)              # RANGE
    rets[2 * q : 3 * q] = rng.normal(-0.001, 0.068, size=q)       # HIGH_VOL_STRESS
    rets[3 * q :] = rng.normal(-0.005, 0.019, size=days - 3 * q)  # TREND_DOWN

    close = start_price * np.exp(np.cumsum(rets))
    open_ = np.roll(close, 1)
    open_[0] = start_price
    wick = np.abs(rng.normal(0.012, 0.005, size=days))
    wick[2 * q : 3 * q] *= 2.5
    high = np.maximum(open_, close) * (1.0 + wick)
    low = np.minimum(open_, close) * np.maximum(0.05, 1.0 - wick)
    volume = rng.lognormal(11.5, 0.4, size=days)
    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": volume},
        index=idx,
    )
