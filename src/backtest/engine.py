import pandas as pd
from dataclasses import dataclass, field
from typing import Optional
from config import settings
from src.indicators.technical import add_all_indicators
from src.strategy.stochrsi_volume import generate_signals
from src.risk.manager import (
    RiskManager,
    calculate_stop_loss,
    calculate_take_profit,
    calculate_position_size
)


@dataclass
class Trade:
    """Represents a single trade."""
    symbol: str
    entry_time: pd.Timestamp
    entry_price: float
    stop_loss: float
    take_profit: float
    position_size: float
    exit_time: Optional[pd.Timestamp] = None
    exit_price: Optional[float] = None
    exit_reason: Optional[str] = None
    pnl: float = 0.0


@dataclass
class BacktestResult:
    """Results from a backtest run."""
    symbol: str
    start_date: pd.Timestamp
    end_date: pd.Timestamp
    initial_capital: float
    final_capital: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    total_pnl: float
    total_pnl_pct: float
    win_rate: float
    profit_factor: float
    max_drawdown: float
    max_drawdown_pct: float
    trades: list = field(default_factory=list)


class BacktestEngine:
    """Backtesting engine for the StochRSI + Volume strategy."""

    def __init__(self, initial_capital: float = None):
        self.initial_capital = initial_capital or settings.INITIAL_CAPITAL
        self.trades: list[Trade] = []
        self.equity_curve: list[float] = []

    def run(self, df: pd.DataFrame, symbol: str) -> BacktestResult:
        """
        Run backtest on historical data.

        Args:
            df: DataFrame with OHLCV data (timestamp index)
            symbol: Trading pair symbol

        Returns:
            BacktestResult with performance metrics
        """
        # Add indicators
        df = add_all_indicators(
            df,
            rsi_length=settings.RSI_LENGTH,
            stoch_length=settings.STOCH_LENGTH,
            k_smooth=settings.STOCH_K_SMOOTH,
            d_smooth=settings.STOCH_D_SMOOTH,
            ema_period=settings.EMA_PERIOD,
            volume_sma_period=settings.VOLUME_SMA_PERIOD
        )

        # Generate signals
        df = generate_signals(df)

        # Initialize risk manager
        risk_manager = RiskManager(self.initial_capital)
        self.trades = []
        self.equity_curve = [self.initial_capital]

        current_trade: Optional[Trade] = None

        for i in range(len(df)):
            row = df.iloc[i]
            timestamp = df.index[i]

            risk_manager.tick()

            # Check if we have an open position
            if current_trade is not None:
                # Check stop loss
                if row["low"] <= current_trade.stop_loss:
                    current_trade.exit_time = timestamp
                    current_trade.exit_price = current_trade.stop_loss
                    current_trade.exit_reason = "stop_loss"
                    pnl = risk_manager.close_position(
                        symbol, current_trade.stop_loss, is_loss=True
                    )
                    current_trade.pnl = pnl
                    self.trades.append(current_trade)
                    current_trade = None

                # Check take profit
                elif row["high"] >= current_trade.take_profit:
                    current_trade.exit_time = timestamp
                    current_trade.exit_price = current_trade.take_profit
                    current_trade.exit_reason = "take_profit"
                    pnl = risk_manager.close_position(
                        symbol, current_trade.take_profit, is_loss=False
                    )
                    current_trade.pnl = pnl
                    self.trades.append(current_trade)
                    current_trade = None

                # Check early exit signal
                elif row["exit_signal"] == 1:
                    current_trade.exit_time = timestamp
                    current_trade.exit_price = row["close"]
                    current_trade.exit_reason = "exit_signal"
                    is_loss = row["close"] < current_trade.entry_price
                    pnl = risk_manager.close_position(symbol, row["close"], is_loss=is_loss)
                    current_trade.pnl = pnl
                    self.trades.append(current_trade)
                    current_trade = None

            # Check for new entry signal (only if no open position)
            elif row["signal"] == 1 and risk_manager.can_open_trade(symbol):
                entry_price = row["close"]
                stop_loss = calculate_stop_loss(df, i, entry_price)
                take_profit = calculate_take_profit(entry_price, stop_loss)
                position_size = calculate_position_size(
                    risk_manager.balance, entry_price, stop_loss
                )

                if position_size > 0:
                    current_trade = Trade(
                        symbol=symbol,
                        entry_time=timestamp,
                        entry_price=entry_price,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        position_size=position_size
                    )
                    risk_manager.open_position(
                        symbol, entry_price, stop_loss, take_profit, position_size
                    )

            self.equity_curve.append(risk_manager.balance)

        # Close any remaining open position at last price
        if current_trade is not None:
            last_row = df.iloc[-1]
            current_trade.exit_time = df.index[-1]
            current_trade.exit_price = last_row["close"]
            current_trade.exit_reason = "end_of_data"
            is_loss = last_row["close"] < current_trade.entry_price
            pnl = risk_manager.close_position(symbol, last_row["close"], is_loss=is_loss)
            current_trade.pnl = pnl
            self.trades.append(current_trade)

        return self._calculate_results(df, symbol, risk_manager)

    def _calculate_results(
        self,
        df: pd.DataFrame,
        symbol: str,
        risk_manager: RiskManager
    ) -> BacktestResult:
        """Calculate backtest performance metrics."""
        winning_trades = [t for t in self.trades if t.pnl > 0]
        losing_trades = [t for t in self.trades if t.pnl <= 0]

        total_wins = sum(t.pnl for t in winning_trades)
        total_losses = abs(sum(t.pnl for t in losing_trades))

        profit_factor = total_wins / total_losses if total_losses > 0 else float("inf")

        # Calculate max drawdown
        peak = self.initial_capital
        max_drawdown = 0.0
        for equity in self.equity_curve:
            if equity > peak:
                peak = equity
            drawdown = peak - equity
            if drawdown > max_drawdown:
                max_drawdown = drawdown

        max_drawdown_pct = max_drawdown / self.initial_capital * 100

        total_pnl = risk_manager.balance - self.initial_capital
        total_pnl_pct = total_pnl / self.initial_capital * 100
        win_rate = len(winning_trades) / len(self.trades) * 100 if self.trades else 0

        return BacktestResult(
            symbol=symbol,
            start_date=df.index[0],
            end_date=df.index[-1],
            initial_capital=self.initial_capital,
            final_capital=risk_manager.balance,
            total_trades=len(self.trades),
            winning_trades=len(winning_trades),
            losing_trades=len(losing_trades),
            total_pnl=total_pnl,
            total_pnl_pct=total_pnl_pct,
            win_rate=win_rate,
            profit_factor=profit_factor,
            max_drawdown=max_drawdown,
            max_drawdown_pct=max_drawdown_pct,
            trades=self.trades
        )


