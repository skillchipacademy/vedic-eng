"""Birthplace lookup interface.

Phase 2 uses manually entered coordinates and IANA time zone, so no
external geocoding service is required. A concrete provider (and a
coordinates -> time-zone resolver) can be plugged in later by implementing
`Geocoder` without changing the Kundli engine or API contract.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class GeocodeResult:
    display_name: str
    latitude: float
    longitude: float
    timezone: str  # IANA name, e.g. "Asia/Kolkata"
    source: str


class GeocodingUnavailableError(RuntimeError):
    """No geocoding provider is configured."""


class PlaceNotFoundError(LookupError):
    """The provider could not resolve the query."""


class Geocoder(Protocol):
    def search(self, query: str, *, limit: int = 5) -> list[GeocodeResult]:
        """Return candidate places, best match first. Raise PlaceNotFoundError if none."""
        ...


class UnconfiguredGeocoder:
    def search(self, query: str, *, limit: int = 5) -> list[GeocodeResult]:
        raise GeocodingUnavailableError(
            "Automatic birthplace lookup is not available yet. "
            "Please enter latitude, longitude and time zone manually."
        )
