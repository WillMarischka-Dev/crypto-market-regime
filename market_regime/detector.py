"""Rule-based market regime classification from OHLCV candles."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd

REGIME_LABELS = ("TREND_UP", "TREND_DOWN", "RANGE", "HIGH_VOL_STRESS")


@dataclass(frozen=True)
class RegimeConfig:
    vol_window: int = 20
    vol_rank_window: int = 120
    vol_stress_pct: float = 0.85
    ema_fast: int = 20
    ema_slow: int = 50
    er_window: int = 20
    er_trend_threshold: float = 0.30
    chop_window: int = 14


def _atr(df: pd.DataFrame, period: int) -> pd.Series:
    prev_close = df["close"].shift(1)
    tr = pd.concat(
        [
            df["high"] - df["low"],
            (df["high"] - prev_close).abs(),
            (df["low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return tr.rolling(period, min_periods=period).mean()


def _efficiency_ratio(close: pd.Series, window: int) -> pd.Series:
    """Kaufman Efficiency Ratio: |net change| / sum(|bar changes|) in [0, 1]."""
    net = (close - close.shift(window)).abs()
    path = close.diff().abs().rolling(window, min_periods=window).sum()
    return (net / path.replace(0.0, np.nan)).clip(0.0, 1.0)


def _choppiness_index(df: pd.DataFrame, window: int) -> pd.Series:
    """Choppiness Index (0-100); higher values mean range-bound market."""
    tr_sum = _atr(df, 1).rolling(window, min_periods=window).sum()
    hi = df["high"].rolling(window, min_periods=window).max()
    lo = df["low"].rolling(window, min_periods=window).min()
    span = (hi - lo).replace(0.0, np.nan)
    return 100.0 * np.log10((tr_sum / span).clip(lower=1e-9)) / np.log10(window)


def classify_regimes(df: pd.DataFrame, config: RegimeConfig | None = None) -> pd.DataFrame:
    """Classify each bar into TREND_UP, TREND_DOWN, RANGE, or HIGH_VOL_STRESS."""
    cfg = config or RegimeConfig()
    out = df[["close"]].copy()
    log_ret = np.log(df["close"] / df["close"].shift(1))
    out["realized_vol"] = log_ret.rolling(cfg.vol_window).std() * np.sqrt(365.0)
    out["vol_pct_rank"] = (
        out["realized_vol"]
        .rolling(cfg.vol_rank_window, min_periods=cfg.vol_window)
        .apply(lambda x: float(np.mean(x <= x[-1])), raw=True)
    )
    out["ema_fast"] = df["close"].ewm(span=cfg.ema_fast, adjust=False).mean()
    out["ema_slow"] = df["close"].ewm(span=cfg.ema_slow, adjust=False).mean()
    out["trend_spread"] = (out["ema_fast"] - out["ema_slow"]) / out["ema_slow"].replace(0.0, np.nan)
    out["efficiency_ratio"] = _efficiency_ratio(df["close"], cfg.er_window)
    out["choppiness"] = _choppiness_index(df, cfg.chop_window)

    regime = np.full(len(df), "RANGE", dtype=object)
    is_stress = out["vol_pct_rank"] >= cfg.vol_stress_pct
    is_trend = (out["efficiency_ratio"] >= cfg.er_trend_threshold) | (out["choppiness"] < 42.0)
    is_up = out["trend_spread"] > 0.01
    is_down = out["trend_spread"] < -0.01

    regime = np.where(is_trend & is_up, "TREND_UP", regime)
    regime = np.where(is_trend & is_down, "TREND_DOWN", regime)
    regime = np.where(is_stress, "HIGH_VOL_STRESS", regime)
    out["regime"] = regime
    return out


def transition_matrix(regimes: pd.Series) -> pd.DataFrame:
    """Empirical next-day regime transition probabilities."""
    prev = regimes.iloc[:-1].to_numpy()
    nxt = regimes.iloc[1:].to_numpy()
    mat = pd.crosstab(
        pd.Series(prev, name="from"),
        pd.Series(nxt, name="to"),
        normalize="index",
    )
    return mat.reindex(index=REGIME_LABELS, columns=REGIME_LABELS, fill_value=0.0)


def regime_summary(classified: pd.DataFrame) -> dict[str, object]:
    """Summarize current regime, time share, and average run length."""
    s = classified["regime"]
    shares = {k: float((s == k).mean()) for k in REGIME_LABELS}
    run_ids = (s != s.shift(1)).cumsum()
    run_lengths = s.groupby(run_ids).size()
    last = classified.iloc[-1]
    return {
        "latest_regime": str(last["regime"]),
        "latest_close": float(last["close"]),
        "realized_vol_ann": float(last["realized_vol"]) if pd.notna(last["realized_vol"]) else 0.0,
        "vol_pct_rank": float(last["vol_pct_rank"]) if pd.notna(last["vol_pct_rank"]) else 0.0,
        "efficiency_ratio": float(last["efficiency_ratio"]) if pd.notna(last["efficiency_ratio"]) else 0.0,
        "choppiness": float(last["choppiness"]) if pd.notna(last["choppiness"]) else 0.0,
        "avg_regime_days": float(run_lengths.mean()),
        "shares": shares,
    }
