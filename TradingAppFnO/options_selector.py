"""
Options Contract Selector Module.
Selects the best options contract (Call/Put) for a given stock.
"""
from datetime import datetime, timedelta

from loguru import logger

import config


class OptionsSelector:
    """Selects the best options contract to trade for confirmed stocks."""

    def __init__(self, broker):
        self.broker = broker

    def select_call(self, stock):
        """
        Select the best Call (CE) option for a bullish stock.
        Returns contract details dict or None if no suitable contract found.
        """
        return self._select_option(stock, option_type="CE")

    def select_put(self, stock):
        """
        Select the best Put (PE) option for a bearish stock.
        Returns contract details dict or None if no suitable contract found.
        """
        return self._select_option(stock, option_type="PE")

    def _select_option(self, stock, option_type):
        """
        Select an option contract.
        option_type: 'CE' for Call, 'PE' for Put
        """
        symbol = stock["symbol"]
        ltp = stock.get("depth", {}).get("ltp") or stock.get("close", 0)

        if ltp <= 0:
            logger.warning(f"No LTP for {symbol}, cannot select option")
            return None

        try:
            # Get all options for this stock
            options = self.broker.get_options_chain(
                symbol=symbol, option_type=option_type
            )

            if not options:
                logger.warning(f"No {option_type} options found for {symbol}")
                return None

            # Find nearest expiry
            nearest_expiry = self._find_nearest_expiry(options)
            if not nearest_expiry:
                logger.warning(f"No valid expiry found for {symbol}")
                return None

            # Filter by expiry
            expiry_options = [
                o for o in options if o.get("expiry") == nearest_expiry
            ]

            # Find ATM strike
            atm_strike = self._find_atm_strike(expiry_options, ltp, option_type)
            if atm_strike is None:
                logger.warning(f"No ATM strike found for {symbol}")
                return None

            # Get the contract details
            contract = atm_strike
            trading_symbol = contract.get("symbol", "")
            token = contract.get("token", "")
            strike = contract.get("strike", 0)

            # Get LTP for the option contract
            option_ltp = self.broker.get_ltp(
                config.NFO_EXCHANGE, trading_symbol, token
            )

            # Calculate quantity based on lot size and capital
            lot_size = int(contract.get("lotsize", 1))
            if option_ltp and option_ltp > 0:
                max_lots = max(
                    1,
                    int(config.CAPITAL_PER_TRADE / (option_ltp * lot_size)),
                )
            else:
                max_lots = 1

            quantity = lot_size * max_lots

            result = {
                "underlying": symbol,
                "trading_symbol": trading_symbol,
                "token": token,
                "option_type": option_type,
                "strike": float(strike) / 100 if float(strike) > ltp * 10 else float(strike),
                "expiry": nearest_expiry,
                "lot_size": lot_size,
                "lots": max_lots,
                "quantity": quantity,
                "premium": option_ltp,
                "total_cost": round(option_ltp * quantity, 2) if option_ltp else None,
                "stock_ltp": ltp,
            }

            logger.info(
                f"Selected {option_type} for {symbol}: {trading_symbol} | "
                f"Strike: {result['strike']} | Expiry: {nearest_expiry} | "
                f"Premium: {option_ltp} | Qty: {quantity}"
            )

            return result

        except Exception as e:
            logger.error(f"Options selection error for {symbol}: {e}")
            return None

    def _find_nearest_expiry(self, options):
        """Find the nearest expiry date from available options."""
        today = datetime.now().date()
        expiries = set()

        for opt in options:
            exp_str = opt.get("expiry", "")
            if exp_str:
                try:
                    # Angel One expiry format: 'DDMMMYYYY' e.g., '27FEB2025'
                    exp_date = datetime.strptime(exp_str, "%d%b%Y").date()
                    if exp_date >= today:
                        expiries.add(exp_str)
                except ValueError:
                    try:
                        exp_date = datetime.strptime(exp_str, "%d%b%Y").date()
                        if exp_date >= today:
                            expiries.add(exp_str)
                    except ValueError:
                        continue

        if not expiries:
            return None

        # Sort by date and return nearest
        sorted_expiries = sorted(
            expiries,
            key=lambda x: datetime.strptime(x, "%d%b%Y").date(),
        )
        return sorted_expiries[0]

    def _find_atm_strike(self, options, ltp, option_type):
        """
        Find the ATM (At The Money) strike option closest to the stock's LTP.
        Applies STRIKE_OFFSET from config.
        """
        # Parse strikes and sort
        strikes = []
        for opt in options:
            strike_val = float(opt.get("strike", 0))
            # Some feeds provide strike * 100
            if strike_val > ltp * 10:
                strike_val = strike_val / 100
            strikes.append((strike_val, opt))

        strikes.sort(key=lambda x: x[0])

        if not strikes:
            return None

        # Find closest to LTP
        closest_idx = 0
        min_diff = float("inf")
        for i, (strike, _) in enumerate(strikes):
            diff = abs(strike - ltp)
            if diff < min_diff:
                min_diff = diff
                closest_idx = i

        # Apply offset
        target_idx = closest_idx + config.STRIKE_OFFSET
        target_idx = max(0, min(target_idx, len(strikes) - 1))

        return strikes[target_idx][1]
