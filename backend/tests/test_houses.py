import pytest

from app.astrology.kundli.houses import house_of_sign, house_signs


def test_whole_sign_houses_from_taurus_lagna():
    # Taurus(2) rising: house 3 = Cancer(4), house 7 = Scorpio(8), house 12 = Aries(1)
    signs = house_signs(2)
    assert signs[0] == 2
    assert signs[2] == 4
    assert signs[6] == 8
    assert signs[11] == 1


def test_whole_sign_houses_wrap_from_pisces():
    assert house_signs(12)[:3] == [12, 1, 2]


@pytest.mark.parametrize("asc", range(1, 13))
def test_house_of_sign_inverts_house_signs(asc):
    for number, sign in enumerate(house_signs(asc), start=1):
        assert house_of_sign(sign, asc) == number


@pytest.mark.parametrize(("sign", "asc", "house"), [(4, 2, 3), (8, 2, 7), (2, 2, 1), (1, 2, 12)])
def test_house_examples(sign, asc, house):
    assert house_of_sign(sign, asc) == house


@pytest.mark.parametrize("bad", [0, 13, -1])
def test_invalid_sign_rejected(bad):
    with pytest.raises(ValueError):
        house_signs(bad)
