"""Guards the Phase 4A architectural boundary: the interpretation engine
must stay separate from the Kundli, Dasha and ephemeris calculation code.

`app.astrology.zodiac` and `app.astrology.nakshatra` are pure, static
reference tables (sign and Nakshatra names/boundaries) already shared by
the Kundli and Dasha packages; importing them is not "calculation" in the
sense this boundary protects against and is explicitly allowed. Importing
`kundli`, `dasha` or `ephemeris` (which run the Swiss Ephemeris and derive
chart positions) is forbidden: the interpretation engine must only ever
consume already-calculated chart facts (see `chart_facts.py`).
"""

from __future__ import annotations

import ast
from pathlib import Path

import app.astrology.interpretations as interpretations_package

FORBIDDEN_PREFIXES = (
    "app.astrology.kundli",
    "app.astrology.dasha",
    "app.astrology.ephemeris",
    "pysweph",
    "swisseph",
)


def _module_files() -> list[Path]:
    package_dir = Path(interpretations_package.__file__).parent
    return sorted(package_dir.rglob("*.py"))


def _imported_module_names(source: str) -> list[str]:
    tree = ast.parse(source)
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def test_no_file_in_interpretations_imports_calculation_packages():
    offending: list[str] = []
    for path in _module_files():
        for name in _imported_module_names(path.read_text(encoding="utf-8")):
            is_forbidden = any(
                name == prefix or name.startswith(prefix + ".") for prefix in FORBIDDEN_PREFIXES
            )
            if is_forbidden:
                offending.append(f"{path.name}: {name}")
    assert not offending, f"Forbidden imports found: {offending}"


def test_interpretations_package_has_no_flask_or_network_dependency():
    """The engine and catalogue are pure Python: no Flask, no requests, no sockets."""
    forbidden = ("flask", "requests", "urllib", "socket", "httpx")
    offending: list[str] = []
    for path in _module_files():
        for name in _imported_module_names(path.read_text(encoding="utf-8")):
            if any(name == prefix or name.startswith(prefix + ".") for prefix in forbidden):
                offending.append(f"{path.name}: {name}")
    assert not offending, f"Forbidden imports found: {offending}"
