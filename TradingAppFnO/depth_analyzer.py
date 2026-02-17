"""
Market Depth Analyzer Module.
Validates bullish/bearish stocks by checking the order book buy/sell pressure.
"""
from loguru import logger

import config


class DepthAnalyzer:
    """Analyzes market depth to confirm bullish/bearish signals."""

    def __init__(self, broker):
        self.broker = broker

    def validate_bullish(self, stocks):
        """
        Validate bullish stocks: buy orders should exceed sell orders.
        Returns list of stocks that pass the depth check, with depth info attached.
        """
        return self._validate(stocks, direction="BULLISH")

    def validate_bearish(self, stocks):
        """
        Validate bearish stocks: sell orders should exceed buy orders.
        Returns list of stocks that pass the depth check, with depth info attached.
        """
        return self._validate(stocks, direction="BEARISH")

    def _validate(self, stocks, direction):
        """
        Validate stocks by checking market depth.
        direction: 'BULLISH' or 'BEARISH'
        """
        validated = []

        for stock in stocks:
            symbol = stock["symbol"]
            token = stock["token"]

            try:
                # Fetch market depth for the equity in NSE
                depth = self.broker.get_market_depth(
                    exchange=config.NSE_EXCHANGE,
                    symbol=symbol + "-EQ",
                    token=token,
                )

                if depth is None:
                    logger.debug(f"No depth data for {symbol}, skipping")
                    continue

                total_buy = depth["total_buy_qty"]
                total_sell = depth["total_sell_qty"]

                if total_sell == 0:
                    ratio = float("inf") if total_buy > 0 else 1.0
                elif total_buy == 0:
                    ratio = 0.0
                else:
                    ratio = total_buy / total_sell

                # Depth validation
                passed = False
                if direction == "BULLISH":
                    # Buy pressure should dominate
                    if ratio >= config.DEPTH_RATIO_THRESHOLD:
                        passed = True
                        logger.info(
                            f"✅ {symbol} BULLISH depth confirmed | "
                            f"Buy: {total_buy:,} | Sell: {total_sell:,} | "
                            f"Ratio: {ratio:.2f}"
                        )
                    else:
                        logger.debug(
                            f"❌ {symbol} BULLISH depth rejected | "
                            f"Ratio: {ratio:.2f} < {config.DEPTH_RATIO_THRESHOLD}"
                        )

                elif direction == "BEARISH":
                    # Sell pressure should dominate (inverse ratio)
                    sell_ratio = total_sell / total_buy if total_buy > 0 else float("inf")
                    if sell_ratio >= config.DEPTH_RATIO_THRESHOLD:
                        passed = True
                        logger.info(
                            f"✅ {symbol} BEARISH depth confirmed | "
                            f"Buy: {total_buy:,} | Sell: {total_sell:,} | "
                            f"Sell Ratio: {sell_ratio:.2f}"
                        )
                    else:
                        logger.debug(
                            f"❌ {symbol} BEARISH depth rejected | "
                            f"Sell Ratio: {sell_ratio:.2f} < "
                            f"{config.DEPTH_RATIO_THRESHOLD}"
                        )

                if passed:
                    enriched = stock.copy()
                    enriched["depth"] = {
                        "total_buy_qty": total_buy,
                        "total_sell_qty": total_sell,
                        "buy_sell_ratio": round(ratio, 2),
                        "sell_buy_ratio": round(
                            total_sell / total_buy if total_buy > 0 else 0, 2
                        ),
                        "ltp": depth.get("ltp", 0),
                        "buy_levels": depth.get("buy", []),
                        "sell_levels": depth.get("sell", []),
                    }
                    validated.append(enriched)

            except Exception as e:
                logger.error(f"Depth analysis error for {symbol}: {e}")
                continue

        logger.info(
            f"Depth validation ({direction}): {len(validated)}/{len(stocks)} passed"
        )
        return validated
