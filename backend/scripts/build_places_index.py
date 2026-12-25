#!/usr/bin/env python3
"""Build a read-only SQLite place index from GeoNames dump files.

GeoNames data is published under CC BY 4.0:
https://creativecommons.org/licenses/by/4.0/

The output database is a generated artifact. Write it outside the repository
or give it a ``.sqlite`` name (already gitignored). This script does not
download data and does not contact the network.

Example, from the backend directory:

    python scripts/build_places_index.py \
        --cities /path/to/cities1000.txt \
        --admin1 /path/to/admin1CodesASCII.txt \
        --countries /path/to/countryInfo.txt \
        --dataset-date 2026-10-23 \
        --source-cities cities1000 \
        --output ../var/places.sqlite
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.places_index import PlacesIndexBuildError, build_places_index  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build a GeoNames place index (CC BY 4.0). The database is not committed.",
    )
    parser.add_argument(
        "--cities",
        type=Path,
        required=True,
        help="GeoNames cities extract, tab-separated",
    )
    parser.add_argument("--admin1", type=Path, required=True, help="GeoNames admin1CodesASCII.txt")
    parser.add_argument("--countries", type=Path, required=True, help="GeoNames countryInfo.txt")
    parser.add_argument("--output", type=Path, required=True, help="SQLite index to write")
    parser.add_argument(
        "--dataset-date",
        help="Publisher extract date, YYYY-MM-DD. Defaults to the latest row modification date.",
    )
    parser.add_argument("--source-cities", help="Cities dataset name recorded in the index")
    parser.add_argument("--source-admin1", help="Admin1 dataset name recorded in the index")
    parser.add_argument("--source-countries", help="Country dataset name recorded in the index")
    args = parser.parse_args(argv)
    try:
        result = build_places_index(
            args.cities,
            args.admin1,
            args.countries,
            args.output,
            dataset_date=args.dataset_date,
            source_cities=args.source_cities,
            source_admin1=args.source_admin1,
            source_countries=args.source_countries,
        )
    except PlacesIndexBuildError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(
        f"wrote {result.output_path} "
        f"rows_inserted={result.rows_inserted} "
        f"rows_rejected_coordinates={result.rows_rejected_coordinates} "
        f"rows_rejected_timezone={result.rows_rejected_timezone} "
        f"dataset_date={result.dataset_date} "
        f"builder_version={result.builder_version}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
