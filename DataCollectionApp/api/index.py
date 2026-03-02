import sys
import os

# Add parent directory to path so Vercel can find app.py, templates/, static/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app

# Vercel looks for an `app` variable in the serverless function
