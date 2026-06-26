import os
import sys
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv, set_key

load_dotenv()

# Use the local DhanHQ-py library from sibling folder
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'FnODailyPick', 'DhanHQ-py', 'src'))
from dhanhq import DhanContext, dhanhq

from stocks import POPULAR_STOCKS, STOCK_MAP
from scanner import scan_fno_stocks, check_ema_touch

app = Flask(__name__)

# ─── Mutable credential store ──────────────────────────────────────────────
# client_id is persistent (saved to .env); access_token is re-entered daily.
_client_id    = os.environ.get('DHAN_CLIENT_ID', '')
_access_token = os.environ.get('DHAN_ACCESS_TOKEN', '')
_ENV_PATH     = os.path.join(os.path.dirname(__file__), '.env')


def get_dhan_client():
    if not _client_id or not _access_token:
        raise ValueError("Not connected. Please connect your Dhan account.")
    return dhanhq(DhanContext(_client_id, _access_token))


# ─── Credential routes ─────────────────────────────────────────────────────

@app.route('/api/connection-status')
def connection_status():
    connected = bool(_client_id and _access_token)
    return jsonify({
        'connected':  connected,
        'client_id':  _client_id,   # pre-fill the form; token is never sent back
    })


@app.route('/api/credentials', methods=['POST'])
def update_credentials():
    global _client_id, _access_token
    data         = request.get_json() or {}
    client_id    = (data.get('client_id')    or '').strip()
    access_token = (data.get('access_token') or '').strip()

    if not client_id or not access_token:
        return jsonify({'error': 'Both Client ID and Access Token are required'}), 400

    # Validate by hitting the API
    try:
        ctx    = DhanContext(client_id, access_token)
        result = dhanhq(ctx).get_fund_limits()
        if result.get('status') != 'success':
            remarks = result.get('remarks', {})
            msg = remarks.get('error_message', str(remarks)) if isinstance(remarks, dict) else str(remarks)
            return jsonify({'error': f'Dhan rejected credentials: {msg}'}), 401
    except Exception as e:
        return jsonify({'error': f'Connection test failed: {e}'}), 401

    # Accept
    _client_id    = client_id
    _access_token = access_token

    # Persist client_id to .env (access_token persisted too so app survives restart today)
    try:
        set_key(_ENV_PATH, 'DHAN_CLIENT_ID',    _client_id)
        set_key(_ENV_PATH, 'DHAN_ACCESS_TOKEN', _access_token)
    except Exception:
        pass

    return jsonify({'connected': True})


@app.route('/api/disconnect', methods=['POST'])
def disconnect():
    global _access_token
    _access_token = ''
    try:
        set_key(_ENV_PATH, 'DHAN_ACCESS_TOKEN', '')
    except Exception:
        pass
    return jsonify({'connected': False})


# ─── Existing routes ───────────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html', stocks=POPULAR_STOCKS)


@app.route('/api/stocks')
def get_stocks():
    return jsonify(POPULAR_STOCKS)


@app.route('/api/funds')
def get_funds():
    try:
        result = get_dhan_client().get_fund_limits()
        if result.get('status') == 'failure':
            remarks = result.get('remarks', {})
            msg = remarks.get('error_message', str(remarks)) if isinstance(remarks, dict) else str(remarks)
            return jsonify({'error': msg, 'connected': False}), 400
        return jsonify({'connected': True, 'data': result.get('data', {})})
    except ValueError as e:
        return jsonify({'error': str(e), 'connected': False}), 401
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}', 'connected': False}), 500


