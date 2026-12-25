import pytest

from app.config import ConfigurationError, Settings


def test_defaults_for_development():
    settings = Settings.from_env({})

    assert settings.app_env == "development"
    assert settings.app_name == "Vedic Astro"
    assert settings.secret_key
    assert settings.places_db_path is None
    assert not settings.is_production


def test_values_come_from_environment():
    settings = Settings.from_env(
        {
            "APP_NAME": "Custom Brand",
            "APP_ENV": "Testing",
            "LOG_LEVEL": "debug",
            "PLACES_DB_PATH": " /var/places.sqlite ",
        }
    )

    assert settings.app_name == "Custom Brand"
    assert settings.app_env == "testing"
    assert settings.log_level == "DEBUG"
    assert settings.places_db_path == "/var/places.sqlite"


def test_invalid_environment_rejected():
    with pytest.raises(ConfigurationError):
        Settings.from_env({"APP_ENV": "staging-typo"})


@pytest.mark.parametrize("secret", ["", "change-me", "short-but-not-placeholder"])
def test_production_requires_strong_secret(secret):
    with pytest.raises(ConfigurationError):
        Settings.from_env({"APP_ENV": "production", "SECRET_KEY": secret})


def test_production_accepts_strong_secret():
    settings = Settings.from_env({"APP_ENV": "production", "SECRET_KEY": "x" * 48})

    assert settings.is_production


PREVIEW_SECRET = "p" * 40


def _production(**extra):
    return Settings.from_env({"APP_ENV": "production", "SECRET_KEY": "x" * 48, **extra})


def test_interpretation_preview_is_off_by_default():
    settings = _production()

    assert settings.interpretation_preview is None
    assert settings.interpretation_preview_proxy_secret is None
    assert settings.to_flask_config()["INTERPRETATION_PREVIEW"] is None


@pytest.mark.parametrize(
    "value", ["", "   ", "Unverified-Beta", "unverified", "beta", "true", "1", "development"]
)
def test_invalid_interpretation_preview_means_verified_only(value):
    settings = _production(
        INTERPRETATION_PREVIEW=value, INTERPRETATION_PREVIEW_PROXY_SECRET=PREVIEW_SECRET
    )

    assert settings.interpretation_preview is None
    assert settings.interpretation_preview_proxy_secret is None


def test_interpretation_preview_accepts_exact_value_with_strong_secret():
    settings = _production(
        INTERPRETATION_PREVIEW=" unverified-beta ",
        INTERPRETATION_PREVIEW_PROXY_SECRET=PREVIEW_SECRET,
    )

    assert settings.app_env == "production"
    assert settings.interpretation_preview == "unverified-beta"
    assert settings.interpretation_preview_proxy_secret == PREVIEW_SECRET


@pytest.mark.parametrize("secret", [None, "", "change-me", "short-secret", "x" * 48])
def test_interpretation_preview_without_a_strong_distinct_secret_is_disabled(secret):
    extra = {"INTERPRETATION_PREVIEW": "unverified-beta"}
    if secret is not None:
        extra["INTERPRETATION_PREVIEW_PROXY_SECRET"] = secret

    settings = _production(**extra)

    assert settings.interpretation_preview is None
    assert settings.interpretation_preview_proxy_secret is None


def test_interpretation_preview_does_not_relax_production_secret_key_validation():
    with pytest.raises(ConfigurationError):
        Settings.from_env(
            {
                "APP_ENV": "production",
                "SECRET_KEY": "change-me",
                "INTERPRETATION_PREVIEW": "unverified-beta",
                "INTERPRETATION_PREVIEW_PROXY_SECRET": PREVIEW_SECRET,
            }
        )
