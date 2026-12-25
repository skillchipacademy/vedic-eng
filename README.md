# Vedic Astro

A Flask API and React web interface for sidereal charts, planetary periods
and traditional Jyotish interpretations. Interpretations are beliefs and
have not been scientifically validated. The production configuration
limits interpretations to verified rules.

Project code © Vedic Astro contributors, licensed under
[GNU AGPL version 3 only](LICENSE), without warranty.
See [third-party notices](THIRD_PARTY_NOTICES.md) for separate terms.

## Build and run locally

Use Linux, Python 3.12 or newer with venv, Node.js 22.12+ and npm.
Run from the repository root. The build downloads dependencies.

    cp .env.example .env
    ./scripts/build.sh
    (cd backend && .venv/bin/python wsgi.py)

In another terminal run `cd frontend && npm run dev`. Open
http://127.0.0.1:5173 and check http://127.0.0.1:5050/api/v1/health.
Keep secrets out of VITE_ variables, which are visible in the browser.

The build uses the frontend lockfile and Python runtime constraints.
To compile the included binding instead of installing a wheel, install
a C toolchain and Python headers and run `BUILD_PYSWEPH=1 ./scripts/build.sh`
in a fresh environment. The vendor directory includes unmodified build
inputs from the pysweph 2.10.3.6 PyPI source archive (SHA-256
`690080559951f827e95d568dc6764aa8d4bfb4fa8a5435eb5abe24c1e01c166a`).
The version override replaces Git tag discovery.

Moshier calculations work without external files. For optional place
search, follow [the index instructions](docs/places-index.md) and set
PLACES_DB_PATH to the resulting database's absolute path. Otherwise enter
coordinates and time zone manually. See [calculation settings](docs/calculation-settings.md)
and [period calculations](docs/dasha-calculations.md).

For optional checks install development tools with
`backend/.venv/bin/python -m pip install -r backend/requirements-dev.txt`
and run `bash scripts/check.sh`.

## Serving the application

Set APP_ENV=production and a unique random SECRET_KEY of at least 32
characters in the server environment. The public build uses the support address in frontend/src/config.ts.
Set VITE_SOURCE_REVISION to the full release commit before building from
a source archive. A Git checkout supplies it automatically. The fallback
for this snapshot is v0.1.0. Leave INTERPRETATION_PREVIEW and
INTERPRETATION_PREVIEW_PROXY_SECRET unset.
From backend run `.venv/bin/gunicorn -c ../deploy/gunicorn.conf.py wsgi:app`.
Serve frontend/dist over HTTPS and proxy /api/ to the loopback Gunicorn
listener (default port 5051). Keep request bodies and query strings out
of logs. Do not enable private preview headers on public routes.

Keep the license and notices available. Give every remote user a prominent,
free link to the complete corresponding source of the running version,
including modifications, build scripts and dependency information.
Update the source link with every release.
