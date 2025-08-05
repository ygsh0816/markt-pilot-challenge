"""Test utilities and helper functions."""

import functools
import os
import shutil
import time
from typing import Any, Callable
from unittest.mock import Mock

import pytest
import responses

from tests.fixtures.mock_responses import MOCK_HTTP_RESPONSES
from tests.fixtures.test_config import TestConfig
from wool_scraper.models.wool_data import WoolData


def skip_if_no_integration():
    """Skip test if integration tests are disabled."""
    config = TestConfig.from_env()
    return pytest.mark.skipif(
        not config.integration_tests_enabled, reason="Integration tests disabled"
    )


def skip_if_no_slow_tests():
    """Skip test if slow tests are disabled."""
    config = TestConfig.from_env()
    return pytest.mark.skipif(
        not config.slow_tests_enabled, reason="Slow tests disabled"
    )


def timeout(seconds: int):
    """Decorator to add timeout to test functions."""

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            import signal

            def timeout_handler(signum, frame):
                raise TimeoutError(f"Test timed out after {seconds} seconds")

            # Set up timeout
            old_handler = signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(seconds)

            try:
                result = func(*args, **kwargs)
                return result
            finally:
                # Clean up timeout
                signal.alarm(0)
                signal.signal(signal.SIGALRM, old_handler)

        return wrapper

    return decorator


def retry_on_failure(max_retries: int = 3, delay: float = 0.1):
    """Decorator to retry test functions on failure."""

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None

            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries:
                        time.sleep(delay * (2**attempt))  # Exponential backoff
                    continue

            # If we get here, all retries failed
            raise last_exception

        return wrapper

    return decorator


class MockHTTPServer:
    """Mock HTTP server for testing scrapers."""

    def __init__(self):
        self.responses = responses.RequestsMock()
        self.base_url = "https://www.wollplatz.de"

    def add_search_response(self, query: str, response_type: str = "success"):
        """Add a mock search response."""
        search_url = f"{self.base_url}/search"

        if response_type == "success":
            body = MOCK_HTTP_RESPONSES[200]["search_success"]
        elif response_type == "empty":
            body = MOCK_HTTP_RESPONSES[200]["search_empty"]
        else:
            body = MOCK_HTTP_RESPONSES[200]["search_success"]

        self.responses.add(
            responses.GET,
            search_url,
            body=body,
            status=200,
            match=[responses.matchers.query_param_matcher({"q": query})],
        )

    def add_product_response(self, product_id: str, response_type: str = "dmc"):
        """Add a mock product page response."""
        product_url = f"{self.base_url}/product/{product_id}"

        response_key = f"product_{response_type}"
        if response_key in MOCK_HTTP_RESPONSES[200]:
            body = MOCK_HTTP_RESPONSES[200][response_key]
        else:
            body = MOCK_HTTP_RESPONSES[200]["product_dmc"]

        self.responses.add(responses.GET, product_url, body=body, status=200)

    def add_error_response(self, url: str, status: int = 500):
        """Add a mock error response."""
        body = MOCK_HTTP_RESPONSES.get(status, "Error")

        self.responses.add(responses.GET, url, body=body, status=status)

    def start(self):
        """Start the mock server."""
        self.responses.start()

    def stop(self):
        """Stop the mock server."""
        self.responses.stop()

    def reset(self):
        """Reset all mock responses."""
        self.responses.reset()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()


class WoolDataMatcher:
    """Utility for matching WoolData objects in tests."""

    @staticmethod
    def matches_pattern(wool: WoolData, pattern: dict[str, Any]) -> bool:
        """Check if WoolData matches the given pattern."""
        for key, expected_value in pattern.items():
            actual_value = getattr(wool, key, None)

            if expected_value is None:
                if actual_value is not None:
                    return False
            elif isinstance(expected_value, str):
                if expected_value.lower() not in str(actual_value).lower():
                    return False
            elif isinstance(expected_value, (int, float)):
                if abs(actual_value - expected_value) > 0.01:
                    return False
            else:
                if actual_value != expected_value:
                    return False

        return True

    @staticmethod
    def find_matching_wool(
        wools: list[WoolData], pattern: dict[str, Any]
    ) -> list[WoolData]:
        """Find all wools that match the given pattern."""
        return [
            wool for wool in wools if WoolDataMatcher.matches_pattern(wool, pattern)
        ]


class TestMetrics:
    """Utility for collecting test metrics."""

    def __init__(self):
        self.start_time = None
        self.end_time = None
        self.memory_usage = {}
        self.operation_counts = {}

    def start_timing(self):
        """Start timing measurement."""
        self.start_time = time.time()

    def stop_timing(self):
        """Stop timing measurement."""
        self.end_time = time.time()

    def get_duration(self) -> float:
        """Get the measured duration in seconds."""
        if self.start_time is None or self.end_time is None:
            return 0.0
        return self.end_time - self.start_time

    def record_memory_usage(self, label: str):
        """Record current memory usage."""
        import os

        import psutil

        process = psutil.Process(os.getpid())
        memory_info = process.memory_info()
        self.memory_usage[label] = {
            "rss": memory_info.rss,
            "vms": memory_info.vms,
            "timestamp": time.time(),
        }

    def increment_operation(self, operation: str):
        """Increment operation counter."""
        self.operation_counts[operation] = self.operation_counts.get(operation, 0) + 1

    def get_summary(self) -> dict[str, Any]:
        """Get summary of collected metrics."""
        return {
            "duration": self.get_duration(),
            "memory_usage": self.memory_usage,
            "operation_counts": self.operation_counts,
        }


