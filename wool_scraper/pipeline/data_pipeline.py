"""Data processing pipeline for wool scraper."""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from wool_scraper.models.wool_data import ScrapingResult, WoolData
from wool_scraper.pipeline.validators import (
    AvailabilityValidator,
    BaseValidator,
    CompositionValidator,
    PriceValidator,
)


class DataPipeline:
    """Processes and validates extracted wool data through a validation chain.

    The DataPipeline applies a series of validators to clean and normalize
    scraped wool data, ensuring consistency and data quality across all
    scraped items.
    """

    def __init__(self, validators: Optional[List[BaseValidator]] = None):
        """Initialize the data pipeline with validators.

        Args:
            validators: List of validators to apply. If None, uses default validators.
        """
        self.logger = logging.getLogger(__name__)

        # Use default validators if none provided
        if validators is None:
            self.validators = [
                PriceValidator(),
                AvailabilityValidator(),
                CompositionValidator(),
            ]
        else:
            self.validators = validators

        self.logger.info(
            f"Initialized DataPipeline with {len(self.validators)} validators: "
            f"{[v.get_validator_name() for v in self.validators]}"
        )

    def process_data(self, raw_data: List[WoolData]) -> List[WoolData]:
        """Process and validate a list of scraped wool data.

        Args:
            raw_data: List of raw WoolData instances to process

        Returns:
            List[WoolData]: List of processed and validated WoolData instances
        """
        if not raw_data:
            self.logger.warning("No data provided to process")
            return []

        self.logger.info(f"Starting data processing for {len(raw_data)} items")
        processed_data = []

        for i, wool_data in enumerate(raw_data):
            try:
                processed_item = self._process_single_item(wool_data)
                processed_data.append(processed_item)
                self.logger.debug(
                    f"Successfully processed item {i + 1}/{len(raw_data)}: "
                    f"{wool_data.brand} {wool_data.name}"
                )
            except Exception as e:
                self.logger.error(
                    f"Failed to process item {i + 1}/{len(raw_data)} "
                    f"({wool_data.brand} {wool_data.name}): {e}"
                )
                # Continue processing other items even if one fails
                continue

        self.logger.info(
            f"Data processing completed. Processed {len(processed_data)}/{len(raw_data)} items successfully"
        )
        return processed_data

    def _process_single_item(self, wool_data: WoolData) -> WoolData:
        """Process a single WoolData item through the validation chain.

        Args:
            wool_data: Single WoolData instance to process

        Returns:
            WoolData: Processed WoolData instance
        """
        processed_item = wool_data

        # Apply each validator in sequence
        for validator in self.validators:
            try:
                processed_item = validator.validate(processed_item)
                self.logger.debug(
                    f"Applied {validator.get_validator_name()} to "
                    f"{wool_data.brand} {wool_data.name}"
                )
            except Exception as e:
                self.logger.error(
                    f"Validator {validator.get_validator_name()} failed "
                    f"for {wool_data.brand} {wool_data.name}: {e}"
                )
                # Continue with other validators even if one fails
                continue

        return processed_item

    def process_scraping_result(
        self, scraping_result: ScrapingResult
    ) -> ScrapingResult:
        """Process a complete scraping result through the pipeline.

        Args:
            scraping_result: ScrapingResult containing raw scraped data

        Returns:
            ScrapingResult: Updated scraping result with processed data
        """
        self.logger.info(
            f"Processing scraping result from {scraping_result.scraper_name}"
        )

        if not scraping_result.successful_items:
            self.logger.warning("No successful items to process in scraping result")
            return scraping_result

        # Process the successful items
        processed_items = self.process_data(scraping_result.successful_items)

        # Update the scraping result with processed data
        scraping_result.successful_items = processed_items

        self.logger.info(
            f"Completed processing scraping result. "
            f"Final count: {len(processed_items)} items"
        )

        return scraping_result

    def clean_price(self, price_str: str) -> Optional[float]:
        """Clean and convert price strings to numerical values.

        This is a convenience method that uses the PriceValidator directly.

        Args:
            price_str: Raw price string from website

        Returns:
            Optional[float]: Cleaned price as float, None if invalid
        """
        price_validator = PriceValidator()

        # Create a temporary WoolData instance for validation
        temp_data = WoolData(name="temp", brand="temp", price=price_str)
        validated_data = price_validator.validate(temp_data)

        return validated_data.price

    def validate_availability_format(self, availability: str) -> bool:
        """Validate if availability status is in a recognized format.

        Args:
            availability: Availability string to validate

        Returns:
            bool: True if format is recognized, False otherwise
        """
        if not availability:
            return False

        availability_validator = AvailabilityValidator()

        # Create temporary data and validate
        temp_data = WoolData(name="temp", brand="temp", availability=availability)
        validated_data = availability_validator.validate(temp_data)

        # Check if the normalized availability is different from 'Unknown'
        # and doesn't match the original (indicating it was recognized and normalized)
        return (
            validated_data.availability != "Unknown"
            and validated_data.availability != availability.strip().title()
        )

    def normalize_composition_data(self, composition: str) -> str:
        """Normalize composition data to standard format.

        Args:
            composition: Raw composition string

        Returns:
            str: Normalized composition string
        """
        composition_validator = CompositionValidator()

        # Create temporary data and validate
        temp_data = WoolData(name="temp", brand="temp", composition=composition)
        validated_data = composition_validator.validate(temp_data)

        return validated_data.composition or "Unknown"

    def normalize_needle_size_data(self, needle_size: str) -> str:
        """Normalize needle size data to standard format.

        Args:
            needle_size: Raw needle size string

        Returns:
            str: Normalized needle size string
        """
        composition_validator = CompositionValidator()

        # Create temporary data and validate
        temp_data = WoolData(name="temp", brand="temp", needle_size=needle_size)
        validated_data = composition_validator.validate(temp_data)

        return validated_data.needle_size or "Unknown"

    def add_validator(self, validator: BaseValidator) -> None:
        """Add a new validator to the pipeline.

        Args:
            validator: Validator instance to add
        """
        self.validators.append(validator)
        self.logger.info(f"Added validator: {validator.get_validator_name()}")

    def remove_validator(self, validator_name: str) -> bool:
        """Remove a validator from the pipeline by name.

        Args:
            validator_name: Name of the validator to remove

        Returns:
            bool: True if validator was removed, False if not found
        """
        for i, validator in enumerate(self.validators):
            if validator.get_validator_name() == validator_name:
                removed_validator = self.validators.pop(i)
                self.logger.info(
                    f"Removed validator: {removed_validator.get_validator_name()}"
                )
                return True

        self.logger.warning(f"Validator not found: {validator_name}")
        return False

    def get_validator_names(self) -> List[str]:
        """Get the names of all validators in the pipeline.

        Returns:
            List[str]: List of validator names
        """
        return [validator.get_validator_name() for validator in self.validators]

    def get_pipeline_stats(self) -> Dict[str, Any]:
        """Get statistics about the pipeline configuration.

        Returns:
            Dict[str, Any]: Pipeline statistics and configuration
        """
        return {
            "validator_count": len(self.validators),
            "validator_names": self.get_validator_names(),
            "pipeline_created": datetime.now().isoformat(),
        }


