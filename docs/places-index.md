# Place index and birthplace search (Phase 4C)

GeoNames place data used by this project is © GeoNames, licensed under
[Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
(CC BY 4.0). Attribute **GeoNames** when the index is shown to users. The data
is provided as-is, without a warranty of accuracy or completeness.

## What the builder accepts

`backend/scripts/build_places_index.py` reads three GeoNames dump files and
writes a SQLite database:

| Input | GeoNames file | Role |
| --- | --- | --- |
| `--cities` | `cities1000.txt` (unzipped) | One tab-separated geoname row per place |
| `--admin1` | `admin1CodesASCII.txt` | `CC.admin1` code to division name |
| `--countries` | `countryInfo.txt` | ISO country code to country name |

The cities columns are the 19 fields documented in the
[GeoNames readme](https://download.geonames.org/export/dump/readme.txt):
geoname id, name, ASCII name, comma-separated alternate names, latitude,
longitude, feature class and code, country code, alternate country codes,
admin1–admin4, population, elevation, DEM, IANA timezone, modification date.

Rows are rejected, and counted, when:

- the line is not 19 columns, or an id, name, population or date cannot be read
  (`rows_rejected_malformed`);
- latitude is outside −90…90 or longitude is outside −180…180
  (`rows_rejected_coordinates`);
- the timezone is not in Python's IANA set, the same set the Kundli API accepts
  (`rows_rejected_timezone`);
- the geoname id was already accepted (`rows_rejected_duplicate`).

A missing country or admin1 name does not drop the place. The code is stored
in place of the name and `unresolved_country` or `unresolved_admin1` is counted.

`--dataset-date YYYY-MM-DD` is the publisher's extract date. If omitted, the
builder stores the latest modification date among rows that were readable,
including rows later rejected for coordinates or timezone. That fallback is
reproducible from the file; it is not the extract date.

Every build records builder version `1`, schema version `1`, the three source
names, the SHA-256 of each input file, and the row counts in `build_info`.
The same inputs produce the same logical database. Compare `iterdump()`, not
the file bytes: SQLite headers can differ across library versions. No clock
time is stored.

Generated databases stay out of Git. `*.sqlite` is already ignored. Write the
file outside the repository, or under a gitignored directory such as
`backend/.cache/places.sqlite`.

```bash
cd backend
python scripts/build_places_index.py \
  --cities /path/to/cities1000.txt \
  --admin1 /path/to/admin1CodesASCII.txt \
  --countries /path/to/countryInfo.txt \
  --dataset-date 2026-10-23 \
  --source-cities cities1000 \
  --source-admin1 admin1CodesASCII \
  --source-countries countryInfo \
  --output /path/to/places.sqlite
```

The script does not download anything and does not use an API key. Download
the three files from `https://download.geonames.org/export/dump/` first and
unzip `cities1000.zip`.

## Database

`places` holds one row per accepted geoname id: name, ASCII name, country code
and name, admin1 code and name, latitude, longitude, IANA timezone, population,
feature class, feature code, and the source modification date.

`place_names` holds the primary name, the ASCII name, and each alternate name.
`name_key` is the name folded to lower case with accents removed. The primary
key is `(geoname_id, name_key, kind)` with `kind` of `primary`, `ascii` or
`alternate`.

`idx_place_names_name_key` supports exact match (`name_key = ?`) and prefix
match (`name_key >= ? AND name_key < ?` using `name_prefix_bounds`). Alternate
names are rows in the same table, so the same index covers them. `LIKE` is not
the supported prefix query: SQLite's default `LIKE` is case-insensitive and
does not reliably use this index.

Open the file read-only (`file:…?mode=ro`). The builder does not require the
database to be writable at runtime.

## Search endpoint

`GET /api/v1/places/search?q=mysuru&limit=8` reads `PLACES_DB_PATH`. The path
is empty unless that environment variable is set. The connection is read-only
(`mode=ro`, `query_only`) and is closed after the query. The process does not
load the name table into memory.

`q` is required, stripped, and must be 2 to 100 characters. After accents are
removed it must still contain at least 2 letters or digits. `limit` defaults
to 8 and must be a whole number from 1 to 8. Invalid input is HTTP 422 and
the error does not repeat the query.

Matching uses `name_key`, so search is case- and accent-insensitive and
includes primary, ASCII, and alternate names (including historical names such
as Bombay). Results are ordered by:

1. exact `name_key` match, then prefix match;
2. population, highest first;
3. name, then geoname id.

A place is returned once. The displayed matched name prefers the primary name,
then the ASCII name, then an alternate. Latitude must be within ±89.9°, the
same limit as Kundli requests, and longitude within ±180°. Timezones that are
not in the installed IANA set are dropped. A missing, unconfigured, or
unreadable database is HTTP 503 `places_unavailable`, not an empty result
list. The query is not written to the log.

```json
{
  "query": "Bombay",
  "limit": 8,
  "results": [
    {
      "geoname_id": 1275339,
      "name": "Mumbai",
      "matched_name": "Bombay",
      "matched_kind": "alternate",
      "match": "exact",
      "country_code": "IN",
      "country_name": "India",
      "admin1_code": "16",
      "admin1_name": "Maharashtra",
      "latitude": 19.07283,
      "longitude": 72.88261,
      "timezone": "Asia/Kolkata",
      "population": 12691836
    }
  ],
  "attribution": {
    "name": "GeoNames",
    "license": "CC BY 4.0",
    "license_url": "https://creativecommons.org/licenses/by/4.0/"
  }
}
```

## Test fixture provenance

Retrieved 23 October 2026, before `cities1000.zip` was downloaded. Nothing
here is a byte-for-byte slice of that file.

After the full download the same day, each fixture row was compared with the
official `cities1000.txt` row for its id. Name, ASCII name, coordinates,
country, admin1 code, population, timezone and modification date match
exactly for all six places. Each fixture's alternate names are a strict subset
of the official `alternatenames` column. The fixtures were not changed.

`backend/tests/fixtures/geonames/cities1000_sample.txt` is six places in the
19-column dump layout, assembled from the live GeoNames record for each id:

| Geoname id | Name | Region | Timezone |
| --- | --- | --- | --- |
| 1262321 | Mysuru | Karnataka, India | Asia/Kolkata |
| 1277333 | Bengaluru | Karnataka, India | Asia/Kolkata |
| 1275339 | Mumbai | Maharashtra, India | Asia/Kolkata |
| 1264527 | Chennai | Tamil Nadu, India | Asia/Kolkata |
| 1269843 | Hyderabad | Telangana, India | Asia/Kolkata |
| 1176734 | Hyderabad | Sindh, Pakistan | Asia/Karachi |

For each id, the name, ASCII name, coordinates, feature codes, country,
admin codes, population, elevation and DEM come from the record embedded in
`https://www.geonames.org/<id>/<name>.html`. The timezone comes from that
record's `timeZoneId`. The modification date is `dcterms:modified` on
`https://sws.geonames.org/<id>/about.rdf`. Alternate names are that record's
`alternateNames`, in published order, with duplicates removed. Entries whose
language is `link`, `wkdt`, `post`, `iata`, `icao`, `unlc`, `faac` or `abbr`,
and any value containing a comma, tab or URL, were left out so the line stays
valid tab-separated text. That list is not the `alternatenames` convenience
column GeoNames writes into `cities1000.zip`, and these dates may differ from
that column too. The rows are ordered by geoname id.

`admin1CodesASCII_sample.txt` is a verbatim excerpt of
`admin1CodesASCII.txt` (the `IN.40`, `IN.25`, `IN.16`, `IN.19` and `PK.05`
lines, in file order). `countryInfo_sample.txt` is a verbatim excerpt of
`countryInfo.txt`: the `#ISO` column-header comment plus the `IN` and `PK`
rows.

The full reference files, downloaded that day only to copy those lines, were:

| File | Last-Modified | Bytes | SHA-256 |
| --- | --- | --- | --- |
| `admin1CodesASCII.txt` | Fri, 23 Oct 2026 01:55:51 GMT | 151,583 | `55153d45d5347e658eed69c1064563e929c6e199d51ed0649a61d2e629711d44` |
| `countryInfo.txt` | Fri, 23 Oct 2026 02:01:19 GMT | 31,690 | `c55f638cfaafb4fe45a9aa15120a0f1f78e8a34a8e1847d7b9320cf740fbc9ab` |

Those checksums are of the full files, not of the excerpts committed here.
The builder records the checksum of whatever files it is given.

