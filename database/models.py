import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).parent / "trades.db"


def get_connection() -> sqlite3.Connection:
    """Get a database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    """Initialize the database schema."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            entry_time TEXT NOT NULL,
            entry_price REAL NOT NULL,
            stop_loss REAL NOT NULL,
            take_profit REAL NOT NULL,
            position_size REAL NOT NULL,
            exit_time TEXT,
            exit_price REAL,
            exit_reason TEXT,
            pnl REAL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS backtest_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            initial_capital REAL NOT NULL,
            final_capital REAL NOT NULL,
            total_trades INTEGER NOT NULL,
            winning_trades INTEGER NOT NULL,
            losing_trades INTEGER NOT NULL,
            win_rate REAL NOT NULL,
            profit_factor REAL NOT NULL,
            max_drawdown_pct REAL NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def log_trade(
    symbol: str,
    entry_time: datetime,
    entry_price: float,
    stop_loss: float,
    take_profit: float,
    position_size: float,
    exit_time: Optional[datetime] = None,
    exit_price: Optional[float] = None,
    exit_reason: Optional[str] = None,
    pnl: Optional[float] = None
) -> int:
    """Log a trade to the database."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO trades (
            symbol, entry_time, entry_price, stop_loss, take_profit,
            position_size, exit_time, exit_price, exit_reason, pnl
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        symbol,
        entry_time.isoformat(),
        entry_price,
        stop_loss,
        take_profit,
        position_size,
        exit_time.isoformat() if exit_time else None,
        exit_price,
        exit_reason,
        pnl
    ))

    trade_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return trade_id


def log_backtest_run(
    symbol: str,
    start_date: datetime,
    end_date: datetime,
    initial_capital: float,
    final_capital: float,
    total_trades: int,
    winning_trades: int,
    losing_trades: int,
    win_rate: float,
    profit_factor: float,
    max_drawdown_pct: float
) -> int:
    """Log a backtest run to the database."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO backtest_runs (
            symbol, start_date, end_date, initial_capital, final_capital,
            total_trades, winning_trades, losing_trades, win_rate,
            profit_factor, max_drawdown_pct
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        symbol,
        start_date.isoformat(),
        end_date.isoformat(),
        initial_capital,
        final_capital,
        total_trades,
        winning_trades,
        losing_trades,
        win_rate,
        profit_factor,
        max_drawdown_pct
    ))

    run_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return run_id


def get_recent_trades(symbol: str = None, limit: int = 10) -> list[dict]:
    """Get recent trades from the database."""
    conn = get_connection()
    cursor = conn.cursor()

    if symbol:
        cursor.execute(
            "SELECT * FROM trades WHERE symbol = ? ORDER BY created_at DESC LIMIT ?",
            (symbol, limit)
        )
    else:
        cursor.execute(
            "SELECT * FROM trades ORDER BY created_at DESC LIMIT ?",
            (limit,)
        )

    trades = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return trades


def get_backtest_history(limit: int = 10) -> list[dict]:
    """Get recent backtest runs."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM backtest_runs ORDER BY created_at DESC LIMIT ?",
        (limit,)
    )

    runs = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return runs
