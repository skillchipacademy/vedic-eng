"""Kundli endpoints. Birth details are processed in memory and never stored."""

from __future__ import annotations

from typing import Any

from flask import current_app, jsonify

from app.api.errors import ApiError
from app.api.v1 import api_v1
from app.api.v1.schemas import BirthDetailsIn, KundliGenerateRequest
from app.api.validation import parse_json_body
from app.astrology.ephemeris.swiss import EphemerisError, SwissEphemeris, library_version
from app.astrology.ephemeris.time import (
    AmbiguousLocalTimeError,
    BirthTimeError,
    format_utc_offset,
)
from app.astrology.kundli.engine import (
    ENGINE_VERSION,
    PLANET_NAMES,
    BirthInput,
    CalculationSettings,
    Kundli,
    PointPosition,
    generate_kundli,
)
from app.astrology.zodiac import Sign, format_dms

DISCLAIMER = (
    "Planetary positions are astronomical calculations. Astrological meanings "
    "attached to them are traditional beliefs, not scientifically validated predictions."
)


@api_v1.post("/kundli/generate")
def kundli_generate():
    body = parse_json_body(KundliGenerateRequest)
    kundli = calculate_kundli(body, name=body.name, place_name=body.place_name)
    return jsonify(serialize_kundli(kundli))


def calculate_kundli(
    body: BirthDetailsIn, name: str = "", place_name: str | None = None
) -> Kundli:
    """Run the chart engine, mapping time and ephemeris failures to API errors."""
    birth = BirthInput(
        name=name,
        birth_date=body.birth_date,
        birth_time=body.birth_time,
        latitude=body.latitude,
        longitude=body.longitude,
        timezone=body.timezone,
        place_name=place_name,
        ambiguity=body.ambiguous_time_resolution,
    )
    settings = CalculationSettings(
        ayanamsa=body.settings.ayanamsa, node_type=body.settings.node_type
    )
    ephemeris: SwissEphemeris = current_app.extensions["ephemeris"]

    try:
        return generate_kundli(birth, settings, ephemeris)
    except AmbiguousLocalTimeError as exc:
        raise ApiError(422, exc.code, str(exc), _ambiguity_options(exc)) from None
    except BirthTimeError as exc:
        details = [{"field": "birth_time", "message": str(exc)}]
        raise ApiError(422, exc.code, str(exc), details) from None
    except EphemerisError:
        current_app.logger.exception("Ephemeris calculation failed")
        raise ApiError(500, "calculation_failed", "The chart could not be calculated.") from None


def _ambiguity_options(exc: AmbiguousLocalTimeError) -> list[dict[str, Any]]:
    options = []
    for option, moment in (("earlier", exc.earlier), ("later", exc.later)):
        offset = format_utc_offset(moment.utcoffset())
        options.append(
            {
                "field": "ambiguous_time_resolution",
                "option": option,
                "utc_offset": offset,
                "message": f"Use '{option}' for UTC offset {offset}",
            }
        )
    return options


def _sign(sign: Sign) -> dict[str, Any]:
    return {
        "number": sign.number,
        "name": sign.name,
        "sanskrit": sign.sanskrit,
        "hindi": sign.hindi,
    }


def _point(pos: PointPosition) -> dict[str, Any]:
    nak = pos.nakshatra
    return {
        "longitude": round(pos.longitude, 6),
        "longitude_dms": format_dms(pos.longitude),
        "sign": _sign(pos.sign),
        "degree_in_sign": round(pos.degree_in_sign, 6),
        "degree_in_sign_dms": format_dms(pos.degree_in_sign),
        "nakshatra": {
            "number": nak.nakshatra.number,
            "name": nak.nakshatra.name,
            "hindi": nak.nakshatra.hindi,
            "lord": nak.nakshatra.lord,
            "pada": nak.pada,
            "degrees_into": round(nak.degrees_into_nakshatra, 6),
            "fraction_elapsed": round(nak.fraction_elapsed, 6),
        },
    }


def serialize_kundli(k: Kundli) -> dict[str, Any]:
    t = k.time
    moon = k.moon
    return {
        "birth_details": {
            "name": k.birth.name,
            "place_name": k.birth.place_name,
            "birth_date": k.birth.birth_date.isoformat(),
            "birth_time": k.birth.birth_time.isoformat(),
            "latitude": k.birth.latitude,
            "longitude": k.birth.longitude,
            "timezone": t.timezone,
            "local_datetime": t.local.isoformat(),
            "utc_offset": format_utc_offset(t.utc_offset),
            "timezone_abbreviation": t.tz_abbreviation,
            "is_dst": bool(t.dst_offset) if t.dst_offset is not None else None,
            "was_ambiguous": t.was_ambiguous,
        },
        "utc_datetime": t.utc.isoformat().replace("+00:00", "Z"),
        "julian_day_ut": round(k.jd_ut, 8),
        "calculation": {
            "zodiac": "sidereal",
            "ayanamsa": k.settings.ayanamsa.value,
            "ayanamsa_value": round(k.ayanamsa_value, 6),
            "ayanamsa_dms": format_dms(k.ayanamsa_value),
            "node_type": k.settings.node_type.value,
            "house_system": "whole_sign",
            "positions": "geocentric_apparent",
            "ephemeris": k.ephemeris,
            "library": f"Swiss Ephemeris {library_version()}",
            "engine_version": ENGINE_VERSION,
        },
        "lagna": _point(k.lagna),
        "moon_sign": _sign(moon.position.sign),
        "birth_nakshatra": _point(moon.position)["nakshatra"],
        "planets": [
            {
                "id": p.id,
                "name": PLANET_NAMES[p.id][0],
                "sanskrit": PLANET_NAMES[p.id][1],
                "hindi": PLANET_NAMES[p.id][2],
                "abbreviation": PLANET_NAMES[p.id][3],
                **_point(p.position),
                "latitude": round(p.latitude, 6),
                "speed": round(p.speed, 6),
                "is_retrograde": p.is_retrograde,
                "house": p.house,
            }
            for p in k.planets
        ],
        "houses": [
            {"number": h.number, "sign": _sign(h.sign), "planets": h.planets} for h in k.houses
        ],
        "disclaimer": DISCLAIMER,
    }
