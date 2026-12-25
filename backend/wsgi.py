"""WSGI entry point.

Development:  python wsgi.py
Production:   gunicorn "wsgi:app"   (configured in Phase 6)
"""

import os

from app import create_app
from app.config import load_environment

load_environment()
app = create_app()

if __name__ == "__main__":
    app.run(
        host=os.environ.get("BACKEND_HOST", "127.0.0.1"),
        port=int(os.environ.get("BACKEND_PORT", "5050")),
        debug=app.config["APP_ENV"] == "development",
    )
