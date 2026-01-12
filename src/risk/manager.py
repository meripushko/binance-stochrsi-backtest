import pandas as pd
from config import settings


def calculate_stop_loss(
    df: pd.DataFrame,
    current_index: int,
    entry_price: float,
    lookback: int = None,
    buffer_pct: float = None
) -> float:
    """
    Calculate stop loss based on lowest low of last N candles.

    Args:
        df: DataFrame with OHLCV data
        current_index: Index of current candle
        entry_price: Entry price for the trade
        lookback: Number of candles to look back (default from settings)
        buffer_pct: Buffer percentage below lowest low (default from settings)

    Returns:
        Stop loss price
    """
    lookback = lookback or settings.STOP_LOSS_LOOKBACK
    buffer_pct = buffer_pct or settings.STOP_LOSS_BUFFER

    start_idx = max(0, current_index - lookback + 1)
    lowest_low = df.iloc[start_idx:current_index + 1]["low"].min()

    stop_loss = lowest_low * (1 - buffer_pct)
    return stop_loss


def calculate_take_profit(
    entry_price: float,
    stop_loss: float,
    rr_ratio: float = None
) -> float:
    """
    Calculate take profit based on risk-reward ratio.

    Args:
        entry_price: Entry price for the trade
        stop_loss: Stop loss price
        rr_ratio: Risk-reward ratio (default from settings)

    Returns:
        Take profit price
    """
    rr_ratio = rr_ratio or settings.TAKE_PROFIT_RR
    risk = entry_price - stop_loss
    take_profit = entry_price + (risk * rr_ratio)
    return take_profit


def calculate_position_size(
    account_balance: float,
    entry_price: float,
    stop_loss: float,
    risk_pct: float = None
) -> float:
    """
    Calculate position size based on risk percentage.

    Args:
        account_balance: Current account balance
        entry_price: Entry price for the trade
        stop_loss: Stop loss price
        risk_pct: Risk percentage per trade (default from settings)

    Returns:
        Position size in base currency units
    """
    risk_pct = risk_pct or settings.RISK_PER_TRADE

    risk_amount = account_balance * risk_pct
    risk_per_unit = entry_price - stop_loss

    if risk_per_unit <= 0:
        return 0.0

    position_size = risk_amount / risk_per_unit
    return position_size


class RiskManager:
    """Manages trade risk, cooldowns, and daily limits."""

    def __init__(self, initial_balance: float):
        self.initial_balance = initial_balance
        self.balance = initial_balance
        self.daily_trades = 0
        self.cooldown_remaining = 0
        self.open_positions = {}

    def can_open_trade(self, symbol: str) -> bool:
        """Check if a new trade can be opened."""
        if self.daily_trades >= settings.MAX_TRADES_PER_DAY:
            return False
        if self.cooldown_remaining > 0:
            return False
        if symbol in self.open_positions:
            return False
        return True

    def open_position(
        self,
        symbol: str,
        entry_price: float,
        stop_loss: float,
        take_profit: float,
        position_size: float
    ):
        """Record a new open position."""
        self.open_positions[symbol] = {
            "entry_price": entry_price,
            "stop_loss": stop_loss,
            "take_profit": take_profit,
            "position_size": position_size
        }
        self.daily_trades += 1

    def close_position(self, symbol: str, exit_price: float, is_loss: bool = False):
        """Close a position and update balance."""
        if symbol not in self.open_positions:
            return 0.0

        position = self.open_positions[symbol]
        pnl = (exit_price - position["entry_price"]) * position["position_size"]

        # Deduct trading fees
        fee = (position["entry_price"] + exit_price) * position["position_size"] * settings.TRADING_FEE
        pnl -= fee

        self.balance += pnl
        del self.open_positions[symbol]

        if is_loss:
            self.cooldown_remaining = settings.COOLDOWN_AFTER_LOSS

        return pnl

    def tick(self):
        """Called each candle to decrement cooldown."""
        if self.cooldown_remaining > 0:
            self.cooldown_remaining -= 1

    def reset_daily(self):
        """Reset daily trade counter."""
        self.daily_trades = 0

    def get_stats(self) -> dict:
        """Get current risk manager stats."""
        return {
            "balance": self.balance,
            "initial_balance": self.initial_balance,
            "pnl": self.balance - self.initial_balance,
            "pnl_pct": (self.balance - self.initial_balance) / self.initial_balance * 100,
            "daily_trades": self.daily_trades,
            "cooldown_remaining": self.cooldown_remaining,
            "open_positions": len(self.open_positions)
        }
