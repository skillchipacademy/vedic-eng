"""Application settings loaded from environment variables.

All deployment-specific values (product name, domain, secrets, database
credentials, AI model) come from the environment so the same code runs on a
developer laptop, the VPS, or a future domain without source changes.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

INSECURE_SECRET_PLACEHOLDERS = frozenset({"", "change-me", "changeme", "dev", "secret"})
VALID_ENVIRONMENTS = frozenset({"development", "testing", "production"})

# The only value that turns on the authenticated beta preview of
# unverified interpretations. Anything else means verified-only.
INTERPRETATION_PREVIEW_UNVERIFIED_BETA = "unverified-beta"
MIN_PREVIEW_PROXY_SECRET_LENGTH = 32

REPO_ROOT = Path(__file__).resolve().parents[3]


logger = logging.getLogger(__name__)


class ConfigurationError(RuntimeError):
    """Raised when the environment does not describe a valid configuration."""


def is_strong_preview_proxy_secret(secret: object, secret_key: object) -> bool:
    """The Nginx-to-Gunicorn preview secret must be long, not a placeholder,
    and distinct from `SECRET_KEY` so one leak does not expose the other."""
    return (
        isinstance(secret, str)
        and len(secret) >= MIN_PREVIEW_PROXY_SECRET_LENGTH
        and secret.lower() not in INSECURE_SECRET_PLACEHOLDERS
        and secret != secret_key
    )


def load_environment() -> None:
    """Load variables from `.env` files without overriding real env vars.

    The repository-root `.env` is shared with the frontend tooling; an
    optional `backend/.env` can override it for backend-only values.
    """
    load_dotenv(REPO_ROOT / ".env", override=False)
    load_dotenv(REPO_ROOT / "backend" / ".env", override=False)


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_tagline: str
    app_env: str
    secret_key: str
    log_level: str
    public_base_url: str
    ephemeris_path: str | None = None
    places_db_path: str | None = None
    interpretation_preview: str | None = None
    interpretation_preview_proxy_secret: str | None = None

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        env = os.environ if env is None else env

        app_env = env.get("APP_ENV", "development").strip().lower()
        if app_env not in VALID_ENVIRONMENTS:
            raise ConfigurationError(
                f"APP_ENV must be one of {sorted(VALID_ENVIRONMENTS)}, got {app_env!r}"
            )

        secret_key = env.get("SECRET_KEY", "").strip()
        if app_env == "production" and (
            secret_key.lower() in INSECURE_SECRET_PLACEHOLDERS or len(secret_key) < 32
        ):
            raise ConfigurationError(
                "SECRET_KEY must be set to a random value of at least 32 characters in production"
            )
        if not secret_key:
            secret_key = "insecure-development-key"

        interpretation_preview, preview_proxy_secret = _interpretation_preview_from_env(
            env, secret_key
        )

        return cls(
            app_name=env.get("APP_NAME", "Vedic Astro").strip() or "Vedic Astro",
            app_tagline=env.get("APP_TAGLINE", "Ancient Wisdom. Modern Intelligence.").strip(),
            app_env=app_env,
            secret_key=secret_key,
            log_level=env.get("LOG_LEVEL", "INFO").strip().upper() or "INFO",
            public_base_url=env.get("PUBLIC_BASE_URL", "http://localhost:5173").strip(),
            ephemeris_path=env.get("SWISSEPH_PATH", "").strip() or None,
            places_db_path=env.get("PLACES_DB_PATH", "").strip() or None,
            interpretation_preview=interpretation_preview,
            interpretation_preview_proxy_secret=preview_proxy_secret,
        )

    def to_flask_config(self) -> dict[str, object]:
        return {
            "APP_NAME": self.app_name,
            "APP_TAGLINE": self.app_tagline,
            "APP_ENV": self.app_env,
            "SECRET_KEY": self.secret_key,
            "LOG_LEVEL": self.log_level,
            "PUBLIC_BASE_URL": self.public_base_url,
            "TESTING": self.app_env == "testing",
            "MAX_CONTENT_LENGTH": 1 * 1024 * 1024,
            "PLACES_DB_PATH": self.places_db_path,
            "INTERPRETATION_PREVIEW": self.interpretation_preview,
            "INTERPRETATION_PREVIEW_PROXY_SECRET": self.interpretation_preview_proxy_secret,
        }


def _interpretation_preview_from_env(
    env: Mapping[str, str], secret_key: str
) -> tuple[str | None, str | None]:
    """Fail closed: an invalid preview value or weak proxy secret disables
    the preview (verified-only) instead of stopping the service."""
    raw_preview = env.get("INTERPRETATION_PREVIEW", "").strip()
    raw_secret = env.get("INTERPRETATION_PREVIEW_PROXY_SECRET", "").strip()

    if not raw_preview:
        return None, None
    if raw_preview != INTERPRETATION_PREVIEW_UNVERIFIED_BETA:
        logger.warning(
            "INTERPRETATION_PREVIEW has an unrecognised value; serving verified "
            "interpretations only"
        )
        return None, None
    if not is_strong_preview_proxy_secret(raw_secret, secret_key):
        logger.warning(
            "INTERPRETATION_PREVIEW is set but INTERPRETATION_PREVIEW_PROXY_SECRET is "
            "missing, weak or equal to SECRET_KEY; serving verified interpretations only"
        )
        return None, None
    return raw_preview, raw_secret
