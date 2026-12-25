#!/usr/bin/env python3
"""Fetch independent reference positions from NASA/JPL Horizons.

Writes backend/tests/reference_data/horizons_geocentric.json. Stdlib only.
Run manually when reference data needs refreshing; tests never hit the network.

Quantity 31 = observer-centred ecliptic-of-date longitude/latitude of the
target's apparent position (light-time, deflection, aberration applied),
which corresponds to Swiss Ephemeris' default geocentric apparent tropical
positions.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

API = "https://ssd.jpl.nasa.gov/api/horizons.api"
OUTPUT = (
    Path(__file__).resolve().parents[1]
    / "backend"
    / "tests"
    / "reference_data"
    / "horizons_geocentric.json"
)

BODIES = {
    "sun": "10",
    "moon": "301",
    "mercury": "199",
    "venus": "299",
    "mars": "499",
    "jupiter": "599",
    "saturn": "699",
}

# Julian Days in UT spanning the 20th and 21st centuries.
EPOCHS_JD_UT = [
    2432412.2708333335,  # 1947-08-14 18:30 UT  (1947-08-15 00:00 IST)
    2437299.5,  # 1960-12-31 00:00 UT
    2447892.5,  # 1990-01-01 00:00 UT
    2451545.0,  # 2000-01-01 12:00 UT
    2455197.75,  # 2010-01-01 06:00 UT
    2460389.625,  # 2024-03-20 03:00 UT
]


def fetch_body(command: str) -> tuple[str, str]:
    params = {
        "format": "json",
        "COMMAND": f"'{command}'",
        "OBJ_DATA": "'NO'",
        "MAKE_EPHEM": "'YES'",
        "EPHEM_TYPE": "'OBSERVER'",
        "CENTER": "'500@399'",
        "TLIST": "'" + " ".join(f"{jd:.10f}" for jd in EPOCHS_JD_UT) + "'",
        "TLIST_TYPE": "'JD'",
        "TIME_TYPE": "'UT'",
        "QUANTITIES": "'31'",
        "ANG_FORMAT": "'DEG'",
        "CSV_FORMAT": "'YES'",
        "EXTRA_PREC": "'YES'",
    }
    url = API + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=60) as response:
        payload = json.load(response)
    return payload["result"], payload.get("signature", {}).get("version", "")


def parse_rows(result: str) -> list[dict[str, float]]:
    body = result.split("$$SOE", 1)[1].split("$$EOE", 1)[0]
    rows = []
    for line in body.strip().splitlines():
        cells = [c.strip() for c in line.split(",")]
        numeric = [
            c for c in cells[1:] if c and c.replace(".", "", 1).replace("-", "", 1).isdigit()
        ]
        lon, lat = float(numeric[-2]), float(numeric[-1])
        rows.append({"utc": cells[0], "ecliptic_longitude": lon, "ecliptic_latitude": lat})
    return rows


def main() -> None:
    data: dict[str, object] = {
        "source": "NASA/JPL Horizons System (https://ssd.jpl.nasa.gov/horizons/)",
        "retrieved_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "observer": "Geocentric (500@399)",
        "quantity": "31: apparent ecliptic-of-date longitude/latitude (degrees)",
        "time_scale": "UT",
        "epochs_jd_ut": EPOCHS_JD_UT,
        "bodies": {},
    }
    ephemeris_notes = {}
    for name, command in BODIES.items():
        result, version = fetch_body(command)
        rows = parse_rows(result)
        if len(rows) != len(EPOCHS_JD_UT):
            raise SystemExit(f"{name}: expected {len(EPOCHS_JD_UT)} rows, got {len(rows)}")
        for row, jd in zip(rows, EPOCHS_JD_UT, strict=True):
            row["jd_ut"] = jd
        data["bodies"][name] = rows
        ephemeris_notes[name] = [
            " ".join(line.split())
            for line in result.splitlines()
            if line.startswith(("Target body name", "Center body name"))
        ]
        data["api_version"] = version
    data["header_notes"] = ephemeris_notes

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
