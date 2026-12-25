"""Birthplace search. The query is not logged and is not sent off this server."""

from __future__ import annotations

from flask import current_app, jsonify, request

from app.api.errors import ApiError
from app.api.v1 import api_v1
from app.api.v1.schemas import MAX_ABS_LATITUDE
from app.services.places_index import (
    GEONAMES_ATTRIBUTION,
    GEONAMES_LICENSE,
    GEONAMES_LICENSE_URL,
    name_key,
)
from app.services.places_search import (
    MAX_QUERY_LENGTH,
    MAX_RESULTS,
    MIN_QUERY_LENGTH,
    OfflinePlaceIndex,
    PlacesUnavailableError,
)

_UNAVAILABLE = (
    "Place search is not available right now. "
    "Enter latitude, longitude and time zone manually."
)


def _invalid(details: list[dict[str, str]]) -> ApiError:
    return ApiError(422, "validation_error", "Some fields are invalid.", details)


def _search_arguments() -> tuple[str, int]:
    """Validate ``q`` and ``limit`` without copying their values into errors."""
    details: list[dict[str, str]] = []
    query = ""
    if "q" not in request.args:
        details.append({"field": "q", "message": "Enter a place name."})
    else:
        query = request.args.get("q", "").strip()
        if len(query) < MIN_QUERY_LENGTH:
            details.append(
                {"field": "q", "message": f"Enter at least {MIN_QUERY_LENGTH} characters."}
            )
        elif len(query) > MAX_QUERY_LENGTH:
            details.append(
                {"field": "q", "message": f"Enter at most {MAX_QUERY_LENGTH} characters."}
            )
        elif len(name_key(query)) < MIN_QUERY_LENGTH:
            details.append(
                {"field": "q", "message": f"Enter at least {MIN_QUERY_LENGTH} letters or digits."}
            )

    limit = MAX_RESULTS
    if "limit" in request.args:
        raw_limit = request.args.get("limit", "")
        if not raw_limit.isdigit() or not 1 <= int(raw_limit) <= MAX_RESULTS:
            details.append(
                {"field": "limit", "message": f"Enter a whole number from 1 to {MAX_RESULTS}."}
            )
        else:
            limit = int(raw_limit)

    if details:
        raise _invalid(details)
    return query, limit


@api_v1.get("/places/search")
def search_places():
    query, limit = _search_arguments()
    index = OfflinePlaceIndex(current_app.config.get("PLACES_DB_PATH"))
    try:
        matches = index.search(query, limit=limit, max_abs_latitude=MAX_ABS_LATITUDE)
    except PlacesUnavailableError:
        current_app.logger.warning("Place search database is unavailable")
        raise ApiError(503, "places_unavailable", _UNAVAILABLE) from None
    return jsonify(
        {
            "query": query,
            "limit": limit,
            "results": [match.to_dict() for match in matches],
            "attribution": {
                "name": GEONAMES_ATTRIBUTION,
                "license": GEONAMES_LICENSE,
                "license_url": GEONAMES_LICENSE_URL,
            },
        }
    )
