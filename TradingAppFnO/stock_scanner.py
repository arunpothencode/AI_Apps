"""
Stock Scanner Module.
Scans all F&O stocks and ranks them by bullish/bearish strength.
"""
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import ta
from loguru import logger

import config


class StockScanner:
    """Scans F&O stocks and identifies the most bullish and bearish ones."""

    def __init__(self, broker, fno_list):
        self.broker = broker
        self.fno_list = fno_list
        self._last_bullish = []
        self._last_bearish = []

    def scan(self, stock_list=None):
        """
        Scan stocks and return top bullish and bearish stocks.
        Returns: (bullish_stocks, bearish_stocks) — each a list of dicts with scores.
        """
        if stock_list is None:
            stock_list = self.fno_list.get_stocks()

        logger.info(f"Scanning {len(stock_list)} F&O stocks...")

        bullish = []
        bearish = []
        scanned = 0

        for symbol in stock_list:
            try:
                result = self._analyze_stock(symbol)
                if result is None:
                    continue

                scanned += 1
                if result["signal"] == "BULLISH":
                    bullish.append(result)
                elif result["signal"] == "BEARISH":
                    bearish.append(result)

            except Exception as e:
                logger.debug(f"Error scanning {symbol}: {e}")
                continue

        # Sort by composite score (descending)
        bullish.sort(key=lambda x: x["score"], reverse=True)
        bearish.sort(key=lambda x: x["score"], reverse=True)

        # Keep top N
        self._last_bullish = bullish[: config.SCANNER_TOP_N]
        self._last_bearish = bearish[: config.SCANNER_TOP_N]

        logger.success(
            f"Scan complete: {scanned} stocks analyzed | "
            f"{len(bullish)} bullish | {len(bearish)} bearish | "
            f"Top {config.SCANNER_TOP_N} selected each"
        )

        return self._last_bullish, self._last_bearish

    def get_last_results(self):
        """Get the last scan results."""
        return self._last_bullish, self._last_bearish

    def _analyze_stock(self, symbol):
        """
        Analyze a single stock using EMA crossover, RSI, and % change.
        Returns dict with signal and composite score, or None if data insufficient.
        """
        # Get NSE token for the stock
        inst = self.fno_list.get_stock_details(symbol)
        if not inst:
            return None

        token = inst.get("token")
        if not token:
            return None

        # Fetch historical candles
        now = datetime.now()
        from_date = (now - timedelta(days=5)).strftime("%Y-%m-%d 09:15")
        to_date = now.strftime("%Y-%m-%d %H:%M")

        candles = self.broker.get_historical_data(
            exchange=config.NSE_EXCHANGE,
            token=token,
            interval=config.CANDLE_INTERVAL,
            from_date=from_date,
            to_date=to_date,
        )

        if candles is None or len(candles) < config.EMA_LONG_PERIOD + 5:
            return None

        # Build DataFrame
        df = pd.DataFrame(
            candles,
            columns=["timestamp", "open", "high", "low", "close", "volume"],
        )
        df["close"] = pd.to_numeric(df["close"], errors="coerce")
        df["open"] = pd.to_numeric(df["open"], errors="coerce")
        df.dropna(subset=["close"], inplace=True)

        if len(df) < config.EMA_LONG_PERIOD + 5:
            return None

        # Calculate indicators
        df["ema_short"] = ta.trend.ema_indicator(
            df["close"], window=config.EMA_SHORT_PERIOD
        )
        df["ema_long"] = ta.trend.ema_indicator(
            df["close"], window=config.EMA_LONG_PERIOD
        )
        df["rsi"] = ta.momentum.rsi(df["close"], window=config.RSI_PERIOD)

        latest = df.iloc[-1]
        ema_short = latest["ema_short"]
        ema_long = latest["ema_long"]
        rsi = latest["rsi"]
        close = latest["close"]

        # Calculate % change from today's open
        today_str = now.strftime("%Y-%m-%d")
        today_data = df[df["timestamp"].str.startswith(today_str)]
        if len(today_data) > 0:
            day_open = today_data.iloc[0]["open"]
            pct_change = ((close - day_open) / day_open) * 100
        else:
            pct_change = 0

        # Determine signal and score
        ema_diff_pct = ((ema_short - ema_long) / ema_long) * 100

        # Normalize components to 0-100 scale
        ema_score = min(max(ema_diff_pct * 10 + 50, 0), 100)  # Center at 50
        rsi_score = rsi  # Already 0-100
        change_score = min(max(pct_change * 10 + 50, 0), 100)  # Center at 50

        # Composite score
        composite = (
            config.WEIGHT_EMA * ema_score
            + config.WEIGHT_RSI * rsi_score
            + config.WEIGHT_CHANGE * change_score
        )

        # Classify signal
        if (
            ema_short > ema_long
            and rsi > config.BULLISH_RSI_MIN
        ):
            signal = "BULLISH"
        elif (
            ema_short < ema_long
            and rsi < config.BEARISH_RSI_MAX
        ):
            signal = "BEARISH"
        else:
            signal = "NEUTRAL"

        if signal == "NEUTRAL":
            return None

        return {
            "symbol": symbol,
            "token": token,
            "signal": signal,
            "score": round(composite, 2),
            "close": round(close, 2),
            "ema_short": round(ema_short, 2),
            "ema_long": round(ema_long, 2),
            "rsi": round(rsi, 2),
            "pct_change": round(pct_change, 2),
        }
