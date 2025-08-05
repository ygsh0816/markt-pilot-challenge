"""Unit tests for wool data models."""

from datetime import datetime

import pytest

from tests.fixtures.sample_data import SAMPLE_WOOL_OBJECTS
from wool_scraper.models.wool_data import ScrapingResult, WoolData, WoolSearchQuery


class TestWoolData:
    """Test cases for WoolData model."""

    def test_wool_data_creation_with_required_fields(self):
        """Test creating WoolData with only required fields."""
        wool = WoolData(name="Test Wool", brand="Test Brand")

        assert wool.name == "Test Wool"
        assert wool.brand == "Test Brand"
        assert wool.price is None
        assert wool.availability is None
        assert wool.needle_size is None
        assert wool.composition is None
        assert wool.source_url is None
        assert isinstance(wool.scraped_at, datetime)

    def test_wool_data_creation_with_all_fields(self):
        """Test creating WoolData with all fields."""
        scraped_time = datetime(2024, 1, 1, 12, 0, 0)
        wool = WoolData(
            name="Natura XL",
            brand="DMC",
            price=4.99,
            availability="In stock",
            needle_size="6-7mm",
            composition="100% Cotton",
            source_url="https://example.com/wool",
            scraped_at=scraped_time,
        )

        assert wool.name == "Natura XL"
        assert wool.brand == "DMC"
        assert wool.price == 4.99
        assert wool.availability == "In stock"
        assert wool.needle_size == "6-7mm"
        assert wool.composition == "100% Cotton"
        assert wool.source_url == "https://example.com/wool"
        assert wool.scraped_at == scraped_time

    def test_wool_data_validation_empty_name(self):
        """Test that empty name raises ValueError."""
        with pytest.raises(ValueError, match="Wool name cannot be empty"):
            WoolData(name="", brand="Test Brand")

        with pytest.raises(ValueError, match="Wool name cannot be empty"):
            WoolData(name="   ", brand="Test Brand")

    def test_wool_data_validation_empty_brand(self):
        """Test that empty brand raises ValueError."""
        with pytest.raises(ValueError, match="Wool brand cannot be empty"):
            WoolData(name="Test Wool", brand="")

        with pytest.raises(ValueError, match="Wool brand cannot be empty"):
            WoolData(name="Test Wool", brand="   ")

    def test_wool_data_validation_negative_price(self):
        """Test that negative price raises ValueError."""
        with pytest.raises(ValueError, match="Price cannot be negative"):
            WoolData(name="Test Wool", brand="Test Brand", price=-1.0)

    def test_wool_data_validation_zero_price_allowed(self):
        """Test that zero price is allowed."""
        wool = WoolData(name="Test Wool", brand="Test Brand", price=0.0)
        assert wool.price == 0.0

    def test_wool_data_string_price_not_validated_in_init(self):
        """Test that string prices are not validated in __init__ (handled by pipeline)."""
        # This should not raise an error - string prices are handled by the pipeline
        wool = WoolData(name="Test Wool", brand="Test Brand", price="4.99")
        assert wool.price == "4.99"

    def test_wool_data_equality(self):
        """Test WoolData equality comparison."""
        wool1 = WoolData(name="Test Wool", brand="Test Brand", price=4.99)
        wool2 = WoolData(name="Test Wool", brand="Test Brand", price=4.99)
        wool3 = WoolData(name="Different Wool", brand="Test Brand", price=4.99)

        # Note: dataclass equality compares all fields including scraped_at
        # So we need to set the same scraped_at time for equality
        scraped_time = datetime(2024, 1, 1, 12, 0, 0)
        wool1.scraped_at = scraped_time
        wool2.scraped_at = scraped_time
        wool3.scraped_at = scraped_time

        assert wool1 == wool2
        assert wool1 != wool3

    def test_wool_data_repr(self):
        """Test WoolData string representation."""
        wool = WoolData(name="Test Wool", brand="Test Brand", price=4.99)
        repr_str = repr(wool)

        assert "Test Wool" in repr_str
        assert "Test Brand" in repr_str
        assert "4.99" in repr_str


