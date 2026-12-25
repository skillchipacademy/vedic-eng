import pytest

from app.services.geocoding import GeocodingUnavailableError, UnconfiguredGeocoder


def test_unconfigured_geocoder_explains_manual_entry():
    with pytest.raises(GeocodingUnavailableError, match="manually"):
        UnconfiguredGeocoder().search("Varanasi")
