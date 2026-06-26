"""
F&O scanner utilities: EMA calculation, daily performance scan, 5-min EMA touch detection.
"""
from datetime import datetime, timedelta


def calculate_ema(prices, period=20):
    """Standard EMA. Returns a list the same length as prices."""
    if not prices or len(prices) < 1:
        return []
    k = 2 / (period + 1)
    ema = [prices[0]]
    for p in prices[1:]:
        ema.append(p * k + ema[-1] * (1 - k))
    return ema


def _last_two_trading_days():
    """Return (today_str, yesterday_str) as 'YYYY-MM-DD', skipping weekends."""
    today = datetime.now().date()
    # Go back far enough to cover weekends + holidays (use 7 days window)
    days_back = 1
    yesterday = today - timedelta(days=days_back)
    while yesterday.weekday() >= 5:      # Sat=5, Sun=6
        days_back += 1
        yesterday = today - timedelta(days=days_back)
    # from_date needs to be a few days before yesterday to ensure data exists
    from_date = yesterday - timedelta(days=5)
    return today.strftime('%Y-%m-%d'), from_date.strftime('%Y-%m-%d')


def scan_fno_stocks(dhan, stocks, top_n=5):
    """
    Fetch last available daily candles for each equity stock and rank by % change.
    Returns: { 'bullish': [...top_n gainers], 'bearish': [...top_n losers] }
    Each item: { symbol, name, security_id, exchange, ltp, pct_change, prev_close, today_close }
    Indices (IDX_I) are skipped.
    """
    today_str, from_str = _last_two_trading_days()
    results = []

    for s in stocks:
        if s['exchange'] == 'IDX_I':
            continue                    # indices don't have day-range % for equities
        try:
            res = dhan.historical_daily_data(
                security_id=s['security_id'],
                exchange_segment=s['exchange'],
                instrument_type=s['instrument'],
                from_date=from_str,
                to_date=today_str,
            )
            if res.get('status') != 'success':
                continue
            data = res.get('data', {})
            closes = data.get('close', [])
            if len(closes) < 2:
                continue

            prev_close   = closes[-2]
            today_close  = closes[-1]
            pct_change   = (today_close - prev_close) / prev_close * 100

            results.append({
                'symbol':      s['symbol'],
                'name':        s['name'],
                'security_id': s['security_id'],
                'exchange':    s['exchange'],
                'instrument':  s['instrument'],
                'ltp':         round(today_close, 2),
                'prev_close':  round(prev_close, 2),
                'pct_change':  round(pct_change, 2),
            })
        except Exception:
            continue

    results.sort(key=lambda x: x['pct_change'], reverse=True)

    bullish = results[:top_n]
    bearish = results[-top_n:][::-1]    # most negative first

    for s in bullish:
        s['bias'] = 'BULLISH'
    for s in bearish:
        s['bias'] = 'BEARISH'

    return {'bullish': bullish, 'bearish': bearish}


def check_ema_touch(symbol, bias, candle_data, ema_period=20, touch_pct=0.003):
    """
    Given 5-min candle data dict {timestamps, open, high, low, close, volume},
    calculate 20 EMA and check if the latest candle touches it.

    Touch definition:
      BULLISH: candle_low <= ema (price pulled back to EMA from above) → CALL alert
      BEARISH: candle_high >= ema (price bounced to EMA from below) → PUT alert

    touch_pct: additional buffer (0.3%) to catch near-touches.

    Returns dict: { alert, alert_type, ema_value, last_close, last_low, last_high, ema_series }
    """
    closes = candle_data.get('close', [])
    lows   = candle_data.get('low',   [])
    highs  = candle_data.get('high',  [])

    if len(closes) < ema_period:
        return {
            'alert': False, 'alert_type': None,
            'ema_value': None, 'last_close': closes[-1] if closes else None,
            'ema_series': [], 'message': f'Not enough candles ({len(closes)} < {ema_period})',
        }

    ema_series = calculate_ema(closes, ema_period)
    ema_val    = ema_series[-1]
    last_close = closes[-1]
    last_low   = lows[-1]
    last_high  = highs[-1]

    alert      = False
    alert_type = None
    buffer     = ema_val * touch_pct

    if bias == 'BULLISH' and last_low <= (ema_val + buffer):
        alert      = True
        alert_type = 'CALL'
    elif bias == 'BEARISH' and last_high >= (ema_val - buffer):
        alert      = True
        alert_type = 'PUT'

    return {
        'alert':      alert,
        'alert_type': alert_type,
        'ema_value':  round(ema_val, 2),
        'last_close': round(last_close, 2),
        'last_low':   round(last_low, 2),
        'last_high':  round(last_high, 2),
        'ema_series': [round(e, 2) for e in ema_series],
    }
