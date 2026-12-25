"""Vedic Astro backend application factory."""

from __future__ import annotations

import logging
from collections.abc import Mapping

from flask import Flask

from app.api.errors import register_error_handlers
from app.api.security_headers import register_security_headers
from app.api.v1 import api_v1
from app.astrology.ephemeris.swiss import SwissEphemeris
from app.config import Settings

__version__ = "0.1.0"


def create_app(
    settings: Settings | None = None,
    overrides: Mapping[str, object] | None = None,
) -> Flask:
    settings = settings or Settings.from_env()

    app = Flask(__name__)
    app.json.sort_keys = False
    app.config.update(settings.to_flask_config())
    app.config["APP_VERSION"] = __version__
    if overrides:
        app.config.update(overrides)

    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    app.extensions["ephemeris"] = SwissEphemeris(settings.ephemeris_path)

    register_error_handlers(app)
    register_security_headers(app)
    app.register_blueprint(api_v1)

    return app