class DataCleaner:
    """Utility class for common data cleaning operations.

    This class provides static methods for common data cleaning tasks
    that can be used independently of the main pipeline.
    """

    @staticmethod
    def clean_text(text: str) -> str:
        """Clean and normalize text data.

        Args:
            text: Raw text to clean

        Returns:
            str: Cleaned text
        """
        if not text:
            return ""

        # Remove extra whitespace and normalize
        cleaned = " ".join(text.split())

        # Remove common HTML entities
        html_entities = {
            "&amp;": "&",
            "&lt;": "<",
            "&gt;": ">",
            "&quot;": '"',
            "&#39;": "'",
            "&nbsp;": " ",
        }

        for entity, replacement in html_entities.items():
            cleaned = cleaned.replace(entity, replacement)

        return cleaned.strip()

    @staticmethod
    def normalize_whitespace(text: str) -> str:
        """Normalize whitespace in text.

        Args:
            text: Text with potentially irregular whitespace

        Returns:
            str: Text with normalized whitespace
        """
        if not text:
            return ""

        # Replace multiple whitespace characters with single space
        import re

        return re.sub(r"\s+", " ", text.strip())

    @staticmethod
    def extract_numbers(text: str) -> List[float]:
        """Extract all numbers from a text string.

        Args:
            text: Text containing numbers

        Returns:
            List[float]: List of extracted numbers
        """
        if not text:
            return []

        import re

        # Pattern to match numbers (including decimals with comma or dot)
        number_pattern = re.compile(r"\d+[,.]?\d*")
        matches = number_pattern.findall(text)

        numbers = []
        for match in matches:
            try:
                # Replace comma with dot for decimal conversion
                number_str = match.replace(",", ".")
                numbers.append(float(number_str))
            except ValueError:
                continue

        return numbers

    @staticmethod
    def is_valid_url(url: str) -> bool:
        """Check if a string is a valid URL.

        Args:
            url: String to validate as URL

        Returns:
            bool: True if valid URL, False otherwise
        """
        if not url:
            return False

        import re

        url_pattern = re.compile(
            r"^https?://"  # http:// or https://
            r"(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|"  # domain...
            r"localhost|"  # localhost...
            r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})"  # ...or ip
            r"(?::\d+)?"  # optional port
            r"(?:/?|[/?]\S+)$",
            re.IGNORECASE,
        )

        return url_pattern.match(url) is not None


