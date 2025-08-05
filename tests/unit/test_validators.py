"""Unit tests for data validators."""

import pytest

from tests.fixtures.sample_data import (
    AVAILABILITY_TEST_CASES,
    COMPOSITION_TEST_CASES,
    NEEDLE_SIZE_TEST_CASES,
    PRICE_TEST_CASES,
)
from wool_scraper.models.wool_data import WoolData
from wool_scraper.pipeline.validators import (
    AvailabilityValidator,
    BaseValidator,
    CompositionValidator,
    PriceValidator,
)


class TestBaseValidator:
    """Test cases for BaseValidator abstract base class."""

    def test_cannot_instantiate_base_validator(self):
        """Test that BaseValidator cannot be instantiated directly."""
        with pytest.raises(TypeError):
            BaseValidator()

    def test_concrete_validator_must_implement_abstract_methods(self):
        """Test that concrete validators must implement abstract methods."""

        class IncompleteValidator(BaseValidator):
            def get_validator_name(self) -> str:
                return "IncompleteValidator"

            # Missing validate method

        with pytest.raises(TypeError):
            IncompleteValidator()


class TestPriceValidator:
    """Test cases for PriceValidator."""

    def setup_method(self):
        """Set up test fixtures before each test method."""
        self.validator = PriceValidator()

    def test_validator_initialization(self):
        """Test that PriceValidator initializes correctly."""
        assert self.validator.get_validator_name() == "PriceValidator"
        assert hasattr(self.validator, "price_patterns")
        assert len(self.validator.price_patterns) > 0

    def test_validate_with_float_price(self):
        """Test validation with float price."""
        wool = WoolData(name="Test Wool", brand="Test Brand", price=4.99)

        validated = self.validator.validate(wool)

        assert validated.price == 4.99
        assert isinstance(validated.price, float)

    def test_validate_with_string_price(self):
        """Test validation with string price."""
        wool = WoolData(name="Test Wool", brand="Test Brand", price="4,99 €")

        validated = self.validator.validate(wool)

        assert validated.price == 4.99

    def test_validate_with_none_price(self):
        """Test validation with None price."""
        wool = WoolData(name="Test Wool", brand="Test Brand", price=None)

        validated = self.validator.validate(wool)

        assert validated.price is None

    def test_validate_with_invalid_string_price(self):
        """Test validation with invalid string price."""
        wool = WoolData(name="Test Wool", brand="Test Brand", price="invalid")

        validated = self.validator.validate(wool)

        assert validated.price is None

    def test_clean_price_string_various_formats(self):
        """Test cleaning various price string formats."""
        for price_str, expected in PRICE_TEST_CASES:
            result = self.validator._clean_price_string(price_str)
            if expected is None:
                assert result is None, f"Expected None for '{price_str}', got {result}"
            else:
                assert result == expected, (
                    f"Expected {expected} for '{price_str}', got {result}"
                )

    def test_clean_price_string_german_formats(self):
        """Test cleaning German price formats."""
        test_cases = [
            ("4,99 €", 4.99),
            ("€ 12,50", 12.50),
            ("2,50 EUR", 2.50),
            ("EUR 15,99", 15.99),
            ("1.234,56 €", 1234.56),  # German thousands separator
        ]

        for price_str, expected in test_cases:
            result = self.validator._clean_price_string(price_str)
            assert result == expected, (
                f"Expected {expected} for '{price_str}', got {result}"
            )

    def test_validate_numeric_price(self):
        """Test numeric price validation."""
        # Valid prices
        assert self.validator._validate_numeric_price(4.99) == 4.99
        assert self.validator._validate_numeric_price(0.01) == 0.01
        assert self.validator._validate_numeric_price(999.99) == 999.99

        # Invalid prices
        assert self.validator._validate_numeric_price(-1.0) is None
        assert self.validator._validate_numeric_price(10000.0) is None

    def test_validate_numeric_price_rounding(self):
        """Test that prices are rounded to 2 decimal places."""
        assert self.validator._validate_numeric_price(4.999) == 5.0
        assert self.validator._validate_numeric_price(4.994) == 4.99

    def test_is_valid_price_format(self):
        """Test price format validation."""
        assert self.validator.is_valid_price_format("4,99 €") is True
        assert self.validator.is_valid_price_format("€ 12.50") is True
        assert self.validator.is_valid_price_format("invalid") is False
        assert self.validator.is_valid_price_format("") is False

    def test_extract_price_from_text(self):
        """Test extracting price from arbitrary text."""
        text = "This wool costs 4,99 € and is available now."
        price = self.validator.extract_price_from_text(text)
        assert price == 4.99


