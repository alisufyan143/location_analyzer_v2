"""
Tests for configuration management.

Validates that settings load correctly from environment variables
and that validation rules work as expected.

Defaults are asserted with relevant env vars cleared so a local .env cannot
pollute unit results (load_dotenv runs at import time in config.py).
"""

import pytest

from location_analyzer.config import (
    Settings,
    DatabaseSettings,
    APISettings,
    ScraperSettings,
    MLSettings,
    PathSettings,
    LoggingSettings,
)

pytestmark = pytest.mark.unit


@pytest.fixture
def clear_settings_env(monkeypatch):
    """Strip settings-related env vars so code defaults are visible."""
    keys = [
        "DATABASE_URL",
        "DATABASE_DB_CACHE_TTL_DAYS",
        "DATABASE_DEV_CREATE_ALL",
        "API_HOST",
        "API_PORT",
        "API_RELOAD",
        "API_CORS_ORIGINS",
        "SCRAPER_MIN_DELAY",
        "SCRAPER_MAX_DELAY",
        "SCRAPER_MAX_RETRIES",
        "SCRAPER_HEADLESS",
        "SCRAPER_DOOGAL_PROXIES",
        "ML_MODELS_DIR",
        "ML_DEFAULT_METRIC",
        "LOG_LEVEL",
        "LOG_FILE",
        "DATA_DIR",
        "CACHE_DIR",
    ]
    for key in keys:
        monkeypatch.delenv(key, raising=False)


class TestDatabaseSettings:
    """Tests for database configuration."""

    def test_default_postgres(self, clear_settings_env):
        """Default database URL should be PostgreSQL without an embedded password."""
        settings = DatabaseSettings(_env_file=None)
        assert settings.url.startswith("postgresql")
        assert ":root@" not in settings.url
        assert settings.dev_create_all is False

    def test_custom_url(self, monkeypatch, clear_settings_env):
        """Database URL should be configurable via env var."""
        monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@localhost/testdb")
        settings = DatabaseSettings(_env_file=None)
        assert settings.url == "postgresql://user:pass@localhost/testdb"


class TestAPISettings:
    """Tests for API configuration."""

    def test_defaults(self, clear_settings_env):
        """Default API settings should be sensible for development."""
        settings = APISettings(_env_file=None)
        assert settings.host == "0.0.0.0"
        assert settings.port == 8000
        assert settings.reload is True
        assert "http://localhost:5173" in settings.cors_origins
        assert "*" not in settings.cors_origins

    def test_custom_port(self, monkeypatch, clear_settings_env):
        """Port should be configurable."""
        monkeypatch.setenv("API_PORT", "9000")
        settings = APISettings(_env_file=None)
        assert settings.port == 9000


class TestScraperSettings:
    """Tests for scraper configuration."""

    def test_defaults(self, clear_settings_env):
        """Default scraper settings should have reasonable delays."""
        settings = ScraperSettings(_env_file=None)
        assert settings.min_delay == 2.0
        assert settings.max_delay == 8.0
        assert settings.max_retries == 3
        assert settings.headless is True
        assert settings.doogal_proxies is None

    def test_parse_doogal_proxies_string(self, monkeypatch, clear_settings_env):
        """Doogal proxies should be parseable from comma-separated string."""
        monkeypatch.setenv("SCRAPER_DOOGAL_PROXIES", "http://proxy1:8080, http://proxy2:8080")
        settings = ScraperSettings(_env_file=None)
        assert settings.doogal_proxies == ["http://proxy1:8080", "http://proxy2:8080"]

    def test_parse_doogal_proxies_empty(self, monkeypatch, clear_settings_env):
        """Empty doogal proxies string should result in None."""
        monkeypatch.setenv("SCRAPER_DOOGAL_PROXIES", "")
        settings = ScraperSettings(_env_file=None)
        assert settings.doogal_proxies is None

    def test_min_delay_configurable(self, monkeypatch, clear_settings_env):
        """Delays should be configurable."""
        monkeypatch.setenv("SCRAPER_MIN_DELAY", "5.0")
        monkeypatch.setenv("SCRAPER_MAX_DELAY", "15.0")
        settings = ScraperSettings(_env_file=None)
        assert settings.min_delay == 5.0
        assert settings.max_delay == 15.0


class TestMLSettings:
    """Tests for ML configuration."""

    def test_defaults(self, clear_settings_env):
        """Default ML settings."""
        settings = MLSettings(_env_file=None)
        assert settings.models_dir == "models"
        assert settings.default_metric == "rmse"


class TestPathSettings:
    """Tests for path configuration."""

    def test_defaults(self, clear_settings_env):
        """Default paths should be set."""
        settings = PathSettings(_env_file=None)
        assert settings.data_dir == "data"
        assert settings.cache_dir == "data/cache"

    def test_ensure_dirs(self, tmp_path, monkeypatch, clear_settings_env):
        """ensure_dirs should create all configured directories."""
        monkeypatch.setenv("DATA_DIR", str(tmp_path / "test_data"))
        monkeypatch.setenv("DEMOGRAPHIC_DATA_DIR", str(tmp_path / "test_demo"))
        monkeypatch.setenv("OUTPUT_DIR", str(tmp_path / "test_output"))
        monkeypatch.setenv("CACHE_DIR", str(tmp_path / "test_cache"))
        monkeypatch.setenv("PLOTS_DIR", str(tmp_path / "test_plots"))
        settings = PathSettings(_env_file=None)
        settings.ensure_dirs()
        assert (tmp_path / "test_data").exists()
        assert (tmp_path / "test_demo").exists()
        assert (tmp_path / "test_output").exists()
        assert (tmp_path / "test_cache").exists()
        assert (tmp_path / "test_plots").exists()


class TestLoggingSettings:
    """Tests for logging configuration."""

    def test_defaults(self, clear_settings_env):
        """Default logging settings."""
        settings = LoggingSettings(_env_file=None)
        assert settings.level == "INFO"
        assert "location_analyzer" in settings.file


class TestMainSettings:
    """Tests for the aggregated Settings object."""

    def test_settings_loads(self):
        """Main settings object should load without errors."""
        settings = Settings()
        assert settings.database is not None
        assert settings.api is not None
        assert settings.scraper is not None
        assert settings.ml is not None
        assert settings.paths is not None
        assert settings.logging is not None

    def test_settings_has_all_subsettings(self):
        """Settings should aggregate all sub-settings."""
        settings = Settings()
        subsettings = ["database", "api", "scraper", "ml", "paths", "ngrok", "logging"]
        for name in subsettings:
            assert hasattr(settings, name), f"Missing sub-setting: {name}"
