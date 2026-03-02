import sys
import os

# Add parent directory to path so Vercel can find app.py, templates/, static/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from app import app
except Exception as e:
    # Fallback: surface the import error so we can diagnose on Vercel
    from flask import Flask, jsonify
    app = Flask(__name__)

    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def error_page(path):
        return jsonify({
            'error': 'App failed to load',
            'details': str(e),
            'type': type(e).__name__,
            'python_version': sys.version
        }), 500

# Vercel looks for an `app` variable in the serverless function
