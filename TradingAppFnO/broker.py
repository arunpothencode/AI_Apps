"""
Broker Connection Module.
Handles Angel One SmartAPI authentication, market data, and order placement.
"""
import json
import os
import time
from datetime import datetime, timedelta

import pyotp
import requests
from loguru import logger
from SmartApi import SmartConnect

import config


class BrokerConnection:
    """Manages connection to Angel One SmartAPI."""

    INSTRUMENT_URL = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
    INSTRUMENTS_CACHE = os.path.join(os.path.dirname(__file__), "instruments.json")

    def __init__(self):
        self.api = None
        self.auth_token = None
        self.refresh_token = None
        self.feed_token = None
        self.profile = None
        self.instruments = []
        self._instrument_map = {}  # symbol -> instrument details

    # ── Connection ──────────────────────────────────────────────────────────

    def connect(self):
        """Authenticate with Angel One SmartAPI using TOTP."""
        try:
            self.api = SmartConnect(api_key=config.ANGEL_API_KEY)
            totp = pyotp.TOTP(config.ANGEL_TOTP_SECRET).now()

            session = self.api.generateSession(
                clientCode=config.ANGEL_CLIENT_ID,
                password=config.ANGEL_PASSWORD,
                totp=totp,
            )

            if session.get("status"):
                self.auth_token = session["data"]["jwtToken"]
                self.refresh_token = session["data"]["refreshToken"]
                self.feed_token = self.api.getfeedToken()
                self.profile = self.api.getProfile(self.refresh_token)
                logger.success(
                    f"Connected to Angel One as {config.ANGEL_CLIENT_ID}"
                )
                self._load_instruments()
                return True
            else:
                logger.error(f"Login failed: {session.get('message', 'Unknown error')}")
                return False

        except Exception as e:
            logger.error(f"Connection error: {e}")
            return False

    def disconnect(self):
        """Logout from Angel One."""
        try:
            if self.api:
                self.api.terminateSession(config.ANGEL_CLIENT_ID)
                logger.info("Disconnected from Angel One")
        except Exception as e:
            logger.warning(f"Disconnect warning: {e}")

    def is_connected(self):
        """Check if we have an active connection."""
        return self.api is not None and self.auth_token is not None

    # ── Instruments ─────────────────────────────────────────────────────────

    def _load_instruments(self):
        """Download and cache the instrument master file."""
        try:
            # Check if cache exists and is from today
            if os.path.exists(self.INSTRUMENTS_CACHE):
                mod_time = datetime.fromtimestamp(
                    os.path.getmtime(self.INSTRUMENTS_CACHE)
                )
                if mod_time.date() == datetime.now().date():
                    logger.info("Loading instruments from cache")
                    with open(self.INSTRUMENTS_CACHE, "r") as f:
                        self.instruments = json.load(f)
                    self._build_instrument_map()
                    return

            logger.info("Downloading instrument master file...")
            resp = requests.get(self.INSTRUMENT_URL, timeout=30)
            resp.raise_for_status()
            self.instruments = resp.json()

            with open(self.INSTRUMENTS_CACHE, "w") as f:
                json.dump(self.instruments, f)

            self._build_instrument_map()
            logger.success(f"Loaded {len(self.instruments)} instruments")

        except Exception as e:
            logger.error(f"Failed to load instruments: {e}")
            self.instruments = []

    def _build_instrument_map(self):
        """Build lookup maps for quick instrument search."""
        self._instrument_map = {}
        for inst in self.instruments:
            key = f"{inst.get('exch_seg', '')}:{inst.get('symbol', '')}"
            self._instrument_map[key] = inst

    def get_instrument(self, exchange, symbol):
        """Get instrument details by exchange and symbol."""
        key = f"{exchange}:{symbol}"
        return self._instrument_map.get(key)

    def get_token(self, exchange, symbol):
        """Get token for a given exchange and symbol."""
        inst = self.get_instrument(exchange, symbol)
        return inst.get("token") if inst else None

    def get_fno_stocks(self):
        """Get list of unique F&O stocks from instrument master."""
        fno_symbols = set()
        for inst in self.instruments:
            if (
                inst.get("exch_seg") == config.NFO_EXCHANGE
                and inst.get("instrumenttype") in ("OPTSTK",)
                and inst.get("name")
            ):
                fno_symbols.add(inst["name"])
        return sorted(list(fno_symbols))

    def get_options_chain(self, symbol, option_type=None, expiry=None):
        """
        Get options chain for a given underlying symbol.
        option_type: 'CE' for Call, 'PE' for Put, None for both
        expiry: filter by specific expiry date string
        """
        options = []
        for inst in self.instruments:
            if (
                inst.get("exch_seg") == config.NFO_EXCHANGE
                and inst.get("instrumenttype") == "OPTSTK"
                and inst.get("name") == symbol
            ):
                if option_type and not inst.get("symbol", "").endswith(option_type):
                    continue
                if expiry and inst.get("expiry") != expiry:
                    continue
                options.append(inst)
        return options

    # ── Market Data ─────────────────────────────────────────────────────────

    def get_ltp(self, exchange, symbol, token):
        """Get Last Traded Price for a symbol."""
        try:
            data = self.api.ltpData(exchange, symbol, token)
            if data.get("status"):
                return data["data"]["ltp"]
            else:
                logger.warning(f"LTP fetch failed for {symbol}: {data.get('message')}")
                return None
        except Exception as e:
            logger.error(f"LTP error for {symbol}: {e}")
            return None

    def get_market_depth(self, exchange, symbol, token):
        """
        Get 5-level market depth (order book) for a symbol.
        Returns dict with 'buy' and 'sell' lists, each with price and quantity.
        """
        try:
            data = self.api.getMarketData(
                mode="FULL",
                exchangeTokens={exchange: [token]},
            )
            if data.get("status") and data.get("data"):
                fetched = data["data"]["fetched"]
                if fetched:
                    depth_info = fetched[0]
                    return {
                        "ltp": depth_info.get("ltp", 0),
                        "total_buy_qty": depth_info.get("totBuyQuan", 0),
                        "total_sell_qty": depth_info.get("totSellQuan", 0),
                        "buy": depth_info.get("depth", {}).get("buy", []),
                        "sell": depth_info.get("depth", {}).get("sell", []),
                    }
            logger.warning(f"Depth fetch failed for {symbol}")
            return None
        except Exception as e:
            logger.error(f"Market depth error for {symbol}: {e}")
            return None

    def get_historical_data(self, exchange, token, interval, from_date, to_date):
        """
        Fetch historical candle data.
        interval: ONE_MINUTE, FIVE_MINUTE, FIFTEEN_MINUTE, ONE_HOUR, ONE_DAY
        from_date/to_date: 'YYYY-MM-DD HH:MM' format
        """
        try:
            params = {
                "exchange": exchange,
                "symboltoken": token,
                "interval": interval,
                "fromdate": from_date,
                "todate": to_date,
            }
            data = self.api.getCandleData(params)
            if data.get("status") and data.get("data"):
                return data["data"]
            else:
                logger.warning(
                    f"Historical data fetch failed for token {token}: "
                    f"{data.get('message', 'No data')}"
                )
                return None
        except Exception as e:
            logger.error(f"Historical data error for token {token}: {e}")
            return None

    # ── Order Management ────────────────────────────────────────────────────

    def place_order(
        self,
        symbol,
        token,
        exchange,
        transaction_type,
        quantity,
        order_type="MARKET",
        price=0,
        product_type="CARRYFORWARD",
    ):
        """
        Place an order on Angel One.
        transaction_type: 'BUY' or 'SELL'
        order_type: 'MARKET', 'LIMIT', 'SL', 'SL-M'
        product_type: 'CARRYFORWARD', 'INTRADAY', 'DELIVERY'
        """
        if not config.LIVE_TRADING:
            logger.info(
                f"[PAPER TRADE] {transaction_type} {quantity}x {symbol} "
                f"@ {order_type} (price={price})"
            )
            return {
                "status": True,
                "order_id": f"PAPER-{int(time.time())}",
                "message": "Paper trade logged",
            }

        try:
            order_params = {
                "variety": "NORMAL",
                "tradingsymbol": symbol,
                "symboltoken": token,
                "transactiontype": transaction_type,
                "exchange": exchange,
                "ordertype": order_type,
                "producttype": product_type,
                "duration": "DAY",
                "price": str(price),
                "squareoff": "0",
                "stoploss": "0",
                "quantity": str(quantity),
            }
            order = self.api.placeOrder(order_params)
            logger.success(f"Order placed: {order}")
            return {"status": True, "order_id": order, "message": "Order placed"}

        except Exception as e:
            logger.error(f"Order placement error: {e}")
            return {"status": False, "order_id": None, "message": str(e)}

    def get_positions(self):
        """Get current open positions."""
        try:
            data = self.api.position()
            if data.get("status") and data.get("data"):
                return data["data"]
            return []
        except Exception as e:
            logger.error(f"Positions fetch error: {e}")
            return []

    def get_order_book(self):
        """Get today's order book."""
        try:
            data = self.api.orderBook()
            if data.get("status") and data.get("data"):
                return data["data"]
            return []
        except Exception as e:
            logger.error(f"Order book fetch error: {e}")
            return []
