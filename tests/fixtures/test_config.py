"""Test configuration and utilities."""

import os
import tempfile
from dataclasses import dataclass
from typing import Any, Dict, List

from wool_scraper.models.wool_data import ScrapingResult, WoolData, WoolSearchQuery


@dataclass
class TestConfig:
    """Configuration for test environment."""

    temp_dir: str
    mock_responses_enabled: bool = True
    slow_tests_enabled: bool = False
    integration_tests_enabled: bool = True
    test_timeout: int = 5  # Reduced from 30
    max_test_retries: int = 2  # Reduced from 3

    # Test retry configuration
    retry_config = {
        "max_retries": 2,
        "base_delay": 0.01,  # Reduced from 1.0
        "max_delay": 0.1,  # Reduced from 60.0
        "backoff_factor": 1.5,  # Reduced from 2.0
        "jitter": False,  # Disabled to make tests more deterministic
    }

    @classmethod
    def from_env(cls) -> "TestConfig":
        """Create test config from environment variables."""
        return cls(
            temp_dir=os.environ.get("TEST_TEMP_DIR", tempfile.gettempdir()),
            mock_responses_enabled=os.environ.get("MOCK_RESPONSES", "true").lower()
            == "true",
            slow_tests_enabled=os.environ.get("RUN_SLOW_TESTS", "false").lower()
            == "true",
            integration_tests_enabled=os.environ.get(
                "RUN_INTEGRATION_TESTS", "true"
            ).lower()
            == "true",
            test_timeout=int(os.environ.get("TEST_TIMEOUT", "5")),
            max_test_retries=int(os.environ.get("MAX_TEST_RETRIES", "2")),
        )


class TestDataFactory:
    """Factory for creating test data objects."""

    @staticmethod
    def create_wool_data(
        name: str = "Test Wool",
        brand: str = "Test Brand",
        price: float = 4.99,
        availability: str = "In stock",
        needle_size: str = "6mm",
        composition: str = "100% Cotton",
        source_url: str = "https://example.com/test",
    ) -> WoolData:
        """Create a WoolData object with test data."""
        return WoolData(
            name=name,
            brand=brand,
            price=price,
            availability=availability,
            needle_size=needle_size,
            composition=composition,
            source_url=source_url,
        )

    @staticmethod
    def create_wool_data_batch(count: int = 5) -> List[WoolData]:
        """Create a batch of WoolData objects for testing."""
        wools = []
        brands = ["DMC", "Drops", "Stylecraft", "Hahn", "Rowan"]
        names = ["Natura XL", "Safran", "Special DK", "Alpacca", "Cotton Glace"]
        prices = [4.99, 2.50, 3.75, 6.99, 5.25]
        availabilities = [
            "In stock",
            "Out of stock",
            "Limited stock",
            "In stock",
            "In stock",
        ]

        for i in range(count):
            wool = TestDataFactory.create_wool_data(
                name=names[i % len(names)],
                brand=brands[i % len(brands)],
                price=prices[i % len(prices)],
                availability=availabilities[i % len(availabilities)],
                source_url=f"https://example.com/product/{i}",
            )
            wools.append(wool)

        return wools

    @staticmethod
    def create_search_query(
        brand: str = "DMC",
        name: str = "Natura XL",
        search_terms: List[str] = None,
        exact_match: bool = False,
    ) -> WoolSearchQuery:
        """Create a WoolSearchQuery object for testing."""
        return WoolSearchQuery(
            brand=brand,
            name=name,
            search_terms=search_terms or [],
            exact_match=exact_match,
        )

    @staticmethod
    def create_scraping_result(
        successful_count: int = 3,
        failed_count: int = 1,
        scraper_name: str = "TestScraper",
    ) -> ScrapingResult:
        """Create a ScrapingResult object for testing."""
        successful_items = TestDataFactory.create_wool_data_batch(successful_count)

        failed_items = []
        for i in range(failed_count):
            failed_items.append(
                {
                    "brand": f"FailedBrand{i}",
                    "name": f"FailedWool{i}",
                    "error": f"Test error {i}",
                    "timestamp": "2024-01-01T12:00:00",
                }
            )

        result = ScrapingResult(
            successful_items=successful_items,
            failed_items=failed_items,
            total_processed=successful_count + failed_count,
            execution_time=45.5,
            scraper_name=scraper_name,
        )

        return result


class MockResponseBuilder:
    """Builder for creating mock HTTP responses."""

    def __init__(self):
        self.responses = []

    def add_search_response(
        self, query: str, status: int = 200, response_type: str = "success"
    ) -> "MockResponseBuilder":
        """Add a mock search response."""
        from tests.fixtures.mock_responses import MOCK_HTTP_RESPONSES

        if status == 200:
            body = MOCK_HTTP_RESPONSES[200][f"search_{response_type}"]
        else:
            body = MOCK_HTTP_RESPONSES[status]

        self.responses.append(
            {
                "method": "GET",
                "url": f"https://www.wollplatz.de/search?q={query}",
                "body": body,
                "status": status,
            }
        )

        return self

    def add_product_response(
        self, product_id: str, status: int = 200, response_type: str = "dmc"
    ) -> "MockResponseBuilder":
        """Add a mock product page response."""
        from tests.fixtures.mock_responses import MOCK_HTTP_RESPONSES

        if status == 200:
            body = MOCK_HTTP_RESPONSES[200][f"product_{response_type}"]
        else:
            body = MOCK_HTTP_RESPONSES[status]

        self.responses.append(
            {
                "method": "GET",
                "url": f"https://www.wollplatz.de/product/{product_id}",
                "body": body,
                "status": status,
            }
        )

        return self

    def build(self) -> List[Dict[str, Any]]:
        """Build the list of mock responses."""
        return self.responses.copy()