class TestAvailabilityValidator:
    """Test cases for AvailabilityValidator."""

    def setup_method(self):
        """Set up test fixtures before each test method."""
        self.validator = AvailabilityValidator()

    def test_validator_initialization(self):
        """Test that AvailabilityValidator initializes correctly."""
        assert self.validator.get_validator_name() == "AvailabilityValidator"
        assert hasattr(self.validator, "availability_mappings")
        assert len(self.validator.availability_mappings) > 0

    def test_validate_with_availability(self):
        """Test validation with availability status."""
        wool = WoolData(name="Test Wool", brand="Test Brand", availability="Auf Lager")

        validated = self.validator.validate(wool)

        assert validated.availability == "In stock"

    def test_validate_with_none_availability(self):
        """Test validation with None availability."""
        wool = WoolData(name="Test Wool", brand="Test Brand", availability=None)

        validated = self.validator.validate(wool)

        assert validated.availability is None

    def test_normalize_availability_various_formats(self):
        """Test normalizing various availability formats."""
        for input_status, expected in AVAILABILITY_TEST_CASES:
            result = self.validator._normalize_availability(input_status)
            assert result == expected, (
                f"Expected '{expected}' for '{input_status}', got '{result}'"
            )

    def test_normalize_availability_case_insensitive(self):
        """Test that availability normalization is case insensitive."""
        test_cases = [
            ("AUF LAGER", "In stock"),
            ("auf lager", "In stock"),
            ("Auf Lager", "In stock"),
            ("AUSVERKAUFT", "Out of stock"),
        ]

        for input_status, expected in test_cases:
            result = self.validator._normalize_availability(input_status)
            assert result == expected

    def test_normalize_availability_partial_matches(self):
        """Test partial matching for availability status."""
        test_cases = [
            ("Artikel ist auf Lager", "In stock"),
            ("Derzeit nicht verfügbar", "Out of stock"),
            ("Sofort lieferbar ab Lager", "In stock"),
        ]

        for input_status, expected in test_cases:
            result = self.validator._normalize_availability(input_status)
            assert result == expected

    def test_normalize_availability_unknown_status(self):
        """Test handling of unknown availability status."""
        result = self.validator._normalize_availability("Custom Status")
        assert result == "Custom Status"

        result = self.validator._normalize_availability("")
        assert result == "Unknown"

    def test_is_in_stock(self):
        """Test checking if item is in stock."""
        assert self.validator.is_in_stock("In stock") is True
        assert self.validator.is_in_stock("Limited stock") is True
        assert self.validator.is_in_stock("Out of stock") is False
        assert self.validator.is_in_stock("") is False

    def test_get_stock_status_category(self):
        """Test getting stock status category."""
        assert self.validator.get_stock_status_category("In stock") == "available"
        assert self.validator.get_stock_status_category("Out of stock") == "unavailable"
        assert self.validator.get_stock_status_category("Limited stock") == "limited"
        assert self.validator.get_stock_status_category("Pre-order") == "preorder"
        assert self.validator.get_stock_status_category("Unknown Status") == "unknown"
        assert self.validator.get_stock_status_category("") == "unknown"


