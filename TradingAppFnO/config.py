"""
Configuration module for the Algo Trading App.
Loads settings from .env and provides trading parameters.
"""
import os
from dotenv import load_dotenv

load_dotenv()


# ── Angel One SmartAPI Credentials ──────────────────────────────────────────
ANGEL_API_KEY = os.getenv("ANGEL_API_KEY", "")
ANGEL_CLIENT_ID = os.getenv("ANGEL_CLIENT_ID", "")
ANGEL_PASSWORD = os.getenv("ANGEL_PASSWORD", "")
ANGEL_TOTP_SECRET = os.getenv("ANGEL_TOTP_SECRET", "")

# ── Trading Parameters ──────────────────────────────────────────────────────
LIVE_TRADING = os.getenv("LIVE_TRADING", "false").lower() == "true"
MAX_POSITIONS = int(os.getenv("MAX_POSITIONS", "3"))
CAPITAL_PER_TRADE = float(os.getenv("CAPITAL_PER_TRADE", "10000"))
STOP_LOSS_PERCENT = float(os.getenv("STOP_LOSS_PERCENT", "20"))

# ── Technical Indicator Parameters ──────────────────────────────────────────
EMA_SHORT_PERIOD = 9       # Short EMA for crossover
EMA_LONG_PERIOD = 21       # Long EMA for crossover
RSI_PERIOD = 14            # RSI lookback period
RSI_BULLISH_THRESHOLD = 50 # RSI above this = bullish momentum
RSI_BEARISH_THRESHOLD = 50 # RSI below this = bearish momentum
CANDLE_COUNT = 50          # Number of historical candles to fetch
CANDLE_INTERVAL = "FIVE_MINUTE"  # SmartAPI candle interval

# ── Stock Scanner Parameters ────────────────────────────────────────────────
SCANNER_TOP_N = 5          # Top N bullish/bearish stocks to consider
BULLISH_RSI_MIN = 55       # Min RSI for bullish stocks
BEARISH_RSI_MAX = 45       # Max RSI for bearish stocks
WEIGHT_EMA = 0.4           # Weight for EMA crossover in composite score
WEIGHT_RSI = 0.3           # Weight for RSI in composite score
WEIGHT_CHANGE = 0.3        # Weight for % change in composite score

# ── Market Depth Parameters ─────────────────────────────────────────────────
DEPTH_RATIO_THRESHOLD = 1.2  # Buy/Sell ratio must exceed this for confirmation

# ── Options Selection Parameters ────────────────────────────────────────────
STRIKE_OFFSET = 0          # 0 = ATM, 1 = 1 OTM, -1 = 1 ITM
MIN_OPEN_INTEREST = 100    # Minimum OI for contract selection

# ── App Configuration ───────────────────────────────────────────────────────
FLASK_PORT = int(os.getenv("FLASK_PORT", "5000"))
SCAN_INTERVAL_MINUTES = int(os.getenv("SCAN_INTERVAL_MINUTES", "5"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# ── Exchange Constants ──────────────────────────────────────────────────────
NSE_EXCHANGE = "NSE"
NFO_EXCHANGE = "NFO"
NIFTY_SYMBOL = "NIFTY"
NIFTY_TOKEN = "99926000"   # Angel One token for NIFTY 50 index
