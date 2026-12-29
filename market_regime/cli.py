"""CLI regime report across one or more crypto symbols."""

from __future__ import annotations

import argparse
from .data import fetch_binance_daily, generate_multi_regime_ohlcv
from .detector import classify_regimes, regime_summary


def run_cli(argv: list[str] | None = None) -> str:
    parser = argparse.ArgumentParser(description="Crypto market regime CLI report.")
    parser.add_argument(
        "--symbols",
        nargs="+",
        default=["BTCUSDT", "ETHUSDT", "SOLUSDT", "SUIUSDT"],
        help="Symbols to scan",
    )
    parser.add_argument("--days", type=int, default=300, help="Lookback daily candles")
    parser.add_argument("--offline", action="store_true", help="Use deterministic synthetic data")
    args = parser.parse_args(argv)

    lines = [
        "=== Crypto Market Regime Report ===",
        f"{'SYMBOL':<10} {'REGIME':<16} {'CLOSE':>10} {'VOL(ann)':>9} {'VOL_PCT':>8} {'ER':>6} {'CHOP':>6} {'AVG_RUN':>8}",
        "-" * 80,
    ]
    for i, sym in enumerate(args.symbols):
        if args.offline:
            df = generate_multi_regime_ohlcv(days=args.days, seed=11 + i, start_price=50.0 * (i + 1))
        else:
            try:
                df = fetch_binance_daily(sym, days=args.days)
            except Exception:
                df = generate_multi_regime_ohlcv(days=args.days, seed=11 + i, start_price=50.0 * (i + 1))
        classified = classify_regimes(df)
        sm = regime_summary(classified)
        lines.append(
            f"{sym:<10} {sm['latest_regime']:<16} {sm['latest_close']:>10,.2f} "
            f"{sm['realized_vol_ann']*100:>8.1f}% {sm['vol_pct_rank']*100:>7.0f}% "
            f"{sm['efficiency_ratio']:>6.2f} {sm['choppiness']:>6.1f} {sm['avg_regime_days']:>7.1f}d"
        )
    out = "\n".join(lines)
    print(out)
    return out