class DataValidator:
    """Comprehensive data validation class for wool data.

    This class provides high-level validation methods that combine
    multiple validators to perform comprehensive data quality checks.
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.price_validator = PriceValidator()
        self.availability_validator = AvailabilityValidator()
        self.composition_validator = CompositionValidator()

    def validate_wool_data_completeness(self, wool_data: WoolData) -> Dict[str, bool]:
        """Validate completeness of wool data fields.

        Args:
            wool_data: WoolData instance to validate

        Returns:
            Dict[str, bool]: Dictionary indicating which fields are complete
        """
        completeness = {
            "name": bool(wool_data.name and wool_data.name.strip()),
            "brand": bool(wool_data.brand and wool_data.brand.strip()),
            "price": wool_data.price is not None,
            "availability": bool(
                wool_data.availability and wool_data.availability.strip()
            ),
            "needle_size": bool(
                wool_data.needle_size and wool_data.needle_size.strip()
            ),
            "composition": bool(
                wool_data.composition and wool_data.composition.strip()
            ),
            "source_url": bool(
                wool_data.source_url and DataCleaner.is_valid_url(wool_data.source_url)
            ),
        }

        return completeness

    def validate_wool_data_quality(self, wool_data: WoolData) -> Dict[str, bool]:
        """Validate quality of wool data fields.

        Args:
            wool_data: WoolData instance to validate

        Returns:
            Dict[str, bool]: Dictionary indicating which fields pass quality checks
        """
        quality = {
            "price_format": True,
            "availability_recognized": True,
            "needle_size_valid": True,
            "composition_parseable": True,
        }

        # Validate price format if price exists
        if wool_data.price is not None:
            if isinstance(wool_data.price, str):
                quality["price_format"] = self.price_validator.is_valid_price_format(
                    wool_data.price
                )
            else:
                quality["price_format"] = (
                    isinstance(wool_data.price, (int, float)) and wool_data.price >= 0
                )

        # Validate availability recognition
        if wool_data.availability:
            quality["availability_recognized"] = (
                self.availability_validator.get_stock_status_category(
                    wool_data.availability
                )
                != "unknown"
            )

        # Validate needle size format
        if wool_data.needle_size:
            quality["needle_size_valid"] = (
                self.composition_validator.validate_needle_size_range(
                    wool_data.needle_size
                )
            )

        # Validate composition parseability
        if wool_data.composition:
            materials = self.composition_validator.extract_material_percentages(
                wool_data.composition
            )
            quality["composition_parseable"] = len(materials) > 0

        return quality

    def get_data_quality_score(self, wool_data: WoolData) -> float:
        """Calculate overall data quality score for wool data.

        Args:
            wool_data: WoolData instance to score

        Returns:
            float: Quality score between 0.0 and 1.0
        """
        completeness = self.validate_wool_data_completeness(wool_data)
        quality = self.validate_wool_data_quality(wool_data)

        # Weight completeness and quality equally
        completeness_score = sum(completeness.values()) / len(completeness)
        quality_score = sum(quality.values()) / len(quality)

        overall_score = (completeness_score + quality_score) / 2

        self.logger.debug(
            f"Data quality score for {wool_data.brand} {wool_data.name}: {overall_score:.2f}"
        )

        return overall_score

    def validate_batch_data_consistency(
        self, wool_data_list: List[WoolData]
    ) -> Dict[str, Any]:
        """Validate consistency across a batch of wool data.

        Args:
            wool_data_list: List of WoolData instances to validate

        Returns:
            Dict[str, Any]: Consistency validation results
        """
        if not wool_data_list:
            return {"error": "No data provided"}

        results = {
            "total_items": len(wool_data_list),
            "items_with_price": 0,
            "items_with_availability": 0,
            "items_with_composition": 0,
            "items_with_needle_size": 0,
            "average_quality_score": 0.0,
            "price_range": {"min": None, "max": None},
            "availability_distribution": {},
            "common_materials": {},
        }

        prices = []
        availability_counts = {}
        all_materials = {}
        quality_scores = []

        for wool_data in wool_data_list:
            # Count completeness
            if wool_data.price is not None:
                results["items_with_price"] += 1
                prices.append(wool_data.price)

            if wool_data.availability:
                results["items_with_availability"] += 1
                status = self.availability_validator.get_stock_status_category(
                    wool_data.availability
                )
                availability_counts[status] = availability_counts.get(status, 0) + 1

            if wool_data.composition:
                results["items_with_composition"] += 1
                materials = self.composition_validator.extract_material_percentages(
                    wool_data.composition
                )
                for material, percentage in materials.items():
                    if material not in all_materials:
                        all_materials[material] = []
                    all_materials[material].append(percentage)

            if wool_data.needle_size:
                results["items_with_needle_size"] += 1

            # Calculate quality score
            quality_score = self.get_data_quality_score(wool_data)
            quality_scores.append(quality_score)

        # Calculate aggregated results
        if prices:
            results["price_range"]["min"] = min(prices)
            results["price_range"]["max"] = max(prices)

        results["availability_distribution"] = availability_counts
        results["common_materials"] = {
            material: {
                "count": len(percentages),
                "avg_percentage": sum(percentages) / len(percentages),
            }
            for material, percentages in all_materials.items()
        }

        if quality_scores:
            results["average_quality_score"] = sum(quality_scores) / len(quality_scores)

        return results
