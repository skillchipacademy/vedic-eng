# Third-party notices

Vedic Astro project code is licensed under GNU AGPL version 3 only.
Third-party works retain their own copyrights and terms. Keep the
[license texts](licenses/) with copies and distributed browser bundles.

## Calculation engine

[pysweph 2.10.3.6](https://pypi.org/project/pysweph/2.10.3.6/#files)
provides the Python binding (AGPL-3.0-or-later, used under version 3).
Swiss Ephemeris uses the AGPL option. Preserve the complete Swiss
Ephemeris notice in licenses/ and all upstream source headers.
No external ephemeris data files are included.

## Browser and server

React and React DOM 19.3.1, Scheduler 0.28.0 and Tailwind CSS 4.3.3
use the MIT license. See licenses/ for each notice. The frontend lockfile
records build and test dependencies separately. These tools are installed
from the registry and their packages are not bundled in this source tree.

The Python runtime dependencies are installed separately. See licenses/
for notices covering Flask, Werkzeug, Click, Jinja2, MarkupSafe, Blinker,
ItsDangerous, python-dotenv, Gunicorn, Pydantic, pydantic-core,
annotated-types, typing-inspection, typing-extensions and tzdata.
Preserve the applicable notices when redistributing dependencies.

## Data

* Place samples and optional search data © [GeoNames](https://www.geonames.org/),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  Samples are adapted and reduced. The builder selects fields, normalizes
  names and indexes records. See [provenance](docs/places-index.md).
  Keep visible attribution with search results and credit further changes.
* Reference positions come from [NASA/JPL Horizons](https://ssd.jpl.nasa.gov/horizons/).
  The test data contains selected numerical results. The retrieval script
  records the query procedure. No endorsement is implied.
* The Brihat Jataka of Varaha Mihira, translated by N. Chidambaram Iyer,
  Foster Press, Madras, 1885. The project records the edition as public
  domain. The Wellcome Library scan (Internet Archive b2488442x) carries
  the Public Domain Mark. The included transcriptions have not been
  independently verified. See the source metadata in the interpretation
  catalogue. No scanned pages are distributed.
