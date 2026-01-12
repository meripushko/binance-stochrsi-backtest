import pandas as pd
from datetime import datetime
from binance.client import Client
from config import settings


def get_binance_client() -> Client:
    """Create and return a Binance client."""
    if settings.BINANCE_TESTNET:
        client = Client(
            settings.BINANCE_API_KEY,
            settings.BINANCE_API_SECRET,
            testnet=True
        )
    else:
        client = Client(
            settings.BINANCE_API_KEY,
            settings.BINANCE_API_SECRET
        )
    return client


def fetch_historical_klines(
    symbol: str,
    interval: str,
    start_date: str,
    end_date: str = None
) -> pd.DataFrame:
    """
    Fetch historical kline/candlestick data from Binance.

    Args:
        symbol: Trading pair (e.g., "BTCUSDT")
        interval: Candle interval (e.g., "15m", "1h")
        start_date: Start date string (e.g., "2024-01-01")
        end_date: End date string, defaults to now

    Returns:
        DataFrame with columns: timestamp, open, high, low, close, volume
    """
    client = get_binance_client()

    klines = client.get_historical_klines(
        symbol=symbol,
        interval=interval,
        start_str=start_date,
        end_str=end_date
    )

    df = pd.DataFrame(klines, columns=[
        "timestamp", "open", "high", "low", "close", "volume",
        "close_time", "quote_volume", "trades", "taker_buy_base",
        "taker_buy_quote", "ignore"
    ])

    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
    df["open"] = df["open"].astype(float)
    df["high"] = df["high"].astype(float)
    df["low"] = df["low"].astype(float)
    df["close"] = df["close"].astype(float)
    df["volume"] = df["volume"].astype(float)

    df = df[["timestamp", "open", "high", "low", "close", "volume"]]
    df = df.set_index("timestamp")

    return df


def fetch_klines_for_backtest(
    symbol: str,
    interval: str = None,
    start_date: str = "2024-01-01",
    end_date: str = None
) -> pd.DataFrame:
    """
    Convenience function for fetching backtest data.
    Uses default interval from settings if not specified.
    """
    interval = interval or settings.TIMEFRAME
    return fetch_historical_klines(symbol, interval, start_date, end_date)


def get_all_usdt_symbols(min_volume_usdt: float = 100_000) -> list[str]:
    """
    Get all USDT trading pairs from Binance filtered by 24h volume.

    Args:
        min_volume_usdt: Minimum 24h volume in USDT (default: 100K)

    Returns:
        List of symbol names sorted by volume descending
    """
    client = get_binance_client()

    # Get 24h ticker data for all symbols
    tickers = client.get_ticker()

    usdt_pairs = []
    for ticker in tickers:
        symbol = ticker["symbol"]
        if not symbol.endswith("USDT"):
            continue

        # Skip leveraged tokens and stablecoins
        if any(x in symbol for x in ["UP", "DOWN", "BULL", "BEAR"]):
            continue
        if symbol in ["USDCUSDT", "BUSDUSDT", "TUSDUSDT", "FDUSDUSDT", "USDPUSDT"]:
            continue

        volume_usdt = float(ticker["quoteVolume"])
        if volume_usdt >= min_volume_usdt:
            usdt_pairs.append({
                "symbol": symbol,
                "volume": volume_usdt
            })

    # Sort by volume descending
    usdt_pairs.sort(key=lambda x: x["volume"], reverse=True)

    return [p["symbol"] for p in usdt_pairs]
