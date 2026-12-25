# Vimshottari Dasha calculations (Phase 3)

Deterministic calculation only: no interpretation, prediction text or AI.
Every response repeats the settings it used in its `calculation` object.

Code: `backend/app/astrology/dasha/vimshottari.py`
API: `POST /api/v1/dasha/vimshottari` (`backend/app/api/v1/dasha.py`)

## The scheme

| Lord | Ketu | Venus | Sun | Moon | Mars | Rahu | Jupiter | Saturn | Mercury | Total |
|---|---|---|---|---|---|---|---|---|---|---|
| Years | 7 | 20 | 6 | 10 | 7 | 18 | 16 | 19 | 17 | 120 |

- The lord order is not duplicated. It is read from the existing Nakshatra
  table (Ashwini = Ketu, Bharani = Venus, ...), which repeats every nine
  Nakshatras. Only the year values are new data.
- **Birth Nakshatra and lord:** from the Moon's sidereal (Lahiri) longitude,
  using the same classifier as the chart, so the Dasha always matches the
  Nakshatra shown in the Kundli.
- **Elapsed fraction:** computed as an exact fraction from the full-precision
  Moon longitude returned by Swiss Ephemeris, not from the 6-decimal value
  shown by the Kundli API.
- **Balance at birth** = (1 − elapsed fraction) × years of the birth lord.
  The birth Mahadasha's nominal start, before birth, is
  birth − elapsed fraction × its full length.
- **Mahadasha timeline:** ten Mahadashas starting with the birth lord: a full
  cycle plus a repeat of the birth lord. This always covers at least 120 Dasha
  years after birth (for the 1947 chart, 138.07 years).
- **Antardasha:** nine per Mahadasha, starting with the Mahadasha lord and
  following the fixed order. Length = Mahadasha length × lord years / 120.
- **Pratyantardasha:** the same rule applied to an Antardasha. It is a separate
  calculation layer (`subperiods()` on an Antardasha) and is returned only when
  requested.

## Dasha-year convention

Classical texts (BPHS chs. 46–51) fix the proportions but not the length of a
"year". Conventions in use:

| Convention | Days per year | Notes |
|---|---|---|
| **Julian** (`julian_365_25`, **default**) | 365.25 | Most widely used in modern Jyotish software and published Dasha tables |
| **Savana** (`savana_360`) | 360 | 12 × 30 days; followed by some traditional schools. Ends a 19-year Saturn Mahadasha about 100 days earlier than 365.25 |
| Gregorian | 365.2425 | Not implemented; differs from 365.25 by about 3.5 hours per 19 years |
| Sidereal / tropical solar | ≈365.2564 / ≈365.2422 | Not implemented; offered by some software (e.g. Jagannatha Hora options) |

365.25 days is the default because it is the most common convention, **not
because it is universally correct**. The convention is a request option
(`dasha.year_convention`) and is reported in every response
(`calculation.year_convention`, `calculation.year_length_days`).

Sources consulted: Dekho Panchang, "Why Dasha Dates Differ Between Software"
(dekhopanchang.com/en/learn/dasha-year-length); Jagannatha Hora 7.65 release
notes (vedicastrologer.org/jh/update_7.65.htm); the IndiaDivine.org archive
thread "Why vimshottari in 365.25" (posts signed "Narasimha" noting that
Shadbala's varsha bala uses 360-day Savana years and that "there is no
definitive answer at this time"). Retrieved 20 Oct 2026.

## Time arithmetic and rounding policy

- **Unit:** all instants are Python integers counting microseconds since
  1970-01-01T00:00Z (UTC). Python integers are unbounded, so the arithmetic is exact.
- **Exact lengths:** for both conventions, every Mahadasha, Antardasha and
  Pratyantardasha length is a whole number of microseconds. For example, a
  365.25-day year is 31,557,600,000,000 µs; 1/120 of it is 262,980,000,000 µs;
  1/14,400 of it is 2,191,500,000 µs.
- **Single rounding step:** elapsed-before-birth = exact fraction × birth
  Mahadasha length, rounded **once** to the nearest microsecond, **half to
  even**. The engine has no other rounding.
- **No drift:** each child boundary is parent start + exact cumulative offset,
  so children tile their parent exactly. Tests assert, at every level, that the
  first child starts at the parent start, the last child ends at the parent
  end, and each end equals the next start.
- **Intervals** are half-open: start inclusive, end exclusive. At an exact
  boundary instant, the later period is active.
- **API output:** ISO 8601 instants with microseconds where non-zero;
  `duration_years` (9 decimals) and `duration_days` (6 decimals) are rounded
  for display only. `traditional_duration` / `balance.traditional` give
  years-months-days in the notation of printed Dasha tables (12 months of 30
  days, whole notation days rounded half to even). This is notation, not civil
  calendar months.

## Time zones

- The birth moment is converted to UTC by the existing Phase 2 code (IANA tz
  database, historical offsets, DST gap/overlap handling). This is unchanged:
  ambiguous and nonexistent birth times produce the same errors as the Kundli
  endpoint.
- The Dasha timeline is computed entirely in UTC. The same instant entered in
  two different zones gives an identical UTC timeline (tested).
- Each boundary is then converted to the birth time zone for display
  (`start_local`, `end_local`), with the offset in force on that date. For
  example, India's +06:30 war time (1942–45) and US daylight saving appear
  correctly on the respective boundaries.

## Active period

The API reports the active Mahadasha, Antardasha and Pratyantardasha only for
an explicit `dasha.evaluation_datetime` (an ISO datetime with UTC offset). The
server clock is never used. The web page sends the visitor's device time by
default, shows it as "Evaluation date", and lets the visitor pick another date
(evaluated at 12:00 device time). The status is `before_birth` or
`after_timeline` outside the calculated range.

## Limitations

- **Historical civil time.** The timeline depends on the UTC birth instant, so
  every Phase 2 limitation of historical civil time applies. Examples: Bombay or
  Calcutta Time, local mean time before standard time, and records that do not
  say which standard was used. An error of 4 minutes in birth time moves the
  Moon about 2′ and shifts every Dasha date by roughly 6 days (Sun as birth
  lord) to 20 days (Venus).
- **Future time-zone rules.** Local display of future boundaries assumes the
  time-zone rules in today's tz database.
- **Displayed dates only.** The page shows calendar dates in the birth time
  zone. A boundary falling late in the evening in one zone may fall on the next
  date in another zone.
- **Other Dasha systems and year conventions** (Ashtottari, Yogini; Gregorian
  or solar years) are not implemented.
- **Sookshma and deeper levels** are not implemented.
- See [reference-validation.md](reference-validation.md) §9 for what has and
  has not been independently validated.
