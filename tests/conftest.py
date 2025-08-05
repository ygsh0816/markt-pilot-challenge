"""Pytest configuration and shared fixtures."""

import os
import shutil
import tempfile
from collections.abc import Generator
from typing import List
from unittest.mock import Mock, patch

import pytest

from tests.fixtures.sample_data import SAMPLE_WOOL_OBJECTS
from tests.fixtures.test_config import TestConfig, TestDataFactory, TestFileManager
from tests.fixtures.test_utilities import LogCapture, MockHTTPServer, TestMetrics
from wool_scraper.models.wool_data import WoolData


# Configure pytest markers
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line("markers", "unit: mark test as a unit test")
    config.addinivalue_line("markers", "integration: mark test as an integration test")
    config.addinivalue_line("markers", "slow: mark test as slow running")
    config.addinivalue_line("markers", "network: mark test as requiring network access")


def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers based on test location."""
    for item in items:
        # Add unit marker to tests in unit directory
        if "unit" in str(item.fspath):
            item.add_marker(pytest.mark.unit)

        # Add integration marker to tests in integration directory
        if "integration" in str(item.fspath):
            item.add_marker(pytest.mark.integration)

        # Add slow marker to tests with "slow" in name
        if "slow" in item.name.lower():
            item.add_marker(pytest.mark.slow)


# Configuration fixtures
@pytest.fixture(scope="session")
def test_config() -> TestConfig:
    """Provide test configuration for the session."""
    return TestConfig.from_env()


@pytest.fixture
def data_factory() -> TestDataFactory:
    """Provide test data factory."""
    return TestDataFactory()


# File management fixtures
@pytest.fixture
def temp_dir() -> Generator[str, None, None]:
    """Provide a temporary directory that's cleaned up after the test."""
    temp_path = tempfile.mkdtemp()
    yield temp_path

    # Cleanup
    if os.path.exists(temp_path):
        shutil.rmtree(temp_path)


@pytest.fixture
def file_manager(temp_dir) -> Generator[TestFileManager, None, None]:
    """Provide a test file manager."""
    manager = TestFileManager(temp_dir)
    yield manager
    manager.cleanup()


# Sample data fixtures
@pytest.fixture
def sample_wool_data() -> List[WoolData]:
    """Provide sample wool data for testing."""
    return SAMPLE_WOOL_OBJECTS.copy()


@pytest.fixture
def single_wool_data(data_factory) -> WoolData:
    """Provide a single WoolData object for testing."""
    return data_factory.create_wool_data()


@pytest.fixture
def wool_data_batch(data_factory) -> List[WoolData]:
    """Provide a batch of WoolData objects for testing."""
    return data_factory.create_wool_data_batch(5)


@pytest.fixture
def empty_wool_data() -> List[WoolData]:
    """Provide an empty list of wool data."""
    return []


# Mock fixtures
@pytest.fixture
def mock_http_server() -> Generator[MockHTTPServer, None, None]:
    """Provide a mock HTTP server for testing scrapers."""
    with MockHTTPServer() as server:
        yield server


@pytest.fixture
def mock_scraper():
    """Provide a mock scraper for testing."""
    from tests.fixtures.test_utilities import create_mock_scraper

    return create_mock_scraper()


@pytest.fixture
def mock_pipeline():
    """Provide a mock data pipeline for testing."""
    from tests.fixtures.test_utilities import create_mock_pipeline

    return create_mock_pipeline()


@pytest.fixture
def mock_exporter():
    """Provide a mock Excel exporter for testing."""
    from tests.fixtures.test_utilities import create_mock_exporter

    return create_mock_exporter()


# Logging fixtures
@pytest.fixture
def log_capture() -> Generator[LogCapture, None, None]:
    """Provide log capture functionality."""
    with LogCapture() as capture:
        yield capture


@pytest.fixture
def scraper_log_capture() -> Generator[LogCapture, None, None]:
    """Provide log capture specifically for scraper logs."""
    with LogCapture("wool_scraper.scrapers") as capture:
        yield capture


# Metrics fixtures
@pytest.fixture
def test_metrics() -> Generator[TestMetrics, None, None]:
    """Provide test metrics collection."""
    metrics = TestMetrics()
    metrics.start_timing()
    yield metrics
    metrics.stop_timing()


# Component fixtures
@pytest.fixture
def wollplatz_scraper():
    """Provide a WollplatzScraper instance for testing."""
    from wool_scraper.scrapers.wollplatz_scraper import WollplatzScraper

    return WollplatzScraper()


@pytest.fixture
def data_pipeline():
    """Provide a DataPipeline instance for testing."""
    from wool_scraper.pipeline.data_pipeline import DataPipeline

    return DataPipeline()


@pytest.fixture
def excel_exporter():
    """Provide an ExcelExporter instance for testing."""
    from wool_scraper.exporters.excel_exporter import ExcelExporter

    return ExcelExporter()


@pytest.fixture
def scraper_manager(wollplatz_scraper):
    """Provide a ScraperManager instance for testing."""
    from wool_scraper.scrapers.scraper_manager import ScraperManager

    return ScraperManager([wollplatz_scraper])


# Validator fixtures
@pytest.fixture
def price_validator():
    """Provide a PriceValidator instance for testing."""
    from wool_scraper.pipeline.validators import PriceValidator

    return PriceValidator()


