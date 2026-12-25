"""Chart facts: the minimal, already-calculated inputs to the interpretation engine.

These are plain placements (sign, house and Nakshatra numbers) copied by
the client from an existing `/api/v1/kundli/generate` response. Nothing
here calls the ephemeris or recalculates a planetary position; the model
only checks that the supplied numbers are *internally consistent* with
each other (houses counted from the Lagna sign, Rahu/Ketu opposition, the
Nakshatra arc overlapping the stated Moon sign). No birth date, time or
location is accepted or stored here.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

GRAHA_IDS = ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu")

# Fixed, traditional geometry (not recalculated, not imported from the
# calculation packages): 12 signs of 30 degrees, 27 Nakshatras of 13
# degrees 20 minutes, expressed in arcminutes.
_ARCMIN_PER_SIGN = 30 * 60
_ARCMIN_PER_NAKSHATRA = 800


class GrahaPlacement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    sign: int = Field(ge=1, le=12)
    house: int = Field(ge=1, le=12)

    @model_validator(mode="after")
    def _known_graha(self) -> GrahaPlacement:
        if self.id not in GRAHA_IDS:
            raise ValueError(f"Unknown graha id: {self.id!r}")
        return self


def house_of_sign(sign: int, lagna_sign: int) -> int:
    """House number (1-12) of `sign`, counted from the Lagna sign."""
    return ((sign - lagna_sign) % 12) + 1


def sign_in_house(house: int, lagna_sign: int) -> int:
    """Sign number (1-12) occupying `house`, counted from the Lagna sign."""
    return ((lagna_sign - 1 + house - 1) % 12) + 1


def _nakshatra_overlaps_sign(nakshatra: int, sign: int) -> bool:
    nak_start = (nakshatra - 1) * _ARCMIN_PER_NAKSHATRA
    nak_end = nakshatra * _ARCMIN_PER_NAKSHATRA
    sign_start = (sign - 1) * _ARCMIN_PER_SIGN
    sign_end = sign * _ARCMIN_PER_SIGN
    return nak_start < sign_end and sign_start < nak_end


class ChartFacts(BaseModel):
    """Placements for one chart, as already returned by `/kundli/generate`."""

    model_config = ConfigDict(extra="forbid")

    lagna_sign: int = Field(ge=1, le=12)
    moon_sign: int = Field(ge=1, le=12)
    birth_nakshatra: int = Field(ge=1, le=27)
    planets: list[GrahaPlacement] = Field(min_length=9, max_length=9)

    @model_validator(mode="after")
    def _exactly_the_nine_grahas(self) -> ChartFacts:
        ids = [p.id for p in self.planets]
        if sorted(ids) != sorted(GRAHA_IDS):
            raise ValueError("planets must list each of the 9 grahas exactly once")
        return self

    @model_validator(mode="after")
    def _houses_match_lagna(self) -> ChartFacts:
        for p in self.planets:
            expected = house_of_sign(p.sign, self.lagna_sign)
            if p.house != expected:
                raise ValueError(
                    f"{p.id}: house {p.house} is inconsistent with sign {p.sign} and "
                    f"lagna_sign {self.lagna_sign} (expected house {expected})"
                )
        return self

    @model_validator(mode="after")
    def _moon_sign_matches_moon_placement(self) -> ChartFacts:
        moon = next(p for p in self.planets if p.id == "moon")
        if moon.sign != self.moon_sign:
            raise ValueError("moon_sign must equal the Moon's placement sign")
        return self

    @model_validator(mode="after")
    def _rahu_ketu_are_opposite(self) -> ChartFacts:
        rahu = next(p for p in self.planets if p.id == "rahu")
        ketu = next(p for p in self.planets if p.id == "ketu")
        if (rahu.sign - ketu.sign) % 12 != 6:
            raise ValueError("rahu and ketu must be in opposite signs")
        return self

    @model_validator(mode="after")
    def _nakshatra_overlaps_moon_sign(self) -> ChartFacts:
        if not _nakshatra_overlaps_sign(self.birth_nakshatra, self.moon_sign):
            raise ValueError("birth_nakshatra does not overlap moon_sign")
        return self

    def occupants_of_house(self, house: int) -> list[str]:
        """Graha ids in `house`, in canonical (Sun..Ketu) order."""
        in_house = {p.id for p in self.planets if p.house == house}
        return [g for g in GRAHA_IDS if g in in_house]
