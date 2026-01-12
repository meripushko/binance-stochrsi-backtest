import pandas as pd
import numpy as np


def calculate_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """Calculate RSI (Relative Strength Index)."""
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)

    avg_gain = gain.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/period, min_periods=period, adjust=False).mean()

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi


def calculate_stochrsi(
    df: pd.DataFrame,
    rsi_length: int = 14,
    stoch_length: int = 14,
    k_smooth: int = 3,
    d_smooth: int = 3
) -> tuple[pd.Series, pd.Series]:
    """
    Calculate Stochastic RSI.

    Returns:
        tuple: (stoch_k, stoch_d) series
    """
    rsi = calculate_rsi(df["close"], period=rsi_length)

    rsi_min = rsi.rolling(window=stoch_length).min()
    rsi_max = rsi.rolling(window=stoch_length).max()

    stoch_rsi = (rsi - rsi_min) / (rsi_max - rsi_min) * 100
    stoch_rsi = stoch_rsi.replace([np.inf, -np.inf], np.nan)

    stoch_k = stoch_rsi.rolling(window=k_smooth).mean()
    stoch_d = stoch_k.rolling(window=d_smooth).mean()

    return stoch_k, stoch_d


def calculate_ema(df: pd.DataFrame, period: int = 200) -> pd.Series:
    """Calculate Exponential Moving Average."""
    return df["close"].ewm(span=period, adjust=False).mean()


def calculate_volume_sma(df: pd.DataFrame, period: int = 20) -> pd.Series:
    """Calculate Simple Moving Average of volume."""
    return df["volume"].rolling(window=period).mean()


def add_all_indicators(
    df: pd.DataFrame,
    rsi_length: int = 14,
    stoch_length: int = 14,
    k_smooth: int = 3,
    d_smooth: int = 3,
    ema_period: int = 200,
    volume_sma_period: int = 20
) -> pd.DataFrame:
    """
    Add all technical indicators to the dataframe.

    Returns:
        DataFrame with added columns: stoch_k, stoch_d, ema_200, volume_sma
    """
    df = df.copy()

    df["stoch_k"], df["stoch_d"] = calculate_stochrsi(
        df, rsi_length, stoch_length, k_smooth, d_smooth
    )
    df["ema_200"] = calculate_ema(df, ema_period)
    df["volume_sma"] = calculate_volume_sma(df, volume_sma_period)

    return df
