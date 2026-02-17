"""
F&O Stock List Module.
Fetches and manages the list of stocks available for Futures & Options trading.
"""
from datetime import datetime, date

from loguru import logger

import config


class FnOStockList:
    """Manages the list of NSE F&O eligible stocks."""

    def __init__(self, broker):
        self.broker = broker
        self._stocks = []
        self._last_refresh = None

    def get_stocks(self, force_refresh=False):
        """
        Get the list of F&O eligible stock symbols.
        Refreshes once per day unless force_refresh is True.
        """
        today = date.today()
        if (
            not force_refresh
            and self._stocks
            and self._last_refresh == today
        ):
            return self._stocks

        logger.info("Fetching F&O stock list from instrument master...")
        self._stocks = self.broker.get_fno_stocks()
        self._last_refresh = today

        logger.success(f"Found {len(self._stocks)} F&O eligible stocks")
        return self._stocks

    def get_stock_token(self, symbol):
        """Get the NSE token for a stock symbol."""
        return self.broker.get_token(config.NSE_EXCHANGE, symbol + "-EQ")

    def get_stock_details(self, symbol):
        """Get full instrument details for a stock."""
        # Try with -EQ suffix (equity segment)
        inst = self.broker.get_instrument(config.NSE_EXCHANGE, symbol + "-EQ")
        if not inst:
            inst = self.broker.get_instrument(config.NSE_EXCHANGE, symbol)
        return inst

    def is_fno_stock(self, symbol):
        """Check if a symbol is an F&O eligible stock."""
        stocks = self.get_stocks()
        return symbol in stocks
