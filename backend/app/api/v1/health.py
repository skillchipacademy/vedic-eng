from __future__ import annotations

from datetime import UTC, datetime

from flask import current_app, jsonify

from app.api.v1 import api_v1


@api_v1.get("/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "service": current_app.config["APP_NAME"],
            "version": current_app.config["APP_VERSION"],
            "api_version": "v1",
            "environment": current_app.config["APP_ENV"],
            "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        }
    )
