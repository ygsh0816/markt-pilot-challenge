"""Configuration settings for the wool scraper application."""

from dataclasses import dataclass


@dataclass
class ScraperConfig:
    """Configuration for scraper behavior."""

    max_retries: int = 3
    retry_delay: float = 1.0
    timeout: int = 30
    rate_limit_delay: float = 1.0
    user_agent: str = "WoolFinder/1.0"
    base_delay: float = 1.0


@dataclass
class ExportConfig:
    """Configuration for data export."""

    output_filename: str = "wool_data.xlsx"
    include_metadata: bool = True
    sheet_name: str = "Wool Data"
    metadata_sheet_name: str = "Export Metadata"
    output_directory: str = "."
    include_timestamps: bool = True
    include_source_info: bool = True
    include_statistics: bool = True
    auto_adjust_columns: bool = True
    currency_symbol: str = "€"


@dataclass
class LoggingConfig:
    """Configuration for logging system."""

    log_level: str = "INFO"
    log_file: str = "logs/wool_scraper.log"
    console_log_level: str = "INFO"
    file_log_level: str = "DEBUG"
    max_log_size: int = 10 * 1024 * 1024  # 10MB
    backup_count: int = 5


# Default configuration instances
DEFAULT_SCRAPER_CONFIG = ScraperConfig()
DEFAULT_EXPORT_CONFIG = ExportConfig()
DEFAULT_LOGGING_CONFIG = LoggingConfig()