class TestCompositionValidator:
    """Test cases for CompositionValidator."""

    def setup_method(self):
        """Set up test fixtures before each test method."""
        self.validator = CompositionValidator()

    def test_validator_initialization(self):
        """Test that CompositionValidator initializes correctly."""
        assert self.validator.get_validator_name() == "CompositionValidator"
        assert hasattr(self.validator, "composition_patterns")
        assert hasattr(self.validator, "needle_size_pattern")

    def test_validate_with_composition_and_needle_size(self):
        """Test validation with both composition and needle size."""
        wool = WoolData(
            name="Test Wool",
            brand="Test Brand",
            composition="100% Baumwolle",
            needle_size="6-7mm",
        )

        validated = self.validator.validate(wool)

        assert "Cotton" in validated.composition
        assert validated.needle_size == "6-7mm"

    def test_validate_with_none_values(self):
        """Test validation with None values."""
        wool = WoolData(
            name="Test Wool", brand="Test Brand", composition=None, needle_size=None
        )

        validated = self.validator.validate(wool)

        assert validated.composition is None
        assert validated.needle_size is None

    def test_normalize_composition_various_formats(self):
        """Test normalizing various composition formats."""
        for input_comp, expected in COMPOSITION_TEST_CASES:
            result = self.validator._normalize_composition(input_comp)
            if expected == "Unknown":
                assert result == "Unknown" or result is None
            else:
                assert expected in result, (
                    f"Expected '{expected}' in '{result}' for input '{input_comp}'"
                )

    def test_normalize_composition_with_percentages(self):
        """Test normalizing composition with percentages."""
        test_cases = [
            ("50% Baumwolle, 50% Polyester", "50% Cotton, 50% Polyester"),
            ("100% Wolle", "100% Wool"),
            ("75% Merino 25% Seide", "75% Merino Wool 25% Silk"),
        ]

        for input_comp, expected in test_cases:
            result = self.validator._normalize_composition(input_comp)
            # Check that key components are present
            if "Cotton" in expected:
                assert "Cotton" in result
            if "Wool" in expected:
                assert "Wool" in result

    def test_normalize_material_name(self):
        """Test normalizing individual material names."""
        test_cases = [
            ("baumwolle", "Cotton"),
            ("wolle", "Wool"),
            ("merino", "Merino Wool"),
            ("unknown material", "Unknown Material"),
        ]

        for input_material, expected in test_cases:
            result = self.validator._normalize_material_name(input_material)
            assert result == expected

    def test_normalize_needle_size_various_formats(self):
        """Test normalizing various needle size formats."""
        for input_size, expected in NEEDLE_SIZE_TEST_CASES:
            result = self.validator._normalize_needle_size(input_size)
            if expected == "Unknown":
                assert result == "Unknown" or result is None
            else:
                assert result == expected, (
                    f"Expected '{expected}' for '{input_size}', got '{result}'"
                )

    def test_normalize_needle_size_with_ranges(self):
        """Test normalizing needle size ranges."""
        test_cases = [
            ("6-7mm", "6-7mm"),
            ("3,5-4,5mm", "3.5-4.5mm"),
            ("5 mm", "5mm"),
        ]

        for input_size, expected in test_cases:
            result = self.validator._normalize_needle_size(input_size)
            assert result == expected

    def test_extract_material_percentages(self):
        """Test extracting material percentages from composition."""
        composition = "50% Cotton, 30% Wool, 20% Polyester"

        percentages = self.validator.extract_material_percentages(composition)

        assert len(percentages) == 3
        assert percentages.get("Cotton") == 50.0
        assert percentages.get("Wool") == 30.0
        assert percentages.get("Polyester") == 20.0

    def test_extract_material_percentages_empty(self):
        """Test extracting percentages from empty composition."""
        percentages = self.validator.extract_material_percentages("")
        assert percentages == {}

        percentages = self.validator.extract_material_percentages(None)
        assert percentages == {}

    def test_is_natural_fiber(self):
        """Test checking if composition is primarily natural fiber."""
        assert self.validator.is_natural_fiber("100% Cotton") is True
        assert self.validator.is_natural_fiber("60% Wool, 40% Acrylic") is True
        assert self.validator.is_natural_fiber("30% Cotton, 70% Polyester") is False
        assert self.validator.is_natural_fiber("") is False

    def test_validate_needle_size_range(self):
        """Test validating needle size ranges."""
        assert self.validator.validate_needle_size_range("6mm") is True
        assert self.validator.validate_needle_size_range("3.5-4.5mm") is True
        assert self.validator.validate_needle_size_range("25mm") is True
        assert self.validator.validate_needle_size_range("0.5mm") is False  # Too small
        assert self.validator.validate_needle_size_range("30mm") is False  # Too large
        assert self.validator.validate_needle_size_range("") is False
        assert self.validator.validate_needle_size_range("invalid") is False

    def test_validate_needle_size_range_invalid_range(self):
        """Test validating invalid needle size ranges."""
        # Second size should be larger than first
        assert self.validator.validate_needle_size_range("7-6mm") is False


class TestValidatorIntegration:
    """Integration tests for multiple validators working together."""

    def setup_method(self):
        """Set up test fixtures before each test method."""
        self.price_validator = PriceValidator()
        self.availability_validator = AvailabilityValidator()
        self.composition_validator = CompositionValidator()

    def test_multiple_validators_on_same_wool_data(self):
        """Test applying multiple validators to the same WoolData object."""
        wool = WoolData(
            name="Test Wool",
            brand="Test Brand",
            price="4,99 €",
            availability="Auf Lager",
            composition="100% Baumwolle",
            needle_size="6-7mm",
        )

        # Apply validators in sequence
        wool = self.price_validator.validate(wool)
        wool = self.availability_validator.validate(wool)
        wool = self.composition_validator.validate(wool)

        # Check that all fields were properly validated
        assert wool.price == 4.99
        assert wool.availability == "In stock"
        assert "Cotton" in wool.composition
        assert wool.needle_size == "6-7mm"

    def test_validators_preserve_other_fields(self):
        """Test that validators don't modify fields they're not responsible for."""
        original_wool = WoolData(
            name="Test Wool",
            brand="Test Brand",
            price=4.99,
            availability="In stock",
            composition="100% Cotton",
            needle_size="6mm",
            source_url="https://example.com",
        )

        # Apply each validator
        price_validated = self.price_validator.validate(original_wool)
        availability_validated = self.availability_validator.validate(original_wool)
        composition_validated = self.composition_validator.validate(original_wool)

        # Check that non-target fields are preserved
        assert price_validated.name == "Test Wool"
        assert price_validated.brand == "Test Brand"
        assert price_validated.source_url == "https://example.com"

        assert availability_validated.name == "Test Wool"
        assert availability_validated.price == 4.99

        assert composition_validated.name == "Test Wool"
        assert composition_validated.price == 4.99

    def test_validator_error_handling(self):
        """Test that validators handle errors gracefully."""
        # Create wool data with problematic values
        wool = WoolData(
            name="Test Wool",
            brand="Test Brand",
            price="invalid price",
            availability="",
            composition="",
            needle_size="",
        )

        # Apply validators - should not raise exceptions
        wool = self.price_validator.validate(wool)
        wool = self.availability_validator.validate(wool)
        wool = self.composition_validator.validate(wool)

        # Check that invalid values are handled appropriately
        assert wool.price is None
        assert wool.availability == 'Unknown'
        assert wool.composition == ""
        assert wool.needle_size == ""
