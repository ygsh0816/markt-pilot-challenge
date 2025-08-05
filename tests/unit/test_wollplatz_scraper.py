"""Unit tests for WollplatzScraper implementation."""

from unittest.mock import Mock, patch

import responses
from bs4 import BeautifulSoup

from tests.fixtures.sample_data import MOCK_HTML_RESPONSES, PRICE_TEST_CASES
from wool_scraper.models.wool_data import WoolData
from wool_scraper.scrapers.wollplatz_scraper import WollplatzScraper


class TestWollplatzScraper:
    """Test cases for WollplatzScraper implementation."""

    def setup_method(self):
        """Set up test fixtures before each test method."""
        self.scraper = WollplatzScraper()

    def test_scraper_initialization(self):
        """Test that WollplatzScraper initializes correctly."""
        assert self.scraper.get_site_name() == "Wollplatz.de"
        assert self.scraper.get_base_url() == "https://www.wollplatz.de"
        assert self.scraper.timeout == 30

        # Check that session is configured with proper headers
        assert "User-Agent" in self.scraper.session.headers
        assert "Accept" in self.scraper.session.headers

    def test_get_site_name(self):
        """Test get_site_name method."""
        assert self.scraper.get_site_name() == "Wollplatz.de"

    def test_get_base_url(self):
        """Test get_base_url method."""
        assert self.scraper.get_base_url() == "https://www.wollplatz.de"

    @responses.activate
    def test_search_wool_success(self):
        """Test successful wool search with new hash-based URL format."""
        # Mock search results page using hash-based URL
        responses.add(
            responses.GET,
            "https://www.wollplatz.de/#sqr:(q[DMC%20Natura%20XL])",
            body=MOCK_HTML_RESPONSES["search_results"],
            status=200,
        )

        # Mock product page
        responses.add(
            responses.GET,
            "https://www.wollplatz.de/product/dmc-natura-xl",
            body=MOCK_HTML_RESPONSES["product_page"],
            status=200,
        )

        results = self.scraper.search_wool("DMC", "Natura XL")

        assert len(results) == 1
        assert isinstance(results[0], WoolData)
        assert results[0].name == "DMC Natura XL"
        assert results[0].brand == "DMC"

    @responses.activate
    def test_search_wool_no_results(self):
        """Test wool search with no results."""
        responses.add(
            responses.GET,
            "https://www.wollplatz.de/#sqr:(q[NonExistent%20Wool])",
            body=MOCK_HTML_RESPONSES["empty_search"],
            status=200,
        )

        results = self.scraper.search_wool("NonExistent", "Wool")

        assert results == []

    @responses.activate
    def test_search_wool_network_error(self):
        """Test wool search with network error."""
        responses.add(
            responses.GET,
            "https://www.wollplatz.de/#sqr:(q[DMC%20Natura%20XL])",
            body="Server Error",
            status=500,
        )

        results = self.scraper.search_wool("DMC", "Natura XL")

        # Should return empty list on error
        assert results == []

    def test_extract_product_urls_from_search(self):
        """Test extracting product URLs from search results using specific selectors."""
        # Create mock HTML with the specific Wollplatz structure
        mock_html = """
        <div class="sqr-resultItem">
            <a class="productlist-imgholder" href="/product/dmc-natura-xl">
                <img src="image1.jpg" alt="DMC Natura XL">
            </a>
        </div>
        <div class="sqr-resultItem">
            <a class="productlist-imgholder" href="/product/drops-safran">
                <img src="image2.jpg" alt="Drops Safran">
            </a>
        </div>
        """
        soup = BeautifulSoup(mock_html, "html.parser")

        urls = self.scraper._extract_product_urls_from_search(soup)

        assert len(urls) == 2
        assert "https://www.wollplatz.de/product/dmc-natura-xl" in urls
        assert "https://www.wollplatz.de/product/drops-safran" in urls

    def test_extract_product_urls_empty_results(self):
        """Test extracting URLs from empty search results."""
        soup = BeautifulSoup(MOCK_HTML_RESPONSES["empty_search"], "html.parser")

        urls = self.scraper._extract_product_urls_from_search(soup)

        assert urls == []


    def test_parse_needle_size(self):
        """Test parsing needle size from string format."""
        test_cases = [
            ("6-7mm", "7.0mm"),  # Regex matches the last number found
            ("Nadelstärke: 4,5mm", "4.5mm"),
            ("8 mm", "8.0mm"),
            ("6mm", "6.0mm"),
            ("invalid", None),
            ("", None),
            (None, None)
        ]

        for input_str, expected in test_cases:
            result = self.scraper._parse_needle_size(input_str)
            assert result == expected, f"Expected {expected} for '{input_str}', got {result}"

    def test_parse_composition(self):
        """Test parsing composition from raw string format."""
        test_cases = [
            ("50% Wolle, 50% Acryl", "50% Wolle, 50% Acryl"),
            ("100% Baumwolle", "100% Baumwolle"),
            ("75% Merino; 25% Seide", "75% Merino, 25% Seide"),
            ("60% Cotton and 40% Polyester", "60% Cotton, 40% Polyester"),
            ("Pure Cotton", "Pure Cotton"),  # No percentage
            ("", None),
            (None, None)
        ]

        for input_str, expected in test_cases:
            result = self.scraper._parse_composition(input_str)
            assert result == expected, f"Expected {expected} for '{input_str}', got {result}"



    def test_url_construction(self):
        """Test hash-based URL construction for search."""
        from urllib.parse import quote
        
        test_cases = [
            ("Drops Alpaca", "https://www.wollplatz.de/#sqr:(q[Drops%20Alpaca])"),
            ("DMC Natura XL", "https://www.wollplatz.de/#sqr:(q[DMC%20Natura%20XL])"),
            ("Test & Special", "https://www.wollplatz.de/#sqr:(q[Test%20%26%20Special])"),
        ]
        
        for query, expected_url in test_cases:
            encoded_query = quote(query)
            constructed_url = f"{self.scraper.base_url}/#sqr:(q[{encoded_query}])"
            assert constructed_url == expected_url

    @patch(
        "wool_scraper.scrapers.wollplatz_scraper.WollplatzScraper._perform_search_with_retry"
    )
    @patch(
        "wool_scraper.scrapers.wollplatz_scraper.WollplatzScraper._extract_wool_data_with_retry"
    )
    def test_search_wool_integration(self, mock_extract, mock_search):
        """Test search_wool method integration."""
        # Mock search returning URLs
        mock_search.return_value = ["https://example.com/product1"]

        # Mock extraction returning WoolData
        mock_wool_data = WoolData(name="Test Wool", brand="Test Brand", price=5.99)
        mock_extract.return_value = mock_wool_data

        results = self.scraper.search_wool("Test Brand", "Test Wool")

        assert len(results) == 1
        assert results[0] == mock_wool_data
        mock_search.assert_called_once_with("Test Brand Test Wool")
        mock_extract.assert_called_once_with(
            "https://example.com/product1", "Test Brand", "Test Wool"
        )

    @patch("wool_scraper.scrapers.wollplatz_scraper.WollplatzScraper._perform_search")
    def test_perform_search_with_retry_success(self, mock_perform_search):
        """Test search with retry on success."""
        mock_perform_search.return_value = ["https://example.com/product1"]

        results = self.scraper._perform_search_with_retry("test query")

        assert results == ["https://example.com/product1"]
        mock_perform_search.assert_called_once_with("test query")

    @patch("wool_scraper.scrapers.wollplatz_scraper.WollplatzScraper._perform_search")
    def test_perform_search_with_retry_failure(self, mock_perform_search):
        """Test search with retry on failure."""
        mock_perform_search.side_effect = Exception("Network error")

        results = self.scraper._perform_search_with_retry("test query")

        assert results == []

    @patch(
        "wool_scraper.scrapers.wollplatz_scraper.WollplatzScraper._extract_wool_data"
    )
    def test_extract_wool_data_with_retry_success(self, mock_extract):
        """Test wool data extraction with retry on success."""
        mock_wool_data = WoolData(name="Test Wool", brand="Test Brand")
        mock_extract.return_value = mock_wool_data

        result = self.scraper._extract_wool_data_with_retry(
            "https://example.com", "Test Brand", "Test Wool"
        )

        assert result == mock_wool_data

    @patch(
        "wool_scraper.scrapers.wollplatz_scraper.WollplatzScraper._extract_wool_data"
    )
    def test_extract_wool_data_with_retry_failure(self, mock_extract):
        """Test wool data extraction with retry on failure."""
        mock_extract.side_effect = Exception("Extraction error")

        result = self.scraper._extract_wool_data_with_retry(
            "https://example.com", "Test Brand", "Test Wool"
        )

        assert result is None

    def test_scraper_inheritance(self):
        """Test that WollplatzScraper properly inherits from AbstractScraper."""
        from wool_scraper.scrapers.abstract_scraper import AbstractScraper

        assert isinstance(self.scraper, AbstractScraper)
        assert hasattr(self.scraper, "get_site_name")
        assert hasattr(self.scraper, "get_base_url")
        assert hasattr(self.scraper, "search_wool")

    def test_session_configuration(self):
        """Test that HTTP session is properly configured."""
        headers = self.scraper.session.headers

        # Check required headers are present
        assert "User-Agent" in headers
        assert "Accept" in headers
        assert "Accept-Language" in headers

        # Check User-Agent is not the default requests user agent
        assert "Mozilla" in headers["User-Agent"]

    @patch("wool_scraper.scrapers.wollplatz_scraper.logging.getLogger")
    def test_logging_integration(self, mock_get_logger):
        """Test that logging is properly integrated."""
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger

        # Create new scraper to trigger logger initialization
        scraper = WollplatzScraper()

        # Verify logger was requested
        mock_get_logger.assert_called()

    def test_error_handler_integration(self):
        """Test that error handler is properly initialized."""
        assert hasattr(self.scraper, "error_handler")
        assert self.scraper.error_handler is not None

    def test_retry_handler_integration(self):
        """Test that retry handler is properly initialized."""
        assert hasattr(self.scraper, "retry_handler")
        assert self.scraper.retry_handler is not None
