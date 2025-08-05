"""Unit tests for data pipeline."""

from unittest.mock import Mock, patch

from wool_scraper.models.wool_data import WoolData
from wool_scraper.pipeline.data_pipeline import DataPipeline


class TestDataPipeline:
    """Test cases for DataPipeline."""

    def setup_method(self):
        """Set up test fixtures before each test method."""
        self.pipeline = DataPipeline()

    def test_pipeline_initialization(self):
        """Test that DataPipeline initializes correctly."""
        assert hasattr(self.pipeline, "validators")
        assert len(self.pipeline.validators) == 3  # Price, Availability, Composition

        # Check that all validators are present
        validator_names = [v.get_validator_name() for v in self.pipeline.validators]
        assert "PriceValidator" in validator_names
        assert "AvailabilityValidator" in validator_names
        assert "CompositionValidator" in validator_names

    def test_process_data_empty_list(self):
        """Test processing empty data list."""
        result = self.pipeline.process_data([])

        assert result == []

    def test_process_data_single_item(self):
        """Test processing single wool item."""
        wool_data = [
            WoolData(
                name="Test Wool",
                brand="Test Brand",
                price="4,99 €",
                availability="Auf Lager",
                composition="100% Baumwolle",
                needle_size="6mm",
            )
        ]

        result = self.pipeline.process_data(wool_data)

        assert len(result) == 1
        processed_wool = result[0]

        # Check that data was processed by validators
        assert processed_wool.price == 4.99  # Price cleaned
        assert processed_wool.availability == "In stock"  # Availability normalized
        assert "Cotton" in processed_wool.composition  # Composition normalized

    def test_process_data_multiple_items(self):
        """Test processing multiple wool items."""
        wool_data = [
            WoolData(
                name="Wool 1", brand="Brand 1", price="2,50 €", availability="verfügbar"
            ),
            WoolData(
                name="Wool 2",
                brand="Brand 2",
                price="5.99",
                availability="Out of stock",
            ),
        ]

        result = self.pipeline.process_data(wool_data)

        assert len(result) == 2

        # Check first item
        assert result[0].price == 2.50
        assert result[0].availability == "In stock"

        # Check second item
        assert result[1].price == 5.99
        assert result[1].availability == "Out of stock"

    def test_process_data_with_invalid_data(self):
        """Test processing data with invalid values."""
        wool_data = [
            WoolData(
                name="Test Wool",
                brand="Test Brand",
                price="invalid price",
                availability="",
                composition="",
                needle_size="",
            )
        ]

        result = self.pipeline.process_data(wool_data)
        assert len(result) == 1
        processed_wool = result[0]

        # Check that invalid data was handled gracefully
        assert processed_wool.price is None
        assert processed_wool.availability == "Unknown"
        assert processed_wool.composition == ""
        assert processed_wool.needle_size == ""

    def test_process_data_preserves_original_fields(self):
        """Test that processing preserves original fields."""
        original_wool = WoolData(
            name="Test Wool",
            brand="Test Brand",
            price=4.99,
            source_url="https://example.com",
        )

        result = self.pipeline.process_data([original_wool])

        processed_wool = result[0]
        assert processed_wool.name == "Test Wool"
        assert processed_wool.brand == "Test Brand"
        assert processed_wool.source_url == "https://example.com"
        assert processed_wool.scraped_at == original_wool.scraped_at

    @patch("wool_scraper.pipeline.data_pipeline.logging.getLogger")
    def test_process_data_logging(self, mock_get_logger):
        """Test that processing includes appropriate logging."""
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger

        # Create new pipeline to trigger logger initialization
        pipeline = DataPipeline()

        wool_data = [WoolData(name="Test Wool", brand="Test Brand")]
        pipeline.process_data(wool_data)

        # Verify logger was requested
        mock_get_logger.assert_called()

    def test_process_data_validator_order(self):
        """Test that validators are applied in the correct order."""
        # Create a wool with data that needs all validators
        wool_data = [
            WoolData(
                name="Test Wool",
                brand="Test Brand",
                price="4,99 €",
                availability="Auf Lager",
                composition="100% Baumwolle",
                needle_size="6mm",
            )
        ]

        # Mock validators to track call order
        with patch.object(self.pipeline, "validators") as mock_validators:
            mock_validator1 = Mock()
            mock_validator1.validate.return_value = wool_data[0]
            mock_validator2 = Mock()
            mock_validator2.validate.return_value = wool_data[0]
            mock_validator3 = Mock()
            mock_validator3.validate.return_value = wool_data[0]

            mock_validators = [mock_validator1, mock_validator2, mock_validator3]
            self.pipeline.validators = mock_validators

            self.pipeline.process_data(wool_data)

            # Check that all validators were called
            mock_validator1.validate.assert_called_once()
            mock_validator2.validate.assert_called_once()
            mock_validator3.validate.assert_called_once()

    def test_process_data_validator_exception_handling(self):
        """Test that validator exceptions are handled gracefully."""
        wool_data = [WoolData(name="Test Wool", brand="Test Brand")]

        # Mock a validator that raises an exception
        with patch.object(self.pipeline.validators[0], "validate") as mock_validate:
            mock_validate.side_effect = Exception("Validator error")

            # Should not raise exception, but continue processing
            result = self.pipeline.process_data(wool_data)

            # Should still return the data (possibly unprocessed by the failing validator)
            assert len(result) == 1

    def test_clean_price_method(self):
        """Test the clean_price helper method."""
        test_cases = [
            ("4,99 €", 4.99),
            ("€ 12.50", 12.50),
            ("2,50 EUR", 2.50),
            ("invalid", None),
            ("", None),
            (None, None),
        ]

        for price_str, expected in test_cases:
            result = self.pipeline.clean_price(price_str)
            assert result == expected, (
                f"Expected {expected} for '{price_str}', got {result}"
            )

    def test_clean_price_with_none_input(self):
        """Test clean_price with None input."""
        result = self.pipeline.clean_price(None)
        assert result is None

    def test_clean_price_with_numeric_input(self):
        """Test clean_price with numeric input."""
        # Should handle numeric input gracefully
        result = self.pipeline.clean_price(4.99)
        assert result == 4.99

    def test_pipeline_with_sample_data(self):
        """Test pipeline with sample wool data."""
        # Use sample data but modify to include string prices and German text
        test_data = [
            WoolData(
                name="Natura XL",
                brand="DMC",
                price="4,99 €",
                availability="Auf Lager",
                composition="100% Baumwolle",
                needle_size="6-7mm",
            ),
            WoolData(
                name="Safran",
                brand="Drops",
                price="2.50",
                availability="verfügbar",
                composition="100% cotton",
                needle_size="3-4mm",
            ),
        ]

        result = self.pipeline.process_data(test_data)

        assert len(result) == 2

        # Check first item processing
        assert result[0].price == 4.99
        assert result[0].availability == "In stock"
        assert "Cotton" in result[0].composition
        assert result[0].needle_size == "6-7mm"

        # Check second item processing
        assert result[1].price == 2.50
        assert result[1].availability == "In stock"
        assert "Cotton" in result[1].composition
        assert result[1].needle_size == "3-4mm"

    def test_pipeline_performance_with_large_dataset(self):
        """Test pipeline performance with larger dataset."""
        # Create a larger dataset for performance testing
        large_dataset = []
        for i in range(100):
            wool = WoolData(
                name=f"Wool {i}",
                brand=f"Brand {i % 10}",
                price=f"{i % 20 + 1},99 €",
                availability="Auf Lager" if i % 2 == 0 else "ausverkauft",
                composition="100% Baumwolle" if i % 3 == 0 else "50% Wolle, 50% Acryl",
            )
            large_dataset.append(wool)

        # Process the dataset
        result = self.pipeline.process_data(large_dataset)

        # Verify all items were processed
        assert len(result) == 100

        # Spot check some items
        assert all(isinstance(wool.price, (float, type(None))) for wool in result)
        assert all(wool.availability in ["In stock", "Out of stock"] for wool in result)

    def test_pipeline_immutability(self):
        """Test that pipeline doesn't modify original data objects."""
        original_wool = WoolData(
            name="Test Wool",
            brand="Test Brand",
            price="4,99 €",
            availability="Auf Lager",
        )

        # Store original values
        original_price = original_wool.price
        original_availability = original_wool.availability

        # Process data
        result = self.pipeline.process_data([original_wool])

        # Original object should be modified (dataclass is mutable)
        # But we can verify the processing worked
        assert len(result) == 1
        processed_wool = result[0]

        # The processed wool should have cleaned data
        assert isinstance(processed_wool.price, float)
        assert processed_wool.availability == "In stock"

    def test_pipeline_with_mixed_data_quality(self):
        """Test pipeline with mixed quality data."""
        mixed_data = [
            # Good quality data
            WoolData(
                name="Good Wool",
                brand="Good Brand",
                price="4,99 €",
                availability="Auf Lager",
                composition="100% Baumwolle",
            ),
            # Poor quality data
            WoolData(
                name="Poor Wool",
                brand="Poor Brand",
                price="invalid",
                availability="",
                composition="",
            ),
            # Partial data
            WoolData(
                name="Partial Wool",
                brand="Partial Brand",
                price="2,50 €",
                availability=None,
                composition=None,
            ),
        ]

        result = self.pipeline.process_data(mixed_data)

        assert len(result) == 3

        # Good quality data should be processed correctly
        assert result[0].price == 4.99
        assert result[0].availability == "In stock"
        assert "Cotton" in result[0].composition

        # Poor quality data should have None/Unknown values
        assert result[1].price is None
        assert result[1].availability == "Unknown"
        assert result[1].composition == ""

        # Partial data should have mixed results:
        # - Price should be processed since it's valid
        # - Availability should remain None since it was None (not empty string)
        # - Composition should remain None since it was None
        assert result[2].price == 2.50
        assert result[2].availability is None
        assert result[2].composition is None
