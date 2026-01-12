# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Binance cryptocurrency trading bot implementing a StochRSI + Volume momentum reversal strategy for spot trading. The bot trades LONG positions on liquid pairs (BTCUSDT, ETHUSDT) using 15-minute timeframes.

## Architecture

```
Binance API
     │
Market Data (WebSocket) ← Candle streaming
     │
Indicator Calculation   ← StochRSI, Volume MA, EMA200
     │
Strategy Logic          ← Signal generation at candle close only
     │
Risk Manager            ← Position sizing, stop loss, max trades
     │
Order Executor          ← Market/limit orders with fill handling
```

## Tech Stack

- **Language**: Python
- **Libraries**: python-binance, pandas, pandas-ta (or ta), numpy, websockets
- **Database**: SQLite or PostgreSQL for trade logging

## Strategy Rules

### Entry Conditions (ALL must be true at candle close)
- Previous candle: StochRSI %K < %D and %K ≤ 20
- Current candle: %K crosses above %D and %K ≤ 30
- Volume > 1.5 × 20-period Volume SMA
- Close price > 200 EMA (trend filter)

### Indicator Parameters
- RSI Length: 14
- Stochastic Length: 14
- %K/%D Smoothing: 3
- Volume SMA: 20 periods
- EMA: 200 periods

### Risk Management
- Risk per trade: 0.5-1% of account
- Stop loss: Lowest low of last 5 candles - 0.1% buffer
- Take profit: 2× risk (1:2 R:R)
- Max open positions: 1 per pair
- Max trades per day: 4
- Cooldown after loss: 2 candles

### Exit Rules
- Fixed TP at 1:2 R:R, OR
- Early exit if StochRSI %K crosses below %D above 70

## Key Implementation Notes

- Evaluate signals only after candle close (never mid-candle)
- Maintain rolling window of ~100 candles for indicator calculation
- Use WebSocket for live data (REST for historical backfill)
- Log all signals, indicator values, orders, and PnL
- Must backtest before live trading (use backtrader, vectorbt, or custom)
- Paper trade on Binance testnet for 1-2 weeks minimum

## API Configuration

- Enable Read and Trade permissions
- Never enable withdrawal permissions
- Store credentials securely (environment variables, not in code)