@app.route('/api/historical')
def get_historical():
    security_id = request.args.get('security_id')
    exchange    = request.args.get('exchange', 'NSE_EQ')
    instrument  = request.args.get('instrument', 'EQUITY')
    from_date   = request.args.get('from_date')
    to_date     = request.args.get('to_date')
    data_type   = request.args.get('data_type', 'daily')
    interval    = int(request.args.get('interval', 1))

    if not all([security_id, from_date, to_date]):
        return jsonify({'error': 'Missing required parameters: security_id, from_date, to_date'}), 400

    try:
        dhan = get_dhan_client()
        if data_type == 'daily':
            result = dhan.historical_daily_data(
                security_id=security_id, exchange_segment=exchange,
                instrument_type=instrument, from_date=from_date, to_date=to_date,
            )
        else:
            if interval not in [1, 5, 15, 25, 60]:
                return jsonify({'error': 'Interval must be one of 1, 5, 15, 25, 60'}), 400
            result = dhan.intraday_minute_data(
                security_id=security_id, exchange_segment=exchange,
                instrument_type=instrument, from_date=from_date, to_date=to_date, interval=interval,
            )

        if result.get('status') == 'failure':
            remarks = result.get('remarks', {})
            msg = remarks.get('error_message', str(remarks)) if isinstance(remarks, dict) else str(remarks)
            return jsonify({'error': msg}), 400

        data = result.get('data', {})
        if not data:
            return jsonify({'error': 'No data returned from Dhan API'}), 404

        timestamps_raw = data.get('timestamp', data.get('start_Time', []))
        timestamps = []
        for ts in timestamps_raw:
            try:
                timestamps.append(datetime.fromtimestamp(int(ts)).strftime('%Y-%m-%d %H:%M:%S'))
            except Exception:
                timestamps.append(str(ts))

        return jsonify({
            'timestamps': timestamps,
            'open':   data.get('open',   []),
            'high':   data.get('high',   []),
            'low':    data.get('low',    []),
            'close':  data.get('close',  []),
            'volume': data.get('volume', []),
        })

    except ValueError as e:
        return jsonify({'error': str(e)}), 401
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500


@app.route('/api/scan')
def scan_stocks():
    top_n = int(request.args.get('top_n', 10))
    try:
        result = scan_fno_stocks(get_dhan_client(), POPULAR_STOCKS, top_n=top_n)
        return jsonify(result)
    except ValueError as e:
        return jsonify({'error': str(e)}), 401
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500


@app.route('/api/monitor')
def monitor_stocks():
    symbols_param = request.args.get('symbols', '')
    biases_param  = request.args.get('biases',  '')
    today_str     = datetime.now().strftime('%Y-%m-%d')

    if not symbols_param:
        return jsonify({'error': 'No symbols provided'}), 400

    symbols = [s.strip() for s in symbols_param.split(',') if s.strip()]
    biases  = [b.strip() for b in biases_param.split(',') if b.strip()]
    if len(biases) != len(symbols):
        return jsonify({'error': 'symbols and biases counts must match'}), 400

    try:
        dhan   = get_dhan_client()
        output = []
        for symbol, bias in zip(symbols, biases):
            stock = STOCK_MAP.get(symbol.upper())
            if not stock:
                output.append({'symbol': symbol, 'error': 'Not found in stock list'})
                continue
            res = dhan.intraday_minute_data(
                security_id=stock['security_id'], exchange_segment=stock['exchange'],
                instrument_type=stock['instrument'], from_date=today_str, to_date=today_str, interval=5,
            )
            if res.get('status') != 'success':
                remarks = res.get('remarks', {})
                msg = remarks.get('error_message', str(remarks)) if isinstance(remarks, dict) else str(remarks)
                output.append({'symbol': symbol, 'error': msg})
                continue
            data = res.get('data', {})
            if not data:
                output.append({'symbol': symbol, 'error': 'No intraday data yet'})
                continue
            candles = {k: data.get(k, []) for k in ('open', 'high', 'low', 'close', 'volume')}
            timestamps = []
            for ts in data.get('timestamp', data.get('start_Time', [])):
                try:
                    timestamps.append(datetime.fromtimestamp(int(ts)).strftime('%H:%M'))
                except Exception:
                    timestamps.append(str(ts))
            output.append({
                'symbol': symbol, 'bias': bias.upper(), 'name': stock['name'],
                'timestamps': timestamps, 'close': candles['close'],
                **check_ema_touch(symbol, bias.upper(), candles),
            })

        return jsonify({'results': output, 'scanned_at': datetime.now().strftime('%H:%M:%S')})

    except ValueError as e:
        return jsonify({'error': str(e)}), 401
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500


@app.route('/api/stock-info')
def get_stock_info():
    symbol = request.args.get('symbol', '').upper()
    if symbol in STOCK_MAP:
        return jsonify(STOCK_MAP[symbol])
    return jsonify({'error': f'Symbol {symbol} not found in preloaded list'}), 404


if __name__ == '__main__':
    app.run(debug=True, port=5001)
