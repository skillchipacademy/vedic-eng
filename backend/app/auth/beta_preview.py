"""Trusted-proxy authorization for the beta interpretation preview.

The application has no login system. Beta testers authenticate to Nginx
(HTTP Basic Authentication), and Nginx, which is the only client that can
reach Gunicorn on loopback, vouches for them by setting two request
headers on the proxied request:

- `X-Vedicastro-Preview-Proxy-Secret`: a shared secret known only to Nginx
  and this service (`INTERPRETATION_PREVIEW_PROXY_SECRET`). A browser
  cannot supply it because it never sees it.
- `X-Vedicastro-Beta-User`: the authenticated username (`$remote_user`).
  It is only trusted together with the secret, and it is never logged.

Every check fails closed: a non-production `APP_ENV`, a missing or
unrecognised preview setting, a weak secret, a non-loopback peer, a wrong
or missing secret, or a missing/malformed username all mean verified-only.
"""

from __future__ import annotations

import hmac
import re
from collections.abc import Mapping

from flask import Request

from app.config.settings import (
    INTERPRETATION_PREVIEW_UNVERIFIED_BETA,
    is_strong_preview_proxy_secret,
)

PREVIEW_PROXY_SECRET_HEADER = "X-Vedicastro-Preview-Proxy-Secret"
BETA_USER_HEADER = "X-Vedicastro-Beta-User"

# Gunicorn binds to 127.0.0.1 and the app applies no proxy-header rewriting
# (no ProxyFix), so `remote_addr` is the real TCP peer: the local Nginx.
TRUSTED_PROXY_ADDRESSES = frozenset({"127.0.0.1", "::1"})

_BETA_USERNAME = re.compile(r"[A-Za-z0-9._@-]{1,64}")


def beta_preview_authorized(config: Mapping[str, object], request: Request) -> bool:
    if config.get("APP_ENV") != "production":
        return False
    if config.get("INTERPRETATION_PREVIEW") != INTERPRETATION_PREVIEW_UNVERIFIED_BETA:
        return False

    secret = config.get("INTERPRETATION_PREVIEW_PROXY_SECRET")
    if not isinstance(secret, str) or not is_strong_preview_proxy_secret(
        secret, config.get("SECRET_KEY")
    ):
        return False

    if request.remote_addr not in TRUSTED_PROXY_ADDRESSES:
        return False

    supplied = request.headers.get(PREVIEW_PROXY_SECRET_HEADER, "")
    if not supplied or not hmac.compare_digest(supplied.encode("utf-8"), secret.encode("utf-8")):
        return False

    username = request.headers.get(BETA_USER_HEADER, "")
    return _BETA_USERNAME.fullmatch(username) is not None