class LogCapture:
    """Utility for capturing log messages during tests."""

    def __init__(self, logger_name: str = None):
        self.logger_name = logger_name
        self.captured_logs = []
        self.original_handlers = []
        self.mock_handler = None

    def start_capture(self):
        """Start capturing log messages."""
        import logging

        if self.logger_name:
            logger = logging.getLogger(self.logger_name)
        else:
            logger = logging.getLogger()

        # Create mock handler
        self.mock_handler = Mock()
        self.mock_handler.emit = self._capture_log_record

        # Store original handlers
        self.original_handlers = logger.handlers.copy()

        # Add our mock handler
        logger.addHandler(self.mock_handler)

    def stop_capture(self):
        """Stop capturing log messages."""
        import logging

        if self.logger_name:
            logger = logging.getLogger(self.logger_name)
        else:
            logger = logging.getLogger()

        # Remove mock handler
        if self.mock_handler in logger.handlers:
            logger.removeHandler(self.mock_handler)

    def _capture_log_record(self, record):
        """Capture a log record."""
        self.captured_logs.append(
            {
                "level": record.levelname,
                "message": record.getMessage(),
                "timestamp": record.created,
                "module": record.module,
                "function": record.funcName,
            }
        )

    def get_logs(self, level: str = None) -> list[dict[str, Any]]:
        """Get captured logs, optionally filtered by level."""
        if level:
            return [log for log in self.captured_logs if log["level"] == level.upper()]
        return self.captured_logs.copy()

    def has_log_message(self, message: str, level: str = None) -> bool:
        """Check if a specific log message was captured."""
        logs = self.get_logs(level)
        return any(message in log["message"] for log in logs)

    def clear_logs(self):
        """Clear all captured logs."""
        self.captured_logs.clear()

    def __enter__(self):
        self.start_capture()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop_capture()


def create_mock_scraper(name: str = "MockScraper", results: list[WoolData] = None):
    """Create a mock scraper for testing."""
    from wool_scraper.scrapers.abstract_scraper import AbstractScraper

    mock_scraper = Mock(spec=AbstractScraper)
    mock_scraper.get_site_name.return_value = name
    mock_scraper.get_base_url.return_value = "https://mock-site.com"
    mock_scraper.search_wool.return_value = results or []
    mock_scraper.validate_connection.return_value = True
    mock_scraper.get_supported_features.return_value = [
        "basic_search",
        "price_extraction",
    ]

    return mock_scraper


def create_mock_pipeline():
    """Create a mock data pipeline for testing."""
    from wool_scraper.pipeline.data_pipeline import DataPipeline

    mock_pipeline = Mock(spec=DataPipeline)
    mock_pipeline.process_data.side_effect = lambda data: data  # Return data unchanged
    mock_pipeline.clean_price.side_effect = (
        lambda price: float(price) if price else None
    )

    return mock_pipeline


def create_mock_exporter():
    """Create a mock Excel exporter for testing."""
    from wool_scraper.exporters.excel_exporter import ExcelExporter

    mock_exporter = Mock(spec=ExcelExporter)
    mock_exporter.export_wool_data.return_value = True

    return mock_exporter


def assert_wool_data_equal(
    wool1: WoolData, wool2: WoolData, ignore_timestamp: bool = True
):
    """Assert that two WoolData objects are equal."""
    assert wool1.name == wool2.name
    assert wool1.brand == wool2.brand
    assert wool1.price == wool2.price
    assert wool1.availability == wool2.availability
    assert wool1.needle_size == wool2.needle_size
    assert wool1.composition == wool2.composition
    assert wool1.source_url == wool2.source_url

    if not ignore_timestamp:
        assert wool1.scraped_at == wool2.scraped_at


def generate_test_data_variations() -> list[dict[str, Any]]:
    """Generate various test data combinations for parameterized tests."""
    from tests.fixtures.test_config import (
        TEST_AVAILABILITIES,
        TEST_COMPOSITIONS,
        TEST_NEEDLE_SIZES,
        TEST_WOOL_BRANDS,
        TEST_WOOL_NAMES,
    )

    variations = []

    # Create combinations of different attributes
    for i, brand in enumerate(TEST_WOOL_BRANDS[:3]):  # Limit to first 3 for performance
        for j, name in enumerate(TEST_WOOL_NAMES[:3]):
            variations.append(
                {
                    "brand": brand,
                    "name": name,
                    "price": round(2.0 + (i + j) * 0.5, 2),
                    "availability": TEST_AVAILABILITIES[i % len(TEST_AVAILABILITIES)],
                    "composition": TEST_COMPOSITIONS[j % len(TEST_COMPOSITIONS)],
                    "needle_size": TEST_NEEDLE_SIZES[(i + j) % len(TEST_NEEDLE_SIZES)],
                }
            )

    return variations


# Pytest fixtures that can be imported
@pytest.fixture
def mock_http_server():
    """Fixture providing a mock HTTP server."""
    with MockHTTPServer() as server:
        yield server


@pytest.fixture
def test_metrics():
    """Fixture providing test metrics collection."""
    metrics = TestMetrics()
    metrics.start_timing()
    yield metrics
    metrics.stop_timing()


@pytest.fixture
def log_capture():
    """Fixture providing log capture functionality."""
    with LogCapture() as capture:
        yield capture


@pytest.fixture
def temp_directory():
    """Fixture providing a temporary directory."""
    import tempfile

    temp_dir = tempfile.mkdtemp()
    yield temp_dir

    # Cleanup
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
