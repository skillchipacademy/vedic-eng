# Calculation settings and assumptions (Phase 2)

All values below are deterministic computations. No AI model is involved.
Every API response repeats the settings used in its `calculation` object.

## Library

| Item | Value |
|---|---|
| Astronomical engine | Swiss Ephemeris 2.10.03 (C library by Astrodienst) |
| Python binding | `pysweph` 2.10.3.6 (community fork of `pyswisseph`; import name `swisseph`) |
| Ephemeris | **Moshier** analytical ephemeris built into Swiss Ephemeris (no data files) |
| Optional | Set `SWISSEPH_PATH` to a directory of Swiss Ephemeris `.se1` files to use them instead |

If the configured ephemeris is not actually used (Swiss Ephemeris silently
falls back when data files are missing), the engine raises an error instead
of returning results computed by a different ephemeris.

## Coordinate system

| Setting | Value |
|---|---|
| Centre | Geocentric (Earth's centre; no topocentric correction) |
| Position type | Apparent: light-time, annual aberration, gravitational light deflection, nutation |
| Reference plane | Ecliptic of date, true equinox of date |
| Zodiac | **Sidereal**: tropical apparent longitude − Ayanamsa |
| Ayanamsa | **Lahiri** (Chitrapaksha), Swiss Ephemeris `SIDM_LAHIRI` |
| Ayanamsa value | "True" Ayanamsa (includes nutation), consistent with apparent positions |
| Lahiri anchor | 23°15′00.658″ on 1956-03-21 0h TT (Indian Calendar Reform Committee) |

## Lunar nodes

| Setting | Value |
|---|---|
| Default Rahu | **Mean node** (`node_type: "mean"`) |
| Alternative | True (osculating) node (`node_type: "true"`) |
| Ketu | Always exactly Rahu + 180°, latitude negated, same speed, for either convention |
| Retrograde | The mean node always moves backwards; the true node occasionally moves forward |

## Ascendant (Lagna) vs. houses

These are two distinct steps:

1. **Ascendant degree**: the ecliptic longitude rising on the eastern horizon at
   the birth place and moment, computed by Swiss Ephemeris (`houses_ex`) from
   apparent sidereal time, true obliquity and geographic latitude/longitude,
   then made sidereal by subtracting the Ayanamsa.
2. **House assignment**: **whole-sign houses**. The entire sign containing the
   Ascendant is house 1; each following sign is the next house. A planet's house
   depends only on its sign, not its degree.

## Signs, Nakshatras and padas

- 12 signs of exactly 30°, starting at 0° sidereal Aries.
- 27 Nakshatras of exactly 13°20′, starting at 0° sidereal Aries (Ashwini).
- 4 padas of exactly 3°20′ per Nakshatra.
- Lower boundaries are inclusive (exactly 30°00′00″ is Taurus 0°).
- Classification is done in arcminutes, where all these boundaries are integers;
  values are rounded to 1e-9 arcminute only to remove floating-point noise.
- Each Nakshatra also carries its Vimshottari lord (for Phase 3).

## Time handling

| Step | Method |
|---|---|
| Input | Local wall-clock date and time, IANA time zone name (e.g. `Asia/Kolkata`) |
| Conversion | Python `zoneinfo` (IANA tz database; `tzdata` package on Windows) |
| Historical offsets | Applied automatically, e.g. Kolkata LMT +05:53:28 before 1854, Madras Mean Time +05:21:10 in 1870-1906, war time +06:30 in 1941-42 and 1942-45 |
| Nonexistent times | Times skipped by a DST change are **rejected** (`nonexistent_local_time`) |
| Ambiguous times | Times repeated by a DST change are **rejected** (`ambiguous_local_time`) unless `ambiguous_time_resolution` is `earlier` or `later` |
| Julian Day | Computed from the UTC instant (proleptic Gregorian), JD UT |
| UT vs TT | Swiss Ephemeris applies its ΔT model internally (`calc_ut`) |

## Input limits

| Field | Accepted |
|---|---|
| Birth date | 1800-01-01 to 2100-12-31 |
| Birth time | `HH:MM` or `HH:MM:SS`, no UTC offset |
| Latitude | −89.9 to +89.9 (decimal degrees, North positive) |
| Longitude | −180 to +180 (decimal degrees, East positive) |
| Time zone | Any IANA name known to the server's tz database |

## Known limitations

- **Pre-1947 Indian birth times.** Local practice varied (Bombay Time, Calcutta
  Time, local mean time). The IANA database models `Asia/Kolkata` with a single
  history, and `Asia/Kolkata` does not represent Bombay Time (+04:51), for
  example. For old charts, verify the time standard actually recorded.
- **Recorded birth time accuracy.** The Ascendant moves about 1° every
  4 minutes, so a birth time that is a few minutes off can change the Lagna near
  a sign boundary. The engine cannot detect this.
- **High latitudes.** Above the polar circles the Ascendant can move very quickly
  or jump; whole-sign assignment still works, but results are very sensitive to
  birth time.
- **Birthplace search.** The Kundli form can search an offline GeoNames index
  and fill latitude, longitude and IANA time zone from the chosen place;
  coordinates and time zone can still be entered or edited manually. Search
  uses a local SQLite file, not a live geocoding service. It is not deployed
  to production yet, where the form uses manual entry. See
  [places-index.md](places-index.md).
