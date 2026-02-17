"""
Market Trend Analyzer Module.
Determines overall market direction (bullish/bearish/neutral) using NIFTY 50 index.
"""
from datetime import datetime, timedelta
from enum import Enum

import numpy as np
import pandas as pd
import ta
from loguru import logger

import config


class MarketTrend(Enum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    NEUTRAL = "NEUTRAL"


class MarketTrendAnalyzer:
    """Analyzes NIFTY 50 index to determine overall market trend."""

    def __init__(self, broker):
        self.broker = broker
        self._last_trend = MarketTrend.NEUTRAL
        self._last_analysis = {}

    def analyze(self):
        """
        Analyze NIFTY 50 and determine market trend.
        Returns: (MarketTrend, dict of analysis details)
        """
        logger.info("Analyzing market trend using NIFTY 50...")

        # Fetch historical candle data for NIFTY 50
        candles = self._fetch_nifty_candles()
        if candles is None or len(candles) < config.EMA_LONG_PERIOD + 5:
            logger.warning("Insufficient NIFTY 50 data, returning NEUTRAL")
            return MarketTrend.NEUTRAL, {"error": "Insufficient data"}

        # Build DataFrame
        df = pd.DataFrame(
            candles,
            columns=["timestamp", "open", "high", "low", "close", "volume"],
        )
        df["close"] = pd.to_numeric(df["close"], errors="coerce")
        df["high"] = pd.to_numeric(df["high"], errors="coerce")
        df["low"] = pd.to_numeric(df["low"], errors="coerce")

        # Calculate EMA crossover
        df["ema_short"] = ta.trend.ema_indicator(
            df["close"], window=config.EMA_SHORT_PERIOD
        )
        df["ema_long"] = ta.trend.ema_indicator(
            df["close"], window=config.EMA_LONG_PERIOD
        )

        # Calculate RSI
        df["rsi"] = ta.momentum.rsi(df["close"], window=config.RSI_PERIOD)

        # Get latest values
        latest = df.iloc[-1]
        prev = df.iloc[-2]

        ema_short = latest["ema_short"]
        ema_long = latest["ema_long"]
        rsi = latest["rsi"]
        close = latest["close"]

        # Determine trend
        ema_bullish = ema_short > ema_long
        rsi_bullish = rsi > config.RSI_BULLISH_THRESHOLD
        ema_bearish = ema_short < ema_long
        rsi_bearish = rsi < config.RSI_BEARISH_THRESHOLD

        # EMA crossover detection
        ema_crossed_up = (
            prev["ema_short"] <= prev["ema_long"] and ema_short > ema_long
        )
        ema_crossed_down = (
            prev["ema_short"] >= prev["ema_long"] and ema_short < ema_long
        )

        if ema_bullish and rsi_bullish:
            trend = MarketTrend.BULLISH
        elif ema_bearish and rsi_bearish:
            trend = MarketTrend.BEARISH
        else:
            trend = MarketTrend.NEUTRAL

        analysis = {
            "nifty_close": round(close, 2),
            "ema_short": round(ema_short, 2),
            "ema_long": round(ema_long, 2),
            "ema_difference": round(ema_short - ema_long, 2),
            "rsi": round(rsi, 2),
            "ema_bullish": ema_bullish,
            "rsi_bullish": rsi_bullish,
            "ema_crossed_up": ema_crossed_up,
            "ema_crossed_down": ema_crossed_down,
            "trend": trend.value,
        }

        self._last_trend = trend
        self._last_analysis = analysis

        logger.info(
            f"Market Trend: {trend.value} | NIFTY: {close:.2f} | "
            f"EMA9: {ema_short:.2f} EMA21: {ema_long:.2f} | RSI: {rsi:.2f}"
        )

        return trend, analysis

    def get_last_trend(self):
        """Get the last analyzed trend."""
        return self._last_trend

    def get_last_analysis(self):
        """Get the last analysis details."""
        return self._last_analysis

    def _fetch_nifty_candles(self):
        """Fetch NIFTY 50 historical candle data."""
        try:
            now = datetime.now()
            # Fetch last 5 trading days of 5-min candles
            from_date = (now - timedelta(days=5)).strftime("%Y-%m-%d 09:15")
            to_date = now.strftime("%Y-%m-%d %H:%M")

            candles = self.broker.get_historical_data(
                exchange=config.NSE_EXCHANGE,
                token=config.NIFTY_TOKEN,
                interval=config.CANDLE_INTERVAL,
                from_date=from_date,
                to_date=to_date,
            )
            return candles

        except Exception as e:
            logger.error(f"Failed to fetch NIFTY candles: {e}")
            return None
