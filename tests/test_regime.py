import unittest
import numpy as np
from market_regime import (
    classify_regimes,
    generate_multi_regime_ohlcv,
    regime_summary,
    transition_matrix,
)
from market_regime.cli import run_cli


class TestMarketRegime(unittest.TestCase):
    def test_detects_multiple_regimes(self):
        df = generate_multi_regime_ohlcv(days=360, seed=11)
        res = classify_regimes(df)
        unique = set(res["regime"].unique())
        self.assertIn("HIGH_VOL_STRESS", unique)
        self.assertTrue("TREND_UP" in unique or "TREND_DOWN" in unique)
        self.assertIn("RANGE", unique)

    def test_transition_matrix_rows_sum_to_one(self):
        df = generate_multi_regime_ohlcv(days=360, seed=21)
        res = classify_regimes(df)
        mat = transition_matrix(res["regime"])
        for row_sum in mat.sum(axis=1):
            if row_sum > 0:
                self.assertAlmostEqual(float(row_sum), 1.0, places=6)

    def test_summary_shares_sum_to_one(self):
        df = generate_multi_regime_ohlcv(days=300, seed=5)
        sm = regime_summary(classify_regimes(df))
        self.assertAlmostEqual(sum(sm["shares"].values()), 1.0, places=6)
        self.assertGreater(sm["avg_regime_days"], 1.0)

    def test_cli_offline(self):
        out = run_cli(["--symbols", "BTCUSDT", "SOLUSDT", "--days", "240", "--offline"])
        self.assertIn("Crypto Market Regime Report", out)
        self.assertIn("BTCUSDT", out)
        self.assertIn("SOLUSDT", out)


if __name__ == "__main__":
    unittest.main()
