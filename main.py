import argparse
import sys
from datetime import datetime

from config import settings
from src.data.fetcher import fetch_klines_for_backtest, get_all_usdt_symbols
from src.backtest.engine import BacktestEngine, print_backtest_report, BacktestResult
from database.models import init_database, log_backtest_run


def run_backtest(symbol: str, start_date: str, end_date: str = None):
    """Run a backtest for a given symbol and date range."""
    print(f"Fetching historical data for {symbol}...")
    print(f"Interval: {settings.TIMEFRAME}")
    print(f"Start: {start_date}")
    print(f"End: {end_date or 'now'}")

    try:
        df = fetch_klines_for_backtest(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date
        )
    except Exception as e:
        print(f"Error fetching data: {e}")
        print("\nMake sure you have valid API credentials in .env file")
        print("For backtesting, you can use read-only API access")
        sys.exit(1)

    print(f"Loaded {len(df)} candles")

    if len(df) < 250:
        print("Warning: Less than 250 candles loaded. Results may not be reliable.")

    engine = BacktestEngine(initial_capital=settings.INITIAL_CAPITAL)
    result = engine.run(df, symbol)

    print_backtest_report(result)

    # Log to database
    log_backtest_run(
        symbol=result.symbol,
        start_date=result.start_date,
        end_date=result.end_date,
        initial_capital=result.initial_capital,
        final_capital=result.final_capital,
        total_trades=result.total_trades,
        winning_trades=result.winning_trades,
        losing_trades=result.losing_trades,
        win_rate=result.win_rate,
        profit_factor=result.profit_factor,
        max_drawdown_pct=result.max_drawdown_pct
    )
    print("\nBacktest results saved to database.")

    return result


def run_scan(start_date: str, end_date: str = None, min_volume: float = 10_000_000, top_n: int = 20):
    """Scan all USDT pairs and rank by backtest performance."""
    print("Fetching all USDT trading pairs from Binance...")
    symbols = get_all_usdt_symbols(min_volume_usdt=min_volume)
    print(f"Found {len(symbols)} pairs with 24h volume >= ${min_volume:,.0f}")
    print(f"Running backtests from {start_date} to {end_date or 'now'}...\n")

    results: list[BacktestResult] = []
    failed: list[str] = []

    for i, symbol in enumerate(symbols, 1):
        print(f"[{i}/{len(symbols)}] {symbol}...", end=" ", flush=True)

        try:
            df = fetch_klines_for_backtest(
                symbol=symbol,
                start_date=start_date,
                end_date=end_date
            )

            if len(df) < 250:
                print("skipped (insufficient data)")
                continue

            engine = BacktestEngine(initial_capital=settings.INITIAL_CAPITAL)
            result = engine.run(df, symbol)
            results.append(result)

            # Log to database
            log_backtest_run(
                symbol=result.symbol,
                start_date=result.start_date,
                end_date=result.end_date,
                initial_capital=result.initial_capital,
                final_capital=result.final_capital,
                total_trades=result.total_trades,
                winning_trades=result.winning_trades,
                losing_trades=result.losing_trades,
                win_rate=result.win_rate,
                profit_factor=result.profit_factor,
                max_drawdown_pct=result.max_drawdown_pct
            )

            status = "+"
            if result.total_trades == 0:
                status = "no trades"
            elif result.profit_factor < 1:
                status = "-"

            print(f"{status} ({result.total_trades} trades, PF: {result.profit_factor:.2f})")

        except Exception as e:
            print(f"error: {e}")
            failed.append(symbol)

    # Filter results with trades and sort by profit factor
    valid_results = [r for r in results if r.total_trades >= 5]
    valid_results.sort(key=lambda x: x.profit_factor, reverse=True)

    # Print summary
    print("\n" + "=" * 80)
    print("SCAN RESULTS - TOP CANDIDATES")
    print("=" * 80)
    print(f"{'Rank':<5} {'Symbol':<12} {'Trades':<8} {'Win%':<8} {'PF':<8} {'PnL%':<10} {'MaxDD%':<8} {'Pass'}")
    print("-" * 80)

    for i, r in enumerate(valid_results[:top_n], 1):
        passes = (
            r.win_rate >= 40 and
            r.profit_factor >= 1.6 and
            r.max_drawdown_pct < 15
        )
        pass_str = "YES" if passes else "no"

        print(f"{i:<5} {r.symbol:<12} {r.total_trades:<8} {r.win_rate:<8.1f} {r.profit_factor:<8.2f} {r.total_pnl_pct:<10.1f} {r.max_drawdown_pct:<8.1f} {pass_str}")

    print("=" * 80)

    # Summary stats
    passing = [r for r in valid_results if r.win_rate >= 40 and r.profit_factor >= 1.6 and r.max_drawdown_pct < 15]
    print(f"\nTotal scanned: {len(symbols)}")
    print(f"With valid data: {len(results)}")
    print(f"With 5+ trades: {len(valid_results)}")
    print(f"Passing all criteria: {len(passing)}")

    if passing:
        print("\nPASSING SYMBOLS:")
        for r in passing:
            print(f"  {r.symbol}: PF={r.profit_factor:.2f}, WR={r.win_rate:.1f}%, DD={r.max_drawdown_pct:.1f}%")

    if failed:
        print(f"\nFailed to fetch: {', '.join(failed[:10])}" + ("..." if len(failed) > 10 else ""))


def main():
    parser = argparse.ArgumentParser(
        description="Binance Trading Bot - StochRSI + Volume Strategy"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Backtest command
    backtest_parser = subparsers.add_parser("backtest", help="Run a backtest")
    backtest_parser.add_argument(
        "--symbol", "-s",
        default="BTCUSDT",
        help="Trading pair symbol (default: BTCUSDT)"
    )
    backtest_parser.add_argument(
        "--start", "-f",
        default="2024-01-01",
        help="Start date for backtest (default: 2024-01-01)"
    )
    backtest_parser.add_argument(
        "--end", "-t",
        default=None,
        help="End date for backtest (default: now)"
    )

    # Scan command
    scan_parser = subparsers.add_parser("scan", help="Scan all USDT pairs and rank by performance")
    scan_parser.add_argument(
        "--start", "-f",
        default="2024-01-01",
        help="Start date for backtest (default: 2024-01-01)"
    )
    scan_parser.add_argument(
        "--end", "-t",
        default=None,
        help="End date for backtest (default: now)"
    )
    scan_parser.add_argument(
        "--min-volume", "-v",
        type=float,
        default=100_000,
        help="Minimum 24h volume in USDT (default: 100000)"
    )
    scan_parser.add_argument(
        "--top", "-n",
        type=int,
        default=20,
        help="Number of top results to display (default: 20)"
    )

    args = parser.parse_args()

    # Initialize database
    init_database()

    if args.command == "backtest":
        run_backtest(args.symbol, args.start, args.end)
    elif args.command == "scan":
        run_scan(args.start, args.end, args.min_volume, args.top)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