@pytest.fixture
def availability_validator():
    """Provide an AvailabilityValidator instance for testing."""
    from wool_scraper.pipeline.validators import AvailabilityValidator

    return AvailabilityValidator()


@pytest.fixture
def composition_validator():
    """Provide a CompositionValidator instance for testing."""
    from wool_scraper.pipeline.validators import CompositionValidator

    return CompositionValidator()


# Error handling fixtures
@pytest.fixture
def retry_handler(test_config):
    """Provide a RetryHandler instance for testing."""
    from wool_scraper.utils.retry_handler import RetryHandler

    return RetryHandler(**test_config.retry_config)  # Use test-specific retry config


@pytest.fixture
def error_handler():
    """Provide an ErrorHandler instance for testing."""
    from wool_scraper.utils.error_handler import ErrorHandler

    return ErrorHandler()


# Patching fixtures
@pytest.fixture
def mock_requests():
    """Mock the requests library for testing."""
    with patch("requests.Session") as mock_session:
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.content = b"<html><body>Mock response</body></html>"
        mock_response.text = "Mock response"

        mock_session.return_value.get.return_value = mock_response
        mock_session.return_value.post.return_value = mock_response

        yield mock_session


@pytest.fixture
def mock_time_sleep():
    """Mock time.sleep to speed up tests."""
    with patch("time.sleep") as mock_sleep:
        yield mock_sleep


@pytest.fixture
def mock_datetime():
    """Mock datetime for consistent timestamps in tests."""
    from datetime import datetime

    fixed_time = datetime(2024, 1, 1, 12, 0, 0)

    with patch("wool_scraper.models.wool_data.datetime") as mock_dt:
        mock_dt.now.return_value = fixed_time
        mock_dt.side_effect = lambda *args, **kwargs: datetime(*args, **kwargs)
        yield mock_dt


# Performance testing fixtures
@pytest.fixture(params=[10, 50, 100])
def performance_dataset_size(request):
    """Provide different dataset sizes for performance testing."""
    return request.param


@pytest.fixture
def large_wool_dataset(data_factory, performance_dataset_size) -> List[WoolData]:
    """Provide large datasets for performance testing."""
    return data_factory.create_wool_data_batch(performance_dataset_size)


# Error simulation fixtures
@pytest.fixture(
    params=[
        {"status": 404, "message": "Not Found"},
        {"status": 500, "message": "Server Error"},
        {"status": 429, "message": "Rate Limited"},
    ]
)
def http_error_scenario(request):
    """Provide different HTTP error scenarios for testing."""
    return request.param


@pytest.fixture(
    params=["network_timeout", "connection_error", "malformed_html", "empty_response"]
)
def error_scenario(request):
    """Provide different error scenarios for testing."""
    from tests.fixtures.test_config import ERROR_SCENARIOS

    return ERROR_SCENARIOS[request.param]


# Cleanup fixtures
@pytest.fixture(autouse=True)
def cleanup_temp_files():
    """Automatically cleanup temporary files after each test."""
    # Setup
    temp_files = []

    yield temp_files

    # Cleanup
    for file_path in temp_files:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except OSError:
            pass


@pytest.fixture(autouse=True)
def reset_logging():
    """Reset logging configuration after each test."""
    import logging

    # Store original state
    original_level = logging.root.level
    original_handlers = logging.root.handlers.copy()

    yield

    # Reset to original state
    logging.root.level = original_level
    logging.root.handlers = original_handlers


# Parametrized fixtures for comprehensive testing
@pytest.fixture(
    params=[
        {"name": "Test Wool", "brand": "Test Brand", "price": 4.99},
        {"name": "Ümlauts Wölle", "brand": "Spëcial", "price": 5.99},
        {"name": "Wool with 'quotes'", "brand": "Brand & Co", "price": 3.50},
    ]
)
def varied_wool_data(request, data_factory):
    """Provide varied wool data for comprehensive testing."""
    params = request.param
    return data_factory.create_wool_data(**params)


@pytest.fixture(params=["4,99 €", "€ 5.50", "2.75", "invalid", ""])
def price_test_cases(request):
    """Provide various price formats for testing."""
    return request.param


@pytest.fixture(params=["Auf Lager", "ausverkauft", "verfügbar", "In stock", ""])
def availability_test_cases(request):
    """Provide various availability formats for testing."""
    return request.param


# Session-scoped fixtures for expensive operations
@pytest.fixture(scope="session")
def session_temp_dir():
    """Provide a session-scoped temporary directory."""
    temp_path = tempfile.mkdtemp()
    yield temp_path

    # Cleanup at end of session
    if os.path.exists(temp_path):
        shutil.rmtree(temp_path)


# Conditional fixtures based on test configuration
@pytest.fixture
def skip_slow_tests(test_config):
    """Skip slow tests if disabled in configuration."""
    if not test_config.slow_tests_enabled:
        pytest.skip("Slow tests are disabled")


@pytest.fixture
def skip_integration_tests(test_config):
    """Skip integration tests if disabled in configuration."""
    if not test_config.integration_tests_enabled:
        pytest.skip("Integration tests are disabled")


@pytest.fixture
def skip_network_tests(test_config):
    """Skip network tests if mock responses are enabled."""
    if test_config.mock_responses_enabled:
        pytest.skip("Network tests skipped when mock responses are enabled")
