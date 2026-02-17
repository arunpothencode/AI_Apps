"""
Flask Web Dashboard for the Algo Trading App.
Provides a visual interface to monitor trading activity.
"""
from flask import Flask, render_template, jsonify

from trading_engine import TradingEngine

app = Flask(__name__)
engine = TradingEngine()


@app.route("/")
def dashboard():
    """Render the dashboard page."""
    return render_template("dashboard.html")


@app.route("/api/status")
def api_status():
    """Get current trading engine status."""
    return jsonify(engine.get_status())


@app.route("/api/scan", methods=["GET"])
def api_scan():
    """Trigger a trading scan cycle and return results."""
    try:
        results = engine.run_scan_cycle()
        return jsonify({"status": "success", "data": results})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/positions")
def api_positions():
    """Get active trades/positions."""
    return jsonify({
        "active_trades": engine.get_active_trades(),
    })


@app.route("/api/logs")
def api_logs():
    """Get recent activity logs."""
    return jsonify({"logs": engine.get_activity_log()})


@app.route("/api/connect", methods=["POST"])
def api_connect():
    """Connect to the broker."""
    success = engine.connect()
    return jsonify({"status": "connected" if success else "failed"})


@app.route("/api/disconnect", methods=["POST"])
def api_disconnect():
    """Disconnect from the broker."""
    engine.disconnect()
    return jsonify({"status": "disconnected"})


def create_app():
    """Create and configure the Flask app."""
    return app


if __name__ == "__main__":
    import config
    app.run(host="0.0.0.0", port=config.FLASK_PORT, debug=True)
