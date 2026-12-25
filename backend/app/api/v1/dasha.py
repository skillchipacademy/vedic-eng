"""Vimshottari Dasha endpoint. Birth details are processed in memory and never stored.

The active period is reported only for an explicitly supplied evaluation
datetime; the server clock is never consulted.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any
from zoneinfo import ZoneInfo

from flask import jsonify

from app.api.v1 import api_v1
from app.api.v1.kundli import calculate_kundli
from app.api.v1.schemas import VimshottariRequest
from app.api.validation import parse_json_body
from app.astrology.dasha.vimshottari import (
    DASHA_ENGINE_VERSION,
    DASHA_YEARS,
    LEVEL_NAMES,
    MICROSECONDS_PER_DAY,
    SEQUENCE,
    TOTAL_YEARS,
    YEAR_LENGTH_DAYS,
    DashaPeriod,
    VimshottariTimeline,
    calculate_vimshottari,
    from_microseconds,
    subperiods,
    to_microseconds,
    traditional_ymd,
)
from app.astrology.ephemeris.swiss import library_version
from app.astrology.ephemeris.time import format_utc_offset
from app.astrology.kundli.engine import ENGINE_VERSION, PLANET_NAMES, Kundli

DISCLAIMER = (
    "Vimshottari Dasha periods are a traditional Jyotish timing framework derived "
    "from the Moon's position at birth. They are not scientifically established "
    "predictions. Calendar dates depend on the Dasha-year convention selected."
)
ROUNDING_POLICY = (
    "Instants are integer microseconds (UTC). The birth balance is rounded once to the "
    "nearest microsecond (half to even); all other boundaries are exact."
)


@api_v1.post("/dasha/vimshottari")
def dasha_vimshottari():
    body = parse_json_body(VimshottariRequest)
    kundli = calculate_kundli(body)
    options = body.dasha
    timeline = calculate_vimshottari(
        kundli.moon.position.longitude, kundli.time.utc, options.year_convention
    )
    zone = ZoneInfo(body.timezone)
    expand = {(ref.mahadasha, ref.antardasha) for ref in options.pratyantardasha_for}

    evaluation = None
    if options.evaluation_datetime is not None:
        evaluation = _evaluation(timeline, to_microseconds(options.evaluation_datetime), zone)

    return jsonify(
        {
            "system": "vimshottari",
            "birth_details": {
                "timezone": body.timezone,
                "utc_datetime": _utc(timeline.birth),
                "local_datetime": kundli.time.local.isoformat(),
                "utc_offset": format_utc_offset(kundli.time.utc_offset),
            },
            "calculation": _calculation(kundli, timeline),
            "moon": _moon(timeline),
            "balance": _balance(timeline, zone),
            "evaluation": evaluation,
            "coverage": {
                "start_utc": _utc(timeline.start),
                "end_utc": _utc(timeline.end),
                "years_after_birth": round(
                    float(Fraction(timeline.end - timeline.birth, timeline.year_length)), 9
                ),
            },
            "mahadashas": [
                _mahadasha(md, timeline, zone, options.include_antardashas, expand)
                for md in timeline.mahadashas
            ],
            "disclaimer": DISCLAIMER,
        }
    )


def _utc(instant: int) -> str:
    return from_microseconds(instant).isoformat().replace("+00:00", "Z")


def _local(instant: int, zone: ZoneInfo) -> str:
    return from_microseconds(instant).astimezone(zone).isoformat()


def _calculation(kundli: Kundli, timeline: VimshottariTimeline) -> dict[str, Any]:
    days = YEAR_LENGTH_DAYS[timeline.convention]
    return {
        "year_convention": timeline.convention.value,
        "year_length_days": float(days),
        "total_years": TOTAL_YEARS,
        "sequence": [{"lord": lord, "years": DASHA_YEARS[lord]} for lord in SEQUENCE],
        "moon_reference": "sidereal_moon_longitude",
        "ayanamsa": kundli.settings.ayanamsa.value,
        "node_type": kundli.settings.node_type.value,
        "time_unit": "microsecond",
        "rounding": ROUNDING_POLICY,
        "intervals": "start inclusive, end exclusive",
        "ephemeris": kundli.ephemeris,
        "library": f"Swiss Ephemeris {library_version()}",
        "engine_version": DASHA_ENGINE_VERSION,
        "kundli_engine_version": ENGINE_VERSION,
    }


def _moon(timeline: VimshottariTimeline) -> dict[str, Any]:
    balance = timeline.balance
    nak = balance.nakshatra.nakshatra
    return {
        "longitude": round(timeline.moon_longitude, 9),
        "nakshatra": {"number": nak.number, "name": nak.name, "hindi": nak.hindi},
        "pada": balance.nakshatra.pada,
        "nakshatra_lord": balance.lord,
        "fraction_elapsed": round(float(balance.fraction_elapsed), 12),
        "fraction_remaining": round(float(1 - balance.fraction_elapsed), 12),
    }


def _ymd(duration: int, year_length: int) -> dict[str, int]:
    years, months, days = traditional_ymd(duration, year_length)
    return {"years": years, "months": months, "days": days}


def _balance(timeline: VimshottariTimeline, zone: ZoneInfo) -> dict[str, Any]:
    balance = timeline.balance
    end = timeline.birth + balance.remaining
    return {
        "lord": balance.lord,
        "lord_name": PLANET_NAMES[balance.lord][0],
        "years": round(float(Fraction(balance.remaining, timeline.year_length)), 9),
        "days": round(balance.remaining / MICROSECONDS_PER_DAY, 6),
        "traditional": _ymd(balance.remaining, timeline.year_length),
        "elapsed_before_birth_years": round(
            float(Fraction(balance.elapsed, timeline.year_length)), 9
        ),
        "end_utc": _utc(end),
        "end_local": _local(end, zone),
    }


def _period(p: DashaPeriod, timeline: VimshottariTimeline, zone: ZoneInfo) -> dict[str, Any]:
    name, sanskrit, _hindi, abbreviation = PLANET_NAMES[p.lord]
    return {
        "level": LEVEL_NAMES[p.level],
        "index": p.path[-1],
        "path": list(p.path),
        "lord": p.lord,
        "lord_name": name,
        "lord_sanskrit": sanskrit,
        "abbreviation": abbreviation,
        "start_utc": _utc(p.start),
        "end_utc": _utc(p.end),
        "start_local": _local(p.start, zone),
        "end_local": _local(p.end, zone),
        "duration_years": round(float(Fraction(p.duration, timeline.year_length)), 9),
        "duration_days": round(p.duration / MICROSECONDS_PER_DAY, 6),
        "traditional_duration": _ymd(p.duration, timeline.year_length),
        "starts_before_birth": p.start < timeline.birth,
        "ends_before_birth": p.end <= timeline.birth,
    }


def _mahadasha(
    md: DashaPeriod,
    timeline: VimshottariTimeline,
    zone: ZoneInfo,
    include_antardashas: bool,
    expand: set[tuple[int, int]],
) -> dict[str, Any]:
    result = _period(md, timeline, zone)
    result["is_birth_mahadasha"] = md.contains(timeline.birth)
    if not include_antardashas:
        result["antardashas"] = None
        return result
    antardashas = []
    for ad in subperiods(md):
        item = _period(ad, timeline, zone)
        item["pratyantardashas"] = (
            [_period(pd, timeline, zone) for pd in subperiods(ad)] if ad.path in expand else None
        )
        antardashas.append(item)
    result["antardashas"] = antardashas
    return result


def _evaluation(timeline: VimshottariTimeline, instant: int, zone: ZoneInfo) -> dict[str, Any]:
    chain = timeline.active(instant)
    if chain is None:
        status = "before_birth" if instant < timeline.birth else "after_timeline"
    else:
        status = "active"
    levels = dict.fromkeys(LEVEL_NAMES.values())
    for period in chain or ():
        levels[LEVEL_NAMES[period.level]] = _period(period, timeline, zone)
    return {
        "datetime_utc": _utc(instant),
        "datetime_local": _local(instant, zone),
        "status": status,
        **levels,
    }
