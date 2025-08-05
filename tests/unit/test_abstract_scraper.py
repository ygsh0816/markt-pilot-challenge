"""Unit tests for abstract scraper interface."""

from unittest.mock import Mock, patch

import pytest

from tests.fixtures.sample_data import SAMPLE_WOOL_OBJECTS
from wool_scraper.models.wool_data import WoolData, WoolSearchQuery
from wool_scraper.scrapers.abstract_scraper import AbstractScraper


class ConcreteTestScraper(AbstractScraper):
    """Concrete implementation of AbstractScraper for testing."""

    def __init__(self, site_name="TestSite", base_url="https://test.com"):
        self.site_name = site_name
        self.base_url = base_url
        self.search_results = []

    def get_site_name(self) -> str:
        return self.site_name

    def get_base_url(self) -> str:
        return self.base_url

    def search_wool(self, brand: str, name: str) -> list[WoolData]:
        # Return predefined results for testing
        return self.search_results

    def set_search_results(self, results: list[WoolData]) -> None:
        """Helper method to set search results for testing."""
        self.search_results = results


class TestAbstractScraper:
    """Test cases for AbstractScraper abstract base class."""

    def test_cannot_instantiate_abstract_scraper(self):
        """Test that AbstractScraper cannot be instantiated directly."""
        with pytest.raises(TypeError):
            AbstractScraper()

    def test_concrete_scraper_implementation(self):
        """Test that concrete implementation works correctly."""
        scraper = ConcreteTestScraper()

        assert scraper.get_site_name() == "TestSite"
        assert scraper.get_base_url() == "https://test.com"
        assert scraper.search_wool("DMC", "Natura XL") == []

    def test_concrete_scraper_with_custom_values(self):
        """Test concrete scraper with custom site name and URL."""
        scraper = ConcreteTestScraper(
            site_name="CustomSite", base_url="https://custom.com"
        )

        assert scraper.get_site_name() == "CustomSite"
        assert scraper.get_base_url() == "https://custom.com"

    def test_search_wool_with_results(self):
        """Test search_wool method with predefined results."""
        scraper = ConcreteTestScraper()
        expected_results = SAMPLE_WOOL_OBJECTS[:2]
        scraper.set_search_results(expected_results)

        results = scraper.search_wool("DMC", "Natura XL")

        assert results == expected_results
        assert len(results) == 2

    def test_search_wool_with_query_default_implementation(self):
        """Test search_wool_with_query default implementation."""
        scraper = ConcreteTestScraper()
        expected_results = SAMPLE_WOOL_OBJECTS[:1]
        scraper.set_search_results(expected_results)

        query = WoolSearchQuery(brand="DMC", name="Natura XL")
        results = scraper.search_wool_with_query(query)

        assert results == expected_results

    def test_search_wool_with_query_custom_implementation(self):
        """Test that concrete scrapers can override search_wool_with_query."""

        class CustomQueryScraper(ConcreteTestScraper):
            def search_wool_with_query(self, query: WoolSearchQuery) -> list[WoolData]:
                # Custom implementation that uses additional search terms
                if query.search_terms:
                    # Return different results when search terms are present
                    return SAMPLE_WOOL_OBJECTS[:2]
                else:
                    return self.search_wool(query.brand, query.name)

        scraper = CustomQueryScraper()
        scraper.set_search_results([SAMPLE_WOOL_OBJECTS[0]])

        # Query without search terms should use default behavior
        query_basic = WoolSearchQuery(brand="DMC", name="Natura XL")
        results_basic = scraper.search_wool_with_query(query_basic)
        assert len(results_basic) == 1

        # Query with search terms should use custom behavior
        query_with_terms = WoolSearchQuery(
            brand="DMC", name="Natura XL", search_terms=["cotton"]
        )
        results_with_terms = scraper.search_wool_with_query(query_with_terms)
        assert len(results_with_terms) == 2

    @patch("requests.get")
    def test_validate_connection_success(self, mock_get):
        """Test validate_connection with successful response."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response

        scraper = ConcreteTestScraper(base_url="https://test.com")

        assert scraper.validate_connection() is True
        mock_get.assert_called_once_with("https://test.com", timeout=10)

    @patch("requests.get")
    def test_validate_connection_failure(self, mock_get):
        """Test validate_connection with failed response."""
        mock_response = Mock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response

        scraper = ConcreteTestScraper(base_url="https://test.com")

        assert scraper.validate_connection() is False

    @patch("requests.get")
    def test_validate_connection_exception(self, mock_get):
        """Test validate_connection with network exception."""
        mock_get.side_effect = Exception("Network error")

        scraper = ConcreteTestScraper(base_url="https://test.com")

        assert scraper.validate_connection() is False

    def test_get_supported_features_default(self):
        """Test get_supported_features default implementation."""
        scraper = ConcreteTestScraper()
        features = scraper.get_supported_features()

        expected_features = ["basic_search", "price_extraction", "availability_check"]
        assert features == expected_features

    def test_get_supported_features_custom(self):
        """Test that concrete scrapers can override get_supported_features."""

        class AdvancedScraper(ConcreteTestScraper):
            def get_supported_features(self) -> list[str]:
                return [
                    "basic_search",
                    "advanced_search",
                    "price_extraction",
                    "availability_check",
                    "composition_extraction",
                ]

        scraper = AdvancedScraper()
        features = scraper.get_supported_features()

        assert "advanced_search" in features
        assert "composition_extraction" in features
        assert len(features) == 5

    def test_str_representation(self):
        """Test __str__ method."""
        scraper = ConcreteTestScraper(site_name="TestSite")
        str_repr = str(scraper)

        assert str_repr == "ConcreteTestScraper(TestSite)"

    def test_repr_representation(self):
        """Test __repr__ method."""
        scraper = ConcreteTestScraper(site_name="TestSite", base_url="https://test.com")
        repr_str = repr(scraper)

        expected = "ConcreteTestScraper(site='TestSite', url='https://test.com')"
        assert repr_str == expected

    def test_abstract_methods_must_be_implemented(self):
        """Test that all abstract methods must be implemented."""

        class IncompleteScraperMissingGetSiteName(AbstractScraper):
            def get_base_url(self) -> str:
                return "https://test.com"

            def search_wool(self, brand: str, name: str) -> list[WoolData]:
                return []

        class IncompleteScraperMissingGetBaseUrl(AbstractScraper):
            def get_site_name(self) -> str:
                return "TestSite"

            def search_wool(self, brand: str, name: str) -> list[WoolData]:
                return []

        class IncompleteScraperMissingSearchWool(AbstractScraper):
            def get_site_name(self) -> str:
                return "TestSite"

            def get_base_url(self) -> str:
                return "https://test.com"

        # All incomplete implementations should raise TypeError
        with pytest.raises(TypeError):
            IncompleteScraperMissingGetSiteName()

        with pytest.raises(TypeError):
            IncompleteScraperMissingGetBaseUrl()

        with pytest.raises(TypeError):
            IncompleteScraperMissingSearchWool()

    def test_method_signatures_and_return_types(self):
        """Test that abstract methods have correct signatures and return types."""
        scraper = ConcreteTestScraper()

        # Test get_site_name return type
        site_name = scraper.get_site_name()
        assert isinstance(site_name, str)

        # Test get_base_url return type
        base_url = scraper.get_base_url()
        assert isinstance(base_url, str)

        # Test search_wool return type
        results = scraper.search_wool("DMC", "Natura XL")
        assert isinstance(results, list)

        # Test search_wool_with_query return type
        query = WoolSearchQuery(brand="DMC", name="Natura XL")
        query_results = scraper.search_wool_with_query(query)
        assert isinstance(query_results, list)

        # Test validate_connection return type
        with patch("requests.get") as mock_get:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_get.return_value = mock_response

            connection_valid = scraper.validate_connection()
            assert isinstance(connection_valid, bool)

        # Test get_supported_features return type
        features = scraper.get_supported_features()
        assert isinstance(features, list)
        assert all(isinstance(feature, str) for feature in features)

    def test_inheritance_hierarchy(self):
        """Test that concrete scraper properly inherits from AbstractScraper."""
        scraper = ConcreteTestScraper()

        assert isinstance(scraper, AbstractScraper)
        assert issubclass(ConcreteTestScraper, AbstractScraper)

    def test_multiple_concrete_implementations(self):
        """Test that multiple concrete implementations can coexist."""

        class Scraper1(AbstractScraper):
            def get_site_name(self) -> str:
                return "Site1"

            def get_base_url(self) -> str:
                return "https://site1.com"

            def search_wool(self, brand: str, name: str) -> list[WoolData]:
                return [SAMPLE_WOOL_OBJECTS[0]]

        class Scraper2(AbstractScraper):
            def get_site_name(self) -> str:
                return "Site2"

            def get_base_url(self) -> str:
                return "https://site2.com"

            def search_wool(self, brand: str, name: str) -> list[WoolData]:
                return [SAMPLE_WOOL_OBJECTS[1]]

        scraper1 = Scraper1()
        scraper2 = Scraper2()

        assert scraper1.get_site_name() == "Site1"
        assert scraper2.get_site_name() == "Site2"

        results1 = scraper1.search_wool("DMC", "Natura XL")
        results2 = scraper2.search_wool("DMC", "Natura XL")

        assert len(results1) == 1
        assert len(results2) == 1
        assert results1[0] != results2[0]
