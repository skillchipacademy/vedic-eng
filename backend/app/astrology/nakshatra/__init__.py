"""The 27 Nakshatras (lunar mansions) of 13°20' each, with 4 padas of 3°20'.

Boundaries are computed in arcminutes, where every Nakshatra boundary
(multiples of 800') and pada boundary (multiples of 200') is an integer.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.astrology.zodiac import to_arcminutes

ARCMIN_PER_NAKSHATRA = 800  # 13°20'
ARCMIN_PER_PADA = 200  # 3°20'


@dataclass(frozen=True)
class NakshatraInfo:
    number: int  # 1 = Ashwini ... 27 = Revati
    name: str
    hindi: str
    lord: str  # Vimshottari lord (used from Phase 3)


NAKSHATRAS: tuple[NakshatraInfo, ...] = (
    NakshatraInfo(1, "Ashwini", "अश्विनी", "Ketu"),
    NakshatraInfo(2, "Bharani", "भरणी", "Venus"),
    NakshatraInfo(3, "Krittika", "कृत्तिका", "Sun"),
    NakshatraInfo(4, "Rohini", "रोहिणी", "Moon"),
    NakshatraInfo(5, "Mrigashira", "मृगशिरा", "Mars"),
    NakshatraInfo(6, "Ardra", "आर्द्रा", "Rahu"),
    NakshatraInfo(7, "Punarvasu", "पुनर्वसु", "Jupiter"),
    NakshatraInfo(8, "Pushya", "पुष्य", "Saturn"),
    NakshatraInfo(9, "Ashlesha", "आश्लेषा", "Mercury"),
    NakshatraInfo(10, "Magha", "मघा", "Ketu"),
    NakshatraInfo(11, "Purva Phalguni", "पूर्व फाल्गुनी", "Venus"),
    NakshatraInfo(12, "Uttara Phalguni", "उत्तर फाल्गुनी", "Sun"),
    NakshatraInfo(13, "Hasta", "हस्त", "Moon"),
    NakshatraInfo(14, "Chitra", "चित्रा", "Mars"),
    NakshatraInfo(15, "Swati", "स्वाति", "Rahu"),
    NakshatraInfo(16, "Vishakha", "विशाखा", "Jupiter"),
    NakshatraInfo(17, "Anuradha", "अनुराधा", "Saturn"),
    NakshatraInfo(18, "Jyeshtha", "ज्येष्ठा", "Mercury"),
    NakshatraInfo(19, "Mula", "मूल", "Ketu"),
    NakshatraInfo(20, "Purva Ashadha", "पूर्वाषाढ़ा", "Venus"),
    NakshatraInfo(21, "Uttara Ashadha", "उत्तराषाढ़ा", "Sun"),
    NakshatraInfo(22, "Shravana", "श्रवण", "Moon"),
    NakshatraInfo(23, "Dhanishta", "धनिष्ठा", "Mars"),
    NakshatraInfo(24, "Shatabhisha", "शतभिषा", "Rahu"),
    NakshatraInfo(25, "Purva Bhadrapada", "पूर्व भाद्रपद", "Jupiter"),
    NakshatraInfo(26, "Uttara Bhadrapada", "उत्तर भाद्रपद", "Saturn"),
    NakshatraInfo(27, "Revati", "रेवती", "Mercury"),
)


@dataclass(frozen=True)
class NakshatraPosition:
    nakshatra: NakshatraInfo
    pada: int  # 1..4
    degrees_into_nakshatra: float  # 0 <= x < 13.333...
    fraction_elapsed: float  # 0 <= x < 1


def nakshatra_of(longitude: float) -> NakshatraPosition:
    """Nakshatra and pada for a sidereal longitude in degrees."""
    arcmin = to_arcminutes(longitude)
    index = int(arcmin // ARCMIN_PER_NAKSHATRA)
    into = arcmin - index * ARCMIN_PER_NAKSHATRA
    pada = int(into // ARCMIN_PER_PADA) + 1
    return NakshatraPosition(
        nakshatra=NAKSHATRAS[index],
        pada=pada,
        degrees_into_nakshatra=into / 60.0,
        fraction_elapsed=into / ARCMIN_PER_NAKSHATRA,
    )