class TestScrapingResult:
    """Test cases for ScrapingResult model."""

    def test_scraping_result_creation_empty(self):
        """Test creating empty ScrapingResult."""
        result = ScrapingResult()

        assert result.successful_items == []
        assert result.failed_items == []
        assert result.total_processed == 0
        assert result.execution_time == 0.0
        assert result.errors == []
        assert result.scraper_name == ""

    def test_scraping_result_creation_with_data(self):
        """Test creating ScrapingResult with data."""
        successful_items = SAMPLE_WOOL_OBJECTS[:2]
        failed_items = [{"brand": "Test", "name": "Wool", "error": "Not found"}]
        errors = ["Error 1", "Error 2"]

        result = ScrapingResult(
            successful_items=successful_items,
            failed_items=failed_items,
            total_processed=3,
            execution_time=45.5,
            errors=errors,
            scraper_name="TestScraper",
        )

        assert result.successful_items == successful_items
        assert result.failed_items == failed_items
        assert result.total_processed == 3
        assert result.execution_time == 45.5
        assert result.errors == errors
        assert result.scraper_name == "TestScraper"

    def test_success_rate_calculation(self):
        """Test success rate calculation."""
        result = ScrapingResult()

        # Empty result should have 0% success rate
        assert result.success_rate == 0.0

        # Add some data
        result.successful_items = SAMPLE_WOOL_OBJECTS[:2]
        result.total_processed = 3

        # 2 successful out of 3 total = 66.67%
        assert abs(result.success_rate - 66.67) < 0.01

    def test_failure_count_property(self):
        """Test failure count property."""
        result = ScrapingResult()
        assert result.failure_count == 0

        result.failed_items = [
            {"brand": "Test1", "name": "Wool1", "error": "Error1"},
            {"brand": "Test2", "name": "Wool2", "error": "Error2"},
        ]
        assert result.failure_count == 2

    def test_add_successful_item(self):
        """Test adding successful item."""
        result = ScrapingResult()
        wool = SAMPLE_WOOL_OBJECTS[0]

        result.add_successful_item(wool)

        assert len(result.successful_items) == 1
        assert result.successful_items[0] == wool

    def test_add_failed_item(self):
        """Test adding failed item."""
        result = ScrapingResult()

        result.add_failed_item("TestBrand", "TestWool", "Not found")

        assert len(result.failed_items) == 1
        assert len(result.errors) == 1

        failed_item = result.failed_items[0]
        assert failed_item["brand"] == "TestBrand"
        assert failed_item["name"] == "TestWool"
        assert failed_item["error"] == "Not found"
        assert "timestamp" in failed_item

        assert "Failed to scrape TestBrand TestWool: Not found" in result.errors[0]


class TestWoolSearchQuery:
    """Test cases for WoolSearchQuery model."""

    def test_wool_search_query_creation_basic(self):
        """Test creating basic WoolSearchQuery."""
        query = WoolSearchQuery(brand="DMC", name="Natura XL")

        assert query.brand == "DMC"
        assert query.name == "Natura XL"
        assert query.search_terms == []
        assert query.exact_match is False

    def test_wool_search_query_creation_with_options(self):
        """Test creating WoolSearchQuery with all options."""
        search_terms = ["cotton", "yarn"]
        query = WoolSearchQuery(
            brand="DMC", name="Natura XL", search_terms=search_terms, exact_match=True
        )

        assert query.brand == "DMC"
        assert query.name == "Natura XL"
        assert query.search_terms == search_terms
        assert query.exact_match is True

    def test_wool_search_query_validation_empty_brand(self):
        """Test that empty brand raises ValueError."""
        with pytest.raises(ValueError, match="Brand cannot be empty"):
            WoolSearchQuery(brand="", name="Test Wool")

        with pytest.raises(ValueError, match="Brand cannot be empty"):
            WoolSearchQuery(brand="   ", name="Test Wool")

    def test_wool_search_query_validation_empty_name(self):
        """Test that empty name raises ValueError."""
        with pytest.raises(ValueError, match="Name cannot be empty"):
            WoolSearchQuery(brand="Test Brand", name="")

        with pytest.raises(ValueError, match="Name cannot be empty"):
            WoolSearchQuery(brand="Test Brand", name="   ")

    def test_full_search_term_property(self):
        """Test full_search_term property."""
        query = WoolSearchQuery(brand="DMC", name="Natura XL")
        assert query.full_search_term == "DMC Natura XL"

        query_with_terms = WoolSearchQuery(
            brand="DMC", name="Natura XL", search_terms=["cotton", "yarn"]
        )
        assert query_with_terms.full_search_term == "DMC Natura XL cotton yarn"

    def test_full_search_term_with_empty_terms(self):
        """Test full_search_term with empty search terms."""
        query = WoolSearchQuery(
            brand="DMC", name="Natura XL", search_terms=["", "  ", "cotton", ""]
        )
        # Should filter out empty terms
        assert query.full_search_term == "DMC Natura XL cotton"

    def test_to_dict_method(self):
        """Test to_dict method."""
        query = WoolSearchQuery(
            brand="DMC", name="Natura XL", search_terms=["cotton"], exact_match=True
        )

        result_dict = query.to_dict()

        expected = {
            "brand": "DMC",
            "name": "Natura XL",
            "search_terms": ["cotton"],
            "exact_match": True,
            "full_search_term": "DMC Natura XL cotton",
        }

        assert result_dict == expected

    def test_wool_search_query_equality(self):
        """Test WoolSearchQuery equality."""
        query1 = WoolSearchQuery(brand="DMC", name="Natura XL")
        query2 = WoolSearchQuery(brand="DMC", name="Natura XL")
        query3 = WoolSearchQuery(brand="Drops", name="Safran")

        assert query1 == query2
        assert query1 != query3

    def test_wool_search_query_repr(self):
        """Test WoolSearchQuery string representation."""
        query = WoolSearchQuery(brand="DMC", name="Natura XL")
        repr_str = repr(query)

        assert "DMC" in repr_str
        assert "Natura XL" in repr_str
