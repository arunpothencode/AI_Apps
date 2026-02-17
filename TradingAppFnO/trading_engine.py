"""
Trading Engine Module.
Orchestrates the full trading workflow: trend → scan → depth → options → order.
"""
import time
from datetime import datetime

from loguru import logger

import config
from broker import BrokerConnection
from fno_stocks import FnOStockList
from market_trend import MarketTrendAnalyzer, MarketTrend
from stock_scanner import StockScanner
from depth_analyzer import DepthAnalyzer
from options_selector import OptionsSelector


class TradingEngine:
    """Main trading engine that orchestrates all analysis and order placement."""

    def __init__(self):
        self.broker = BrokerConnection()
        self.fno_list = FnOStockList(self.broker)
        self.trend_analyzer = MarketTrendAnalyzer(self.broker)
        self.stock_scanner = StockScanner(self.broker, self.fno_list)
        self.depth_analyzer = DepthAnalyzer(self.broker)
        self.options_selector = OptionsSelector(self.broker)

        # State
        self._connected = False
        self._last_scan_time = None
        self._activity_log = []
        self._active_trades = []
        self._scan_results = {}

    # ── Connection ──────────────────────────────────────────────────────────

    def connect(self):
        """Connect to the broker."""
        self._connected = self.broker.connect()
        if self._connected:
            self._log("Connected to Angel One SmartAPI")
        else:
            self._log("Failed to connect to Angel One", level="error")
        return self._connected

    def disconnect(self):
        """Disconnect from the broker."""
        self.broker.disconnect()
        self._connected = False
        self._log("Disconnected from broker")

    # ── Main Scan Cycle ─────────────────────────────────────────────────────

    def run_scan_cycle(self):
        """
        Execute one full trading scan cycle.
        Returns dict with all results from each stage.
        """
        cycle_start = time.time()
        self._log("=" * 60)
        self._log("Starting scan cycle")

        results = {
            "timestamp": datetime.now().isoformat(),
            "market_trend": None,
            "market_analysis": {},
            "bullish_stocks": [],
            "bearish_stocks": [],
            "depth_validated_bullish": [],
            "depth_validated_bearish": [],
            "selected_calls": [],
            "selected_puts": [],
            "orders": [],
        }

        if not self._connected:
            self._log("Not connected to broker, attempting connection...")
            if not self.connect():
                results["error"] = "Could not connect to broker"
                return results

        # ── Step 1: Market Trend Analysis ───────────────────────────────────
        self._log("Step 1: Analyzing market trend (NIFTY 50)...")
        trend, analysis = self.trend_analyzer.analyze()
        results["market_trend"] = trend.value
        results["market_analysis"] = analysis

        if trend == MarketTrend.NEUTRAL:
            self._log(
                "Market trend is NEUTRAL — no clear direction. Skipping trades.",
                level="warning",
            )
            self._scan_results = results
            return results

        self._log(f"Market trend: {trend.value}")

        # ── Step 2: Scan F&O Stocks ─────────────────────────────────────────
        self._log("Step 2: Scanning F&O stocks for bullish/bearish signals...")
        bullish, bearish = self.stock_scanner.scan()
        results["bullish_stocks"] = bullish
        results["bearish_stocks"] = bearish

        self._log(
            f"Scanner found {len(bullish)} bullish, {len(bearish)} bearish stocks"
        )

        # ── Step 3: Depth Validation ────────────────────────────────────────
        self._log("Step 3: Validating with market depth analysis...")

        if trend == MarketTrend.BULLISH and bullish:
            validated_bull = self.depth_analyzer.validate_bullish(bullish)
            results["depth_validated_bullish"] = validated_bull
            self._log(
                f"Depth validation: {len(validated_bull)}/{len(bullish)} "
                f"bullish stocks confirmed"
            )
        else:
            validated_bull = []
            if trend == MarketTrend.BULLISH:
                self._log("No bullish stocks found despite bullish market")

        if trend == MarketTrend.BEARISH and bearish:
            validated_bear = self.depth_analyzer.validate_bearish(bearish)
            results["depth_validated_bearish"] = validated_bear
            self._log(
                f"Depth validation: {len(validated_bear)}/{len(bearish)} "
                f"bearish stocks confirmed"
            )
        else:
            validated_bear = []
            if trend == MarketTrend.BEARISH:
                self._log("No bearish stocks found despite bearish market")

        # ── Step 4: Select Options Contracts ────────────────────────────────
        self._log("Step 4: Selecting best options contracts...")

        # BULLISH market → Buy Calls
        if trend == MarketTrend.BULLISH:
            for stock in validated_bull:
                contract = self.options_selector.select_call(stock)
                if contract:
                    results["selected_calls"].append(contract)
                    self._log(
                        f"Call selected: {contract['trading_symbol']} | "
                        f"Strike: {contract['strike']} | "
                        f"Premium: {contract['premium']}"
                    )

        # BEARISH market → Buy Puts
        elif trend == MarketTrend.BEARISH:
            for stock in validated_bear:
                contract = self.options_selector.select_put(stock)
                if contract:
                    results["selected_puts"].append(contract)
                    self._log(
                        f"Put selected: {contract['trading_symbol']} | "
                        f"Strike: {contract['strike']} | "
                        f"Premium: {contract['premium']}"
                    )

        # ── Step 5: Place Orders ────────────────────────────────────────────
        all_contracts = results["selected_calls"] + results["selected_puts"]

        if all_contracts:
            self._log("Step 5: Placing orders...")
            positions_count = len(self._active_trades)

            for contract in all_contracts:
                if positions_count >= config.MAX_POSITIONS:
                    self._log(
                        f"Max positions ({config.MAX_POSITIONS}) reached, "
                        f"skipping remaining contracts",
                        level="warning",
                    )
                    break

                order_result = self.broker.place_order(
                    symbol=contract["trading_symbol"],
                    token=contract["token"],
                    exchange=config.NFO_EXCHANGE,
                    transaction_type="BUY",
                    quantity=contract["quantity"],
                )

                order_info = {
                    "contract": contract,
                    "order_result": order_result,
                    "timestamp": datetime.now().isoformat(),
                }
                results["orders"].append(order_info)

                if order_result["status"]:
                    self._active_trades.append(order_info)
                    positions_count += 1
                    self._log(
                        f"{'[LIVE]' if config.LIVE_TRADING else '[PAPER]'} "
                        f"Order placed: {contract['trading_symbol']} | "
                        f"Qty: {contract['quantity']} | "
                        f"ID: {order_result['order_id']}"
                    )
                else:
                    self._log(
                        f"Order failed: {contract['trading_symbol']} | "
                        f"Error: {order_result['message']}",
                        level="error",
                    )
        else:
            self._log("No contracts to trade in this cycle")

        # ── Finalize ────────────────────────────────────────────────────────
        elapsed = time.time() - cycle_start
        self._last_scan_time = datetime.now()
        self._scan_results = results

        self._log(f"Scan cycle completed in {elapsed:.1f}s")
        self._log("=" * 60)

        return results

    # ── Status & Logging ────────────────────────────────────────────────────

    def get_status(self):
        """Get current engine status."""
        return {
            "connected": self._connected,
            "live_trading": config.LIVE_TRADING,
            "last_scan": self._last_scan_time.isoformat() if self._last_scan_time else None,
            "active_trades": len(self._active_trades),
            "max_positions": config.MAX_POSITIONS,
            "capital_per_trade": config.CAPITAL_PER_TRADE,
            "scan_results": self._scan_results,
        }

    def get_activity_log(self, limit=50):
        """Get recent activity log entries."""
        return self._activity_log[-limit:]

    def get_active_trades(self):
        """Get list of active trades."""
        return self._active_trades

    def _log(self, message, level="info"):
        """Log a message and store in activity log."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "message": message,
            "level": level,
        }
        self._activity_log.append(entry)

        if level == "error":
            logger.error(message)
        elif level == "warning":
            logger.warning(message)
        else:
            logger.info(message)
