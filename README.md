# Crypto Market Regime

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-10B981.svg)

Detects trend, range, and high-volatility stress regimes in crypto markets from public daily candles.

## Features

- Classifies every daily bar into `TREND_UP`, `TREND_DOWN`, `RANGE`, or `HIGH_VOL_STRESS`.
- Combines 20-day annualized realized volatility percentile, 20/50 EMA trend spread, Kaufman Efficiency Ratio, and Choppiness Index.
- Empirical next-day regime transition probability matrix and average regime duration analytics.
- Multi-asset CLI scanner with public Binance daily candles and offline synthetic fallback.

## Install

```bash
git clone https://github.com/WillMarischka-Dev/crypto-market-regime.git
cd crypto-market-regime
pip install -r requirements.txt
```

## Quickstart

Run with live public market data (no API keys required):

```bash
python3 -m market_regime --symbols BTCUSDT ETHUSDT SOLUSDT SUIUSDT --days 300
```

Run offline with deterministic synthetic data:

```bash
python3 -m market_regime --offline
```

Run the test suite:

```bash
python3 -m unittest discover -s tests -v
```

## Example Output

```text
=== Crypto Market Regime Report ===
SYMBOL     REGIME                CLOSE  VOL(ann)  VOL_PCT     ER   CHOP  AVG_RUN
--------------------------------------------------------------------------------
BTCUSDT    TREND_DOWN            67.26     31.2%      15%   0.45   45.0     7.7d
ETHUSDT    RANGE                139.03     31.6%       2%   0.10   67.6     9.7d
SOLUSDT    TREND_DOWN           188.12     33.7%      25%   0.48   67.6    13.0d
SUIUSDT    RANGE                331.80     36.2%      49%   0.24   54.7     8.3d
```

## Project Structure

```text
crypto-market-regime/
├── market_regime/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py          # Multi-asset CLI regime report
│   ├── data.py         # Public Binance daily klines + multi-regime synthetic generator
│   └── detector.py     # Regime classifier, summary & transition matrix
├── tests/
│   └── test_regime.py
├── requirements.txt
└── LICENSE
```

## How It Works

Each bar is scored on rolling volatility rank (365-day annualized), directional efficiency (`|net move| / path length`), Choppiness Index, and fast/slow EMA spread. High-volatility stress overrides directional labels when realized volatility enters its upper rolling percentile, helping strategies throttle exposure during turbulent tape.

## Disclaimer

Educational/research software. Not financial advice.
