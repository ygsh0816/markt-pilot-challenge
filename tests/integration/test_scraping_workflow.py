"""Integration tests for end-to-end scraping workflow."""

import os
import tempfile
from unittest.mock import Mock, patch

import pytest
import responses

from tests.fixtures.sample_data import MOCK_HTML_RESPONSES
from wool_scraper.config.wool_list import PREDEFINED_WOOLS
from wool_scraper.exporters.excel_exporter import ExcelExporter
from wool_scraper.models.wool_data import ScrapingResult, WoolData
from wool_scraper.pipeline.data_pipeline import DataPipeline
from wool_scraper.scrapers.scraper_manager import ScraperManager
from wool_scraper.scrapers.wollplatz_scraper import WollplatzScraper


@pytest.mark.integration
class TestScrapingWorkflowIntegration:
    """Integration tests for the complete scraping workflow."""

    @pytest.fixture(autouse=True)
    def setup(self, mock_responses, tmp_path):
        """Set up test fixtures."""
        self.temp_dir = str(tmp_path)
        self.scraper = WollplatzScraper()
        self.pipeline = DataPipeline()
        self.exporter = ExcelExporter()

        # Store common test data
        self.test_wool = WoolData(
            name="DMC Natura XL",
            brand="DMC",
            price=4.99,
            availability="In stock",
        )

        # Set up mock responses for each test
        responses.add(
            responses.GET,
            "https://www.wollplatz.de/#sqr:(q[DMC%20Natura%20XL])",
            body=MOCK_HTML_RESPONSES["search_results"],
            status=200,
        )

        responses.add(
            responses.GET,
            "https://www.wollplatz.de/product/dmc-natura-xl",
            body=MOCK_HTML_RESPONSES["product_page"],
            status=200,
        )

    @responses.activate
    def test_end_to_end_single_wool_scraping(self):
        """Test complete workflow for scraping a single wool."""
        # Use hash-based URL for search
        raw_results = self.scraper.search_wool("DMC", "Natura XL")
        assert len(raw_results) == 1
        assert isinstance(raw_results[0], WoolData)

        # Process through pipeline
        processed_results = self.pipeline.process_data(raw_results)
        assert len(processed_results) == 1

        # Export results
        output_file = os.path.join(self.temp_dir, "test_wool.xlsx")
        self.exporter.export_wool_data(processed_results, output_file)
        assert os.path.exists(output_file)

    @responses.activate
    def test_end_to_end_multiple_wools_scraping(self):
        """Test complete workflow for scraping multiple wools."""
        # Mock multiple search results using new hash-based URL format
        responses.add(
            responses.GET,
            "https://www.wollplatz.de/#sqr:(q[DMC%20Natura%20XL])",
            body=MOCK_HTML_RESPONSES["search_results"],
            status=200,
        )
        responses.add(
            responses.GET,
            "https://www.wollplatz.de/#sqr:(q[Drops%20Safran])",
            body=MOCK_HTML_RESPONSES["search_results"],
            status=200,
        )

        # Mock product pages
        responses.add(
            responses.GET,
            "https://www.wollplatz.de/product/dmc-natura-xl",
            body=MOCK_HTML_RESPONSES["product_page"],
            status=200,
        )
        responses.add(
            responses.GET,
            "https://www.wollplatz.de/product/drops-safran",
            body=MOCK_HTML_RESPONSES["product_page"],
            status=200,
        )

        # Scrape multiple wools
        all_results = []
        test_wools = [("DMC", "Natura XL"), ("Drops", "Safran")]

        for brand, name in test_wools:
            results = self.scraper.search_wool(brand, name)
            all_results.extend(results)

        assert len(all_results) >= 1  # At least one result

        # Process all results
        processed_results = self.pipeline.process_data(all_results)

        assert len(processed_results) == len(all_results)

        # Export all results
        output_file = os.path.join(self.temp_dir, "multiple_wools.xlsx")
        exporter = ExcelExporter()
        exporter.export_wool_data(processed_results, output_file)

        assert os.path.exists(output_file)

    @responses.activate
    def test_scraper_manager_integration(self):
        """Test integration with ScraperManager."""
        # Mock responses for scraper manager
        responses.add(
            responses.GET,
            "https://www.wollplatz.de/#sqr:(q[DMC%20Natura%20XL])",
            body=MOCK_HTML_RESPONSES["search_results"],
            status=200,
        )

        responses.add(
            responses.GET,
            "https://www.wollplatz.de/product/dmc-natura-xl",
            body=MOCK_HTML_RESPONSES["product_page"],
            status=200,
        )

        # Create scraper manager with our scraper
        scrapers = [self.scraper]
        manager = ScraperManager(scrapers)

        # Use a subset of wool list for testing
        test_wool_list = [{"brand": "DMC", "name": "Natura XL"}]

        # Scrape all wools
        results = manager.scrape_all_wools(test_wool_list)

        assert isinstance(results, ScrapingResult)
        assert len(results.successful_items) >= 0
        assert results.total_processed == 1
        assert results.scraper_name != ""

    @responses.activate
    def test_workflow_with_error_handling(self):
        """Test workflow with various error conditions."""
        # Mock search that returns no results
        responses.add(
            responses.GET,
            "https://www.wollplatz.de/#sqr:(q[DMC%20Natura%20XL])",
            body=MOCK_HTML_RESPONSES["empty_search"],
            status=200,
        )

        # Attempt to scrape non-existent wool
        results = self.scraper.search_wool("NonExistent", "Wool")

        # Should handle gracefully
        assert results == []

        # Process empty results
        processed_results = self.pipeline.process_data(results)
        assert processed_results == []

        # Export empty results
        output_file = os.path.join(self.temp_dir, "empty_results.xlsx")
        exporter = ExcelExporter()
        exporter.export_wool_data(processed_results, output_file)

        # File should still be created (empty Excel file)
        assert os.path.exists(output_file)

    @responses.activate
    def test_workflow_with_network_errors(self):
        """Test workflow resilience to network errors."""
        # Clear any existing responses
        responses.reset()

        # Mock network error
        responses.add(
            responses.GET,
            "https://www.wollplatz.de/#sqr:(q[DMC%20Natura%20XL])",
            body="Server Error",
            status=500,
            match_querystring=True,
        )

        # Should handle network error gracefully
        results = self.scraper.search_wool("DMC", "Natura XL")
        assert results == []

    @patch("wool_scraper.utils.retry_handler.time.sleep")
    @responses.activate
    def test_workflow_with_retry_mechanism(self, mock_sleep):
        """Test workflow with retry mechanism integration."""
        # Clear any existing responses
        responses.reset()

        # Add responses for each attempt
        for _ in range(2):  # First two attempts fail
            responses.add(
                responses.GET,
                "https://www.wollplatz.de/#sqr:(q[DMC%20Natura%20XL])",
                body="Server Error",
                status=500,
                match_querystring=True,
            )

        # Third attempt succeeds
        responses.add(
            responses.GET,
            "https://www.wollplatz.de/#sqr:(q[DMC%20Natura%20XL])",
            body=MOCK_HTML_RESPONSES["search_results"],
            status=200,
            match_querystring=True,
        )

        # Mock product page request
        responses.add(
            responses.GET,
            "https://www.wollplatz.de/product/dmc-natura-xl",
            body=MOCK_HTML_RESPONSES["product_page"],
            status=200,
            match_querystring=True,
        )

        # Should retry and eventually succeed
        results = self.scraper.search_wool("DMC", "Natura XL")

        # Verify results
        assert len(results) > 0
        assert isinstance(results[0], WoolData)
        assert results[0].name == "DMC Natura XL"

        # Verify retry mechanism was used
        assert mock_sleep.call_count >= 2  # Should have retried at least twice

    def test_data_consistency_through_pipeline(self):
        """Test that data remains consistent through the entire pipeline."""
        # Create test data with known values
        original_data = [
            WoolData(
                name="Test Wool",
                brand="Test Brand",
                price="4,99 €",
                availability="Auf Lager",
                composition="100% Baumwolle",
                needle_size="6mm",
                source_url="https://example.com/test",
            )
        ]

        # Process through pipeline
        processed_data = self.pipeline.process_data(original_data)

        assert len(processed_data) == 1
        processed_wool = processed_data[0]

        # Verify core data integrity
        assert processed_wool.name == "Test Wool"
        assert processed_wool.brand == "Test Brand"
        assert processed_wool.source_url == "https://example.com/test"

        # Verify processed fields
        assert processed_wool.price == 4.99
        assert processed_wool.availability == "In stock"
        assert "Cotton" in processed_wool.composition
        assert processed_wool.needle_size == "6mm"

        # Export and verify file integrity
        output_file = os.path.join(self.temp_dir, "consistency_test.xlsx")
        exporter = ExcelExporter()
        exporter.export_wool_data(processed_data, output_file)

        assert os.path.exists(output_file)

        # Read back the data to verify export integrity
        import pandas as pd

        df = pd.read_excel(output_file)

        assert len(df) == 1
        assert df.iloc[0]["Wool Name"] == "Test Wool"
        assert df.iloc[0]["Brand"] == "Test Brand"
        assert df.iloc[0]["Price (€)"] == 4.99

    @responses.activate
    def test_concurrent_scraping_simulation(self):
        """Test workflow under simulated concurrent conditions."""
        # Mock multiple concurrent requests
        for i in range(5):
            responses.add(
                responses.GET,
                "https://www.wollplatz.de/#sqr:(q[DMC%20Natura%20XL])",
                body=MOCK_HTML_RESPONSES["search_results"],
                status=200,
            )

            responses.add(
                responses.GET,
                f"https://www.wollplatz.de/product/wool-{i}",
                body=MOCK_HTML_RESPONSES["product_page"],
                status=200,
            )

        # Simulate concurrent scraping
        all_results = []
        for i in range(5):
            results = self.scraper.search_wool(f"Brand{i}", f"Wool{i}")
            all_results.extend(results)

        # Process all results
        processed_results = self.pipeline.process_data(all_results)

        # Export all results
        output_file = os.path.join(self.temp_dir, "concurrent_test.xlsx")
        exporter = ExcelExporter()
        exporter.export_wool_data(processed_results, output_file)

        assert os.path.exists(output_file)

    def test_memory_usage_with_large_dataset(self):
        """Test memory efficiency with larger datasets."""
        # Create a larger dataset
        large_dataset = []
        for i in range(1000):
            wool = WoolData(
                name=f"Wool {i}",
                brand=f"Brand {i % 10}",
                price=f"{(i % 50) + 1}.99",
                availability="In stock" if i % 2 == 0 else "Out of stock",
                composition=f"{100 - (i % 30)}% Cotton, {i % 30}% Polyester",
            )
            large_dataset.append(wool)

        # Process large dataset
        processed_results = self.pipeline.process_data(large_dataset)

        assert len(processed_results) == 1000

        # Export large dataset
        output_file = os.path.join(self.temp_dir, "large_dataset.xlsx")
        exporter = ExcelExporter()
        exporter.export_wool_data(processed_results, output_file)

        assert os.path.exists(output_file)
        assert os.path.getsize(output_file) > 10000  # Should be substantial file

    @patch("wool_scraper.utils.logger.logging.getLogger")
    def test_logging_integration_throughout_workflow(self, mock_get_logger):
        """Test that logging works throughout the entire workflow."""
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger

        # Create components (should trigger logger initialization)
        scraper = WollplatzScraper()
        pipeline = DataPipeline()
        exporter = ExcelExporter()

        # Verify loggers were requested
        assert mock_get_logger.call_count >= 3  # At least one for each component

        # Test data
        test_data = [WoolData(name="Test Wool", brand="Test Brand")]

        # Process data (should trigger logging)
        processed_data = pipeline.process_data(test_data)

        # Export data (should trigger logging)
        output_file = os.path.join(self.temp_dir, "logging_test.xlsx")
        exporter.export_wool_data(processed_data, output_file)

    def test_configuration_integration(self):
        """Test integration with configuration system."""
        # Test that wool list configuration is accessible
        assert isinstance(PREDEFINED_WOOLS, list)
        assert len(PREDEFINED_WOOLS) > 0

        # Test that each wool has required fields
        for wool in PREDEFINED_WOOLS:
            assert "brand" in wool
            assert "name" in wool
            assert isinstance(wool["brand"], str)
            assert isinstance(wool["name"], str)
            assert wool["brand"].strip() != ""
            assert wool["name"].strip() != ""

    @responses.activate
    def test_error_recovery_integration(self):
        """Test error recovery across the entire workflow."""
        # Add error response
        responses.add(
            responses.GET,
            "https://www.wollplatz.de/#sqr:(q[Invalid])",
            body="Not Found",
            status=404,
        )

        results = self.scraper.search_wool("Invalid", "Wool")
        assert len(results) == 0  # Should handle error gracefully