class TestFileManager:
    """Manager for test files and temporary directories."""

    def __init__(self, base_dir: str = None):
        self.base_dir = base_dir or tempfile.mkdtemp()
        self.created_files = []
        self.created_dirs = []

    def create_temp_file(self, filename: str, content: str = "") -> str:
        """Create a temporary file with given content."""
        file_path = os.path.join(self.base_dir, filename)

        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)

        self.created_files.append(file_path)
        return file_path

    def create_temp_dir(self, dirname: str) -> str:
        """Create a temporary directory."""
        dir_path = os.path.join(self.base_dir, dirname)
        os.makedirs(dir_path, exist_ok=True)
        self.created_dirs.append(dir_path)
        return dir_path

    def cleanup(self):
        """Clean up all created files and directories."""
        import shutil

        # Remove files
        for file_path in self.created_files:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except OSError:
                pass

        # Remove directories
        for dir_path in self.created_dirs:
            try:
                if os.path.exists(dir_path):
                    shutil.rmtree(dir_path)
            except OSError:
                pass

        # Remove base directory
        try:
            if os.path.exists(self.base_dir):
                shutil.rmtree(self.base_dir)
        except OSError:
            pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()


class TestAssertions:
    """Custom assertions for wool scraper testing."""

    @staticmethod
    def assert_wool_data_valid(wool: WoolData):
        """Assert that WoolData object is valid."""
        assert isinstance(wool, WoolData)
        assert wool.name and wool.name.strip()
        assert wool.brand and wool.brand.strip()

        if wool.price is not None:
            assert isinstance(wool.price, (int, float))
            assert wool.price >= 0

        if wool.availability is not None:
            assert isinstance(wool.availability, str)

        if wool.source_url is not None:
            assert isinstance(wool.source_url, str)
            assert wool.source_url.startswith(("http://", "https://"))

    @staticmethod
    def assert_scraping_result_valid(result: ScrapingResult):
        """Assert that ScrapingResult object is valid."""
        assert isinstance(result, ScrapingResult)
        assert isinstance(result.successful_items, list)
        assert isinstance(result.failed_items, list)
        assert isinstance(result.total_processed, int)
        assert isinstance(result.execution_time, (int, float))
        assert result.total_processed >= 0
        assert result.execution_time >= 0

        # Validate successful items
        for item in result.successful_items:
            TestAssertions.assert_wool_data_valid(item)

        # Validate failed items
        for item in result.failed_items:
            assert isinstance(item, dict)
            assert "brand" in item
            assert "name" in item
            assert "error" in item

    @staticmethod
    def assert_excel_file_valid(file_path: str, expected_rows: int = None):
        """Assert that Excel file is valid and contains expected data."""
        assert os.path.exists(file_path)
        assert os.path.getsize(file_path) > 0

        import pandas as pd

        df = pd.read_excel(file_path)

        # Check basic structure
        assert len(df.columns) > 0

        if expected_rows is not None:
            assert len(df) == expected_rows

        # Check for expected columns
        expected_columns = ["name", "brand", "price", "availability"]
        for col in expected_columns:
            assert col in df.columns, f"Missing column: {col}"


# Test data constants
TEST_WOOL_BRANDS = ["DMC", "Drops", "Stylecraft", "Hahn", "Rowan", "Patons", "Bernat"]
TEST_WOOL_NAMES = [
    "Natura XL",
    "Safran",
    "Special DK",
    "Alpacca Speciale",
    "Cotton Glace",
    "Fairytale Fabulous",
    "Super Value",
    "Baby Merino Mix",
    "Karisma",
]
TEST_COMPOSITIONS = [
    "100% Cotton",
    "100% Wool",
    "50% Wool, 50% Acrylic",
    "75% Cotton, 25% Polyester",
    "100% Merino Wool",
    "60% Cotton, 40% Acrylic",
    "100% Alpaca",
]
TEST_NEEDLE_SIZES = [
    "3mm",
    "3.5mm",
    "4mm",
    "4.5mm",
    "5mm",
    "5.5mm",
    "6mm",
    "6.5mm",
    "7mm",
]
TEST_AVAILABILITIES = ["In stock", "Out of stock", "Limited stock", "Pre-order"]

# Performance test constants
PERFORMANCE_TEST_SIZES = {"small": 10, "medium": 100, "large": 1000, "xlarge": 5000}

# Error simulation constants
ERROR_SCENARIOS = {
    "network_timeout": {
        "exception": "requests.exceptions.Timeout",
        "message": "Request timed out",
    },
    "connection_error": {
        "exception": "requests.exceptions.ConnectionError",
        "message": "Connection failed",
    },
    "http_404": {"status": 404, "message": "Page not found"},
    "http_500": {"status": 500, "message": "Internal server error"},
    "http_429": {"status": 429, "message": "Rate limited"},
    "malformed_html": {"html": "malformed", "message": "Invalid HTML structure"},
    "empty_response": {"html": "empty", "message": "Empty response body"},
}