def print_backtest_report(result: BacktestResult):
    """Print a formatted backtest report."""
    print("\n" + "=" * 50)
    print(f"BACKTEST REPORT: {result.symbol}")
    print("=" * 50)
    print(f"Period: {result.start_date.date()} to {result.end_date.date()}")
    print(f"Initial Capital: ${result.initial_capital:,.2f}")
    print(f"Final Capital: ${result.final_capital:,.2f}")
    print("-" * 50)
    print(f"Total PnL: ${result.total_pnl:,.2f} ({result.total_pnl_pct:.2f}%)")
    print(f"Total Trades: {result.total_trades}")
    print(f"Winning Trades: {result.winning_trades}")
    print(f"Losing Trades: {result.losing_trades}")
    print(f"Win Rate: {result.win_rate:.2f}%")
    print(f"Profit Factor: {result.profit_factor:.2f}")
    print(f"Max Drawdown: ${result.max_drawdown:,.2f} ({result.max_drawdown_pct:.2f}%)")
    print("=" * 50)

    # Validation against targets
    print("\nSTRATEGY VALIDATION:")
    print(f"  Win Rate >= 40%: {'PASS' if result.win_rate >= 40 else 'FAIL'}")
    print(f"  Profit Factor >= 1.6: {'PASS' if result.profit_factor >= 1.6 else 'FAIL'}")
    print(f"  Max Drawdown < 15%: {'PASS' if result.max_drawdown_pct < 15 else 'FAIL'}")
