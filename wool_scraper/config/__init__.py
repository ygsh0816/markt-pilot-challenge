"""Configuration module for wool scraper."""

from .settings import (
    DEFAULT_EXPORT_CONFIG,
    DEFAULT_LOGGING_CONFIG,
    DEFAULT_SCRAPER_CONFIG,
    ExportConfig,
    LoggingConfig,
    ScraperConfig,
)
from .wool_list import (
    PREDEFINED_WOOLS,
    get_wool_by_brand,
    get_wool_count,
    get_wool_list,
)

__all__ = [
    "ScraperConfig",
    "ExportConfig",
    "LoggingConfig",
    "DEFAULT_SCRAPER_CONFIG",
    "DEFAULT_EXPORT_CONFIG",
    "DEFAULT_LOGGING_CONFIG",
    "PREDEFINED_WOOLS",
    "get_wool_list",
    "get_wool_by_brand",
    "get_wool_count",
]
