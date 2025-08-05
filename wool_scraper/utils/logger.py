"""Comprehensive logging system for the wool scraper application."""

import logging
import logging.handlers
from pathlib import Path
from typing import Optional

from wool_scraper.config.settings import DEFAULT_LOGGING_CONFIG, LoggingConfig


class WoolScraperLogger:
    """Custom logger class for wool scraper with file and console handlers."""

    def __init__(self, config: Optional[LoggingConfig] = None):
        """
        Initialize the logger with configuration.

        Args:
            config: Logging configuration. Uses default if None.
        """
        self.config = config or DEFAULT_LOGGING_CONFIG
        self._setup_logging()

    def _setup_logging(self) -> None:
        """Set up logging configuration with file and console handlers."""
        # Create logs directory if it doesn't exist
        log_dir = Path(self.config.log_file).parent
        log_dir.mkdir(parents=True, exist_ok=True)

        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.DEBUG)

        # Clear existing handlers to avoid duplicates
        root_logger.handlers.clear()

        # Create formatters
        detailed_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        simple_formatter = logging.Formatter(
            "%(asctime)s - %(levelname)s - %(message)s", datefmt="%H:%M:%S"
        )

        # Create and configure file handler with rotation
        file_handler = logging.handlers.RotatingFileHandler(
            filename=self.config.log_file,
            maxBytes=self.config.max_log_size,
            backupCount=self.config.backup_count,
            encoding="utf-8",
        )
        file_handler.setLevel(getattr(logging, self.config.file_log_level.upper()))
        file_handler.setFormatter(detailed_formatter)

        # Create and configure console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(
            getattr(logging, self.config.console_log_level.upper())
        )
        console_handler.setFormatter(simple_formatter)

        # Add handlers to root logger
        root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)

        # Set specific logger for wool_scraper module
        wool_logger = logging.getLogger("wool_scraper")
        wool_logger.setLevel(getattr(logging, self.config.log_level.upper()))
        wool_logger.propagate = True


def setup_logging(config: Optional[LoggingConfig] = None) -> None:
    """
    Set up logging for the application.

    Args:
        config: Logging configuration. Uses default if None.
    """
    WoolScraperLogger(config)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the specified name.

    Args:
        name: Name for the logger, typically __name__.

    Returns:
        Configured logger instance.
    """
    return logging.getLogger(f"wool_scraper.{name}")


def log_scraping_start(logger: logging.Logger, wool_count: int) -> None:
    """
    Log the start of scraping process.

    Args:
        logger: Logger instance.
        wool_count: Number of wools to scrape.
    """
    logger.info(f"Starting wool scraping process for {wool_count} wools")


def log_scraping_complete(
    logger: logging.Logger, successful: int, failed: int, total_time: float
) -> None:
    """
    Log the completion of scraping process with statistics.

    Args:
        logger: Logger instance.
        successful: Number of successful scrapes.
        failed: Number of failed scrapes.
        total_time: Total execution time in seconds.
    """
    logger.info(
        f"Scraping completed - Success: {successful}, Failed: {failed}, "
        f"Total time: {total_time:.2f}s"
    )


def log_wool_search(logger: logging.Logger, brand: str, name: str) -> None:
    """
    Log wool search attempt.

    Args:
        logger: Logger instance.
        brand: Wool brand.
        name: Wool name.
    """
    logger.info(f"Searching for wool: {brand} {name}")


def log_wool_found(
    logger: logging.Logger, brand: str, name: str, price: Optional[float]
) -> None:
    """
    Log successful wool data extraction.

    Args:
        logger: Logger instance.
        brand: Wool brand.
        name: Wool name.
        price: Extracted price.
    """
    price_str = f"${price:.2f}" if price else "N/A"
    logger.info(f"Found wool: {brand} {name} - Price: {price_str}")


def log_wool_not_found(logger: logging.Logger, brand: str, name: str) -> None:
    """
    Log when wool is not found.

    Args:
        logger: Logger instance.
        brand: Wool brand.
        name: Wool name.
    """
    logger.warning(f"Wool not found: {brand} {name}")


def log_extraction_error(
    logger: logging.Logger, brand: str, name: str, error: str
) -> None:
    """
    Log data extraction errors.

    Args:
        logger: Logger instance.
        brand: Wool brand.
        name: Wool name.
        error: Error description.
    """
    logger.error(f"Extraction error for {brand} {name}: {error}")


def log_network_error(logger: logging.Logger, url: str, error: str) -> None:
    """
    Log network-related errors.

    Args:
        logger: Logger instance.
        url: URL that caused the error.
        error: Error description.
    """
    logger.error(f"Network error for URL {url}: {error}")


def log_retry_attempt(
    logger: logging.Logger, attempt: int, max_attempts: int, delay: float
) -> None:
    """
    Log retry attempts.

    Args:
        logger: Logger instance.
        attempt: Current attempt number.
        max_attempts: Maximum number of attempts.
        delay: Delay before retry in seconds.
    """
    logger.warning(f"Retry attempt {attempt}/{max_attempts} in {delay:.1f}s")


def log_export_start(logger: logging.Logger, filename: str, record_count: int) -> None:
    """
    Log the start of data export.

    Args:
        logger: Logger instance.
        filename: Export filename.
        record_count: Number of records to export.
    """
    logger.info(f"Starting export to {filename} with {record_count} records")


def log_export_complete(logger: logging.Logger, filename: str) -> None:
    """
    Log successful export completion.

    Args:
        logger: Logger instance.
        filename: Export filename.
    """
    logger.info(f"Export completed successfully: {filename}")
