import os
from dotenv import load_dotenv

load_dotenv()

# Binance API
BINANCE_API_KEY = os.getenv("BINANCE_API_KEY", "")
BINANCE_API_SECRET = os.getenv("BINANCE_API_SECRET", "")
BINANCE_TESTNET = os.getenv("BINANCE_TESTNET", "false").lower() == "true"

# Trading pairs
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "15m"

# StochRSI parameters
RSI_LENGTH = 14
STOCH_LENGTH = 14
STOCH_K_SMOOTH = 3
STOCH_D_SMOOTH = 3
STOCH_OVERSOLD = 20
STOCH_OVERBOUGHT = 80
STOCH_ENTRY_MAX = 30  # Max K value for entry signal

# Volume filter
VOLUME_SMA_PERIOD = 20
VOLUME_MULTIPLIER = 1.5

# Trend filter
EMA_PERIOD = 200

# Risk management
RISK_PER_TRADE = 0.01  # 1% of account
STOP_LOSS_LOOKBACK = 5  # Candles for lowest low
STOP_LOSS_BUFFER = 0.001  # 0.1% buffer below lowest low
TAKE_PROFIT_RR = 2.0  # Risk:Reward ratio

# Trade limits
MAX_OPEN_POSITIONS_PER_PAIR = 1
MAX_TRADES_PER_DAY = 4
COOLDOWN_AFTER_LOSS = 2  # Candles to wait after a loss

# Backtest settings
INITIAL_CAPITAL = 10000.0
TRADING_FEE = 0.001  # 0.1% per trade (maker/taker)
