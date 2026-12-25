"""Whole-sign houses.

The Ascendant *degree* comes from the ephemeris (intersection of the
eastern horizon with the ecliptic). The *house assignment* is a separate,
purely sign-based convention: the sign containing the Ascendant is house 1,
the next sign is house 2, and so on. Degrees within signs do not matter.
"""

from __future__ import annotations


def house_signs(ascendant_sign: int) -> list[int]:
    """Sign number (1-12) occupying houses 1..12."""
    _validate_sign(ascendant_sign)
    return [((ascendant_sign - 1 + offset) % 12) + 1 for offset in range(12)]


def house_of_sign(sign: int, ascendant_sign: int) -> int:
    """House number (1-12) of a sign, counted from the Ascendant sign."""
    _validate_sign(sign)
    _validate_sign(ascendant_sign)
    return ((sign - ascendant_sign) % 12) + 1


def _validate_sign(sign: int) -> None:
    if not 1 <= sign <= 12:
        raise ValueError(f"Sign number must be 1-12, got {sign}")
