#!/usr/bin/env python3
"""
AlgoTrader Pro — F&O Options Trading App
Entry point with CLI modes: dashboard, scan, auto.
"""
import argparse
import sys

from loguru import logger

import config


def setup_logging():
    """Configure loguru logging."""
    logger.remove()
    logger.add(
        sys.stderr,
        level=config.LOG_LEVEL,
        format=(
            "<green>{time:HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{line}</cyan> — "
            "<level>{message}</level>"
        ),
    )
    logger.add(
        "logs/algotrader_{time:YYYY-MM-DD}.log",
        level="DEBUG",
        rotation="1 day",
        retention="7 days",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{line} — {message}",
    )


def run_dashboard():
    """Start the Flask web dashboard."""
    from app import app
    logger.info(f"Starting dashboard on http://localhost:{config.FLASK_PORT}")
    app.run(host="0.0.0.0", port=config.FLASK_PORT, debug=False)


def run_scan():
    """Run a single scan cycle and print results."""
    from trading_engine import TradingEngine

    engine = TradingEngine()
    if not engine.connect():
        logger.error("Failed to connect to broker. Check your .env credentials.")
        sys.exit(1)

    try:
        results = engine.run_scan_cycle()

        # Print summary
        print("\n" + "=" * 70)
        print("  SCAN RESULTS SUMMARY")
        print("=" * 70)
        print(f"\n  Market Trend:  {results['market_trend']}")

        if results.get('market_analysis'):
            ma = results['market_analysis']
            print(f"  NIFTY 50:      {ma.get('nifty_close', '—')}")
            print(f"  EMA 9/21:      {ma.get('ema_short', '—')} / {ma.get('ema_long', '—')}")
            print(f"  RSI (14):      {ma.get('rsi', '—')}")

        print(f"\n  Bullish Stocks: {len(results.get('bullish_stocks', []))}")
        for s in results.get('bullish_stocks', []):
            print(f"    📈 {s['symbol']:12s} LTP: ₹{s['close']:>10.2f}  RSI: {s['rsi']:.1f}  Score: {s['score']:.2f}")

        print(f"\n  Bearish Stocks: {len(results.get('bearish_stocks', []))}")
        for s in results.get('bearish_stocks', []):
            print(f"    📉 {s['symbol']:12s} LTP: ₹{s['close']:>10.2f}  RSI: {s['rsi']:.1f}  Score: {s['score']:.2f}")

        print(f"\n  Depth-Validated Bullish: {len(results.get('depth_validated_bullish', []))}")
        print(f"  Depth-Validated Bearish: {len(results.get('depth_validated_bearish', []))}")

        contracts = results.get('selected_calls', []) + results.get('selected_puts', [])
        if contracts:
            print(f"\n  Selected Contracts: {len(contracts)}")
            for c in contracts:
                print(
                    f"    {'📈 CALL' if c['option_type'] == 'CE' else '📉 PUT'} "
                    f"{c['trading_symbol']}  Strike: ₹{c['strike']}  "
                    f"Premium: ₹{c.get('premium', '—')}  Qty: {c['quantity']}"
                )

        orders = results.get('orders', [])
        if orders:
            print(f"\n  Orders Placed: {len(orders)}")
            for o in orders:
                status = "✅" if o['order_result']['status'] else "❌"
                print(f"    {status} {o['contract']['trading_symbol']} — {o['order_result']['message']}")

        print("\n" + "=" * 70)

    finally:
        engine.disconnect()


def run_auto():
    """Start dashboard with automatic periodic scanning."""
    from apscheduler.schedulers.background import BackgroundScheduler
    from app import app, engine

    # Connect to broker
    engine.connect()

    # Set up periodic scanning
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        engine.run_scan_cycle,
        "interval",
        minutes=config.SCAN_INTERVAL_MINUTES,
        id="auto_scan",
        max_instances=1,
    )
    scheduler.start()

    logger.info(
        f"Auto mode: scanning every {config.SCAN_INTERVAL_MINUTES} minutes. "
        f"Dashboard on http://localhost:{config.FLASK_PORT}"
    )

    try:
        app.run(host="0.0.0.0", port=config.FLASK_PORT, debug=False)
    finally:
        scheduler.shutdown()
        engine.disconnect()


def main():
    parser = argparse.ArgumentParser(
        description="AlgoTrader Pro — F&O Options Trading App",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Modes:
  dashboard   Start the web dashboard only (manual scan via UI)
  scan        Run a single scan cycle and print results
  auto        Start dashboard + automatic periodic scanning

Examples:
  python main.py --mode dashboard
  python main.py --mode scan
  python main.py --mode auto
        """,
    )
    parser.add_argument(
        "--mode",
        choices=["dashboard", "scan", "auto"],
        default="dashboard",
        help="Run mode (default: dashboard)",
    )

    args = parser.parse_args()
    setup_logging()

    logger.info(f"AlgoTrader Pro starting in {args.mode.upper()} mode")
    logger.info(f"Live Trading: {'ON ⚠️' if config.LIVE_TRADING else 'OFF (Paper Mode)'}")

    if args.mode == "dashboard":
        run_dashboard()
    elif args.mode == "scan":
        run_scan()
    elif args.mode == "auto":
        run_auto()


if __name__ == "__main__":
    main()
