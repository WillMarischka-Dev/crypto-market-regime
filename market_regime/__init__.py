"""Crypto market regime detector: trend, range, and high-volatility stress."""

from .detector import RegimeConfig, classify_regimes, regime_summary, transition_matrix
from .data import fetch_binance_daily, generate_multi_regime_ohlcv

__all__ = [
    "RegimeConfig",
    "classify_regimes",
    "regime_summary",
    "transition_matrix",
    "fetch_binance_daily",
    "generate_multi_regime_ohlcv",
]
