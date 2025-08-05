"""Data validators for wool scraper pipeline."""

import logging
import re
from abc import ABC, abstractmethod
from typing import Dict, Optional

from wool_scraper.models.wool_data import WoolData


class BaseValidator(ABC):
    """Abstract base class for all data validators."""

    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    @abstractmethod
    def validate(self, data: WoolData) -> WoolData:
        """Validate and clean a specific field in WoolData.

        Args:
            data: The WoolData instance to validate

        Returns:
            WoolData: The validated and cleaned WoolData instance
        """
        pass

    @abstractmethod
    def get_validator_name(self) -> str:
        """Return the name of this validator."""
        pass


class PriceValidator(BaseValidator):
    """Validator for price data cleaning and conversion."""
    def __init__(self):
        super().__init__()
        # Common price patterns in German websites
        # Handle German number format: 1.234,56 (thousands separator: dot, decimal: comma)
        self.price_patterns = [
            r"(-?\d{1,3}(?:\.\d{3})*,\d{2})\s*€",   # German format with Euro: -1.234,56 €
            r"€\s*(-?\d{1,3}(?:\.\d{3})*,\d{2})",   # Euro before German format: € -1.234,56
            r"(-?\d{1,3}(?:\.\d{3})*,\d{2})\s*EUR", # German format with EUR: -1.234,56 EUR
            r"EUR\s*(-?\d{1,3}(?:\.\d{3})*,\d{2})", # EUR before German format: EUR -1.234,56
            r"(-?\d+,\d{2})\s*€",                   # Simple German decimal with Euro: -12,99 €
            r"€\s*(-?\d+,\d{2})",                   # Euro before simple German decimal: € -12,99
            r"(-?\d+,\d{2})\s*EUR",                 # Simple German decimal with EUR: -12,99 EUR
            r"EUR\s*(-?\d+,\d{2})",                 # EUR before simple German decimal: EUR -12,99
            r"(-?\d+\.\d{2})\s*€",                  # English format with Euro: -12.99 €
            r"€\s*(-?\d+\.\d{2})",                  # Euro before English format: € -12.99
            r"(-?\d+\.\d{2})\s*EUR",                # English format with EUR: -12.99 EUR
            r"EUR\s*(-?\d+\.\d{2})",                # EUR before English format: EUR -12.99
            r"(-?\d{1,3}(?:\.\d{3})*,\d{2})",       # Just German format numbers: -1.234,56
            r"(-?\d+,\d{2})",                       # Just German decimal: -12,99
            r"(-?\d+\.\d{2})",                      # Just English decimal: -12.99
            r"(-?\d+)",                             # Just integers: -12
        ]

    def validate(self, data: WoolData) -> WoolData:
        """Validate and clean price data."""
        if data.price is not None:
            # If price is already a float, validate it
            if isinstance(data.price, (int, float)):
                data.price = self._validate_numeric_price(float(data.price))
            else:
                # If price is a string, clean and convert it
                data.price = self._clean_price_string(str(data.price))

        return data

    def _clean_price_string(self, price_str: str) -> Optional[float]:
        """Clean and convert price string to numerical value."""
        if not price_str or not price_str.strip():
            self.logger.debug("Empty price string provided")
            return None

        price_str = price_str.strip()

        for pattern in self.price_patterns:
            match = re.search(pattern, price_str, re.IGNORECASE)
            if match:
                price_part = match.group(1)

                # Normalize German/European formats
                if "," in price_part and "." in price_part:
                    price_part = price_part.replace(".", "").replace(",", ".")
                elif "," in price_part:
                    price_part = price_part.replace(",", ".")

                try:
                    price = float(price_part)
                    if price < 0:
                        self.logger.warning(f"Negative price encountered: {price}")
                        return None
                    validated_price = self._validate_numeric_price(price)
                    if validated_price is not None:
                        self.logger.debug(
                            f"Successfully parsed price: {price_str} -> {validated_price}"
                        )
                        return validated_price
                except ValueError as e:
                    self.logger.debug(f"Failed to convert '{price_part}' to float: {e}")
                    continue

        self.logger.warning(f"Could not parse price string: {price_str}")
        return None

    def _validate_numeric_price(self, price: float) -> Optional[float]:
        """Validate a numeric price value.

        Args:
            price: Price as float

        Returns:
            Optional[float]: Validated price, None if invalid
        """
        if price < 0:
            self.logger.warning(f"Negative price detected: {price}")
            return None

        if price >= 10000:  # Sanity check for extremely high prices
            self.logger.warning(f"Unusually high price detected: {price}")
            return None

        # Round to 2 decimal places for currency
        return round(price, 2)

    def get_validator_name(self) -> str:
        return "PriceValidator"

    def is_valid_price_format(self, price_str: str) -> bool:
        """Check if a price string is in a valid format.

        Args:
            price_str: Price string to validate

        Returns:
            bool: True if format is valid, False otherwise
        """
        if not price_str or not price_str.strip():
            return False

        # Try to clean the price - if it returns None, format is invalid
        return self._clean_price_string(price_str) is not None

    def extract_price_from_text(self, text: str) -> Optional[float]:
        """Extract price from any text containing price information.

        Args:
            text: Text that may contain price information

        Returns:
            Optional[float]: Extracted price, None if not found
        """
        return self._clean_price_string(text)


class AvailabilityValidator(BaseValidator):
    """Validator for availability status normalization."""

    def __init__(self):
        super().__init__()
        # Common availability status mappings (German to English)
        self.availability_mappings = {
            # In stock variations
            "auf lager": "In stock",
            "verfügbar": "In stock",
            "sofort lieferbar": "In stock",
            "lagernd": "In stock",
            "in stock": "In stock",
            "available": "In stock",
            "vorrätig": "In stock",
            # Out of stock variations
            "nicht verfügbar": "Out of stock",
            "ausverkauft": "Out of stock",
            "nicht lagernd": "Out of stock",
            "out of stock": "Out of stock",
            "nicht auf lager": "Out of stock",
            "vergriffen": "Out of stock",
            # Limited stock variations
            "wenige verfügbar": "Limited stock",
            "nur noch wenige": "Limited stock",
            "limited": "Limited stock",
            "begrenzt verfügbar": "Limited stock",
            # Pre-order variations
            "vorbestellung": "Pre-order",
            "pre-order": "Pre-order",
            "vorbestellen": "Pre-order",
        }

    def validate(self, data: WoolData) -> WoolData:
        """Validate and normalize availability status."""
        if data.availability is not None:
            # Convert empty strings to "Unknown", but leave None as None
            if not data.availability.strip():
                data.availability = "Unknown"
            else:
                data.availability = self._normalize_availability(data.availability)
        # Leave None as None - don't convert to "Unknown"

        return data

    def _normalize_availability(self, availability: str) -> str:
        """Normalize availability status to standard format.

        Args:
            availability: Raw availability string

        Returns:
            str: Normalized availability status
        """
        if not availability or not availability.strip():
            return "Unknown"

        # Clean and normalize the input
        availability_clean = availability.strip().lower()

        # Check for exact matches first
        if availability_clean in self.availability_mappings:
            normalized = self.availability_mappings[availability_clean]
            self.logger.debug(
                f"Normalized availability: {availability} -> {normalized}"
            )
            return normalized

        # Check for partial matches, prioritizing longer matches
        matches = []
        for key, value in self.availability_mappings.items():
            if key in availability_clean:
                matches.append((key, value, len(key)))

        if matches:
            # Sort by length descending to prioritize longer matches
            matches.sort(key=lambda x: x[2], reverse=True)
            best_match = matches[0]
            self.logger.debug(
                f"Partial match for availability: {availability} -> {best_match[1]} (matched: {best_match[0]})"
            )
            return best_match[1]

        # If no match found, return cleaned original with proper capitalization
        normalized = availability.strip().title()
        self.logger.debug(
            f"No mapping found for availability: {availability}, using: {normalized}"
        )
        return normalized

    def get_validator_name(self) -> str:
        return "AvailabilityValidator"

    def is_in_stock(self, availability: str) -> bool:
        """Check if availability indicates item is in stock.

        Args:
            availability: Availability string to check

        Returns:
            bool: True if in stock, False otherwise
        """
        if not availability:
            return False

        normalized = self._normalize_availability(availability)
        return normalized.lower() in ["in stock", "limited stock"]

    def get_stock_status_category(self, availability: str) -> str:
        """Get the general category of stock status.

        Args:
            availability: Availability string

        Returns:
            str: Category ('available', 'unavailable', 'limited', 'unknown')
        """
        if not availability:
            return "unknown"

        normalized = self._normalize_availability(availability).lower()

        if normalized == "in stock":
            return "available"
        elif normalized in ["out of stock", "not available"]:
            return "unavailable"
        elif normalized == "limited stock":
            return "limited"
        elif normalized == "pre-order":
            return "preorder"
        else:
            return "unknown"


class CompositionValidator(BaseValidator):
    """Validator for composition and needle size data normalization."""

    def __init__(self):
        super().__init__()
        # Common composition patterns and normalizations
        self.composition_patterns = {
            # Material mappings
            "baumwolle": "Cotton",
            "cotton": "Cotton",
            "wolle": "Wool",
            "wool": "Wool",
            "merino": "Merino Wool",
            "alpaka": "Alpaca",
            "alpaca": "Alpaca",
            "seide": "Silk",
            "silk": "Silk",
            "polyester": "Polyester",
            "acryl": "Acrylic",
            "acrylic": "Acrylic",
            "nylon": "Nylon",
            "elasthan": "Elastane",
            "elastane": "Elastane",
            "viskose": "Viscose",
            "viscose": "Viscose",
            "leinen": "Linen",
            "linen": "Linen",
        }

        # Needle size patterns
        self.needle_size_pattern = re.compile(
            r"(\d+(?:[,.]?\d+)?)\s*(?:-\s*(\d+(?:[,.]?\d+)?))?\s*mm", re.IGNORECASE
        )

    def validate(self, data: WoolData) -> WoolData:
        """Validate and normalize composition and needle size data."""
        if data.composition:
            data.composition = self._normalize_composition(data.composition)

        if data.needle_size:
            data.needle_size = self._normalize_needle_size(data.needle_size)

        return data

    def _normalize_composition(self, composition: str) -> str:
        """Normalize composition string to standard format.

        Args:
            composition: Raw composition string

        Returns:
            str: Normalized composition string
        """
        if not composition or not composition.strip():
            return "Unknown"

        # Clean the input
        composition_clean = composition.strip()

        # Extract percentage and material information
        # Pattern to match "XX% Material" format, handling both comma-separated and space-separated values
        percentage_pattern = re.compile(
            r"(\d+)\s*%\s*([a-zA-ZäöüÄÖÜß\s]+?)(?=\s*,?\s*\d+\s*%|$)",
            re.IGNORECASE,
        )

        matches = percentage_pattern.findall(composition_clean)

        if matches:
            normalized_parts = []
            for match in matches:
                percentage, material = match[0], match[1]

                # Normalize the material name
                material_normalized = self._normalize_material_name(material.strip())
                normalized_parts.append(f"{percentage}% {material_normalized}")

            if normalized_parts:
                result = ", ".join(normalized_parts)
                self.logger.debug(f"Normalized composition: {composition} -> {result}")
                return result

        # If no percentage pattern found, try to normalize material names
        normalized_composition = composition_clean
        for german, english in self.composition_patterns.items():
            normalized_composition = re.sub(
                rf"\b{re.escape(german)}\b",
                english,
                normalized_composition,
                flags=re.IGNORECASE,
            )

        self.logger.debug(
            f"Normalized composition (fallback): {composition} -> {normalized_composition}"
        )
        return normalized_composition.strip()

    def _normalize_material_name(self, material: str) -> str:
        """Normalize a single material name.

        Args:
            material: Raw material name

        Returns:
            str: Normalized material name
        """
        material_lower = material.lower().strip()

        # Check for exact matches
        if material_lower in self.composition_patterns:
            return self.composition_patterns[material_lower]

        # Check for partial matches
        for german, english in self.composition_patterns.items():
            if german in material_lower:
                return english

        # Return title case if no match found
        return material.strip().title()

    def _normalize_needle_size(self, needle_size: str) -> str:
        """Normalize needle size to standard format.

        Args:
            needle_size: Raw needle size string

        Returns:
            str: Normalized needle size string
        """
        if not needle_size or not needle_size.strip():
            return "Unknown"

        # Clean the input
        needle_size_clean = needle_size.strip()

        # Try to extract needle size with regex
        match = self.needle_size_pattern.search(needle_size_clean)

        if match:
            size1 = match.group(1).replace(",", ".")
            size2 = match.group(2)

            if size2:
                size2 = size2.replace(",", ".")
                result = f"{size1}-{size2}mm"
            else:
                result = f"{size1}mm"

            self.logger.debug(f"Normalized needle size: {needle_size} -> {result}")
            return result

        # If no pattern match, return cleaned original
        self.logger.debug(
            f"No pattern match for needle size: {needle_size}, using cleaned version"
        )
        return needle_size_clean

    def get_validator_name(self) -> str:
        return "CompositionValidator"

    def extract_material_percentages(self, composition: str) -> Dict[str, float]:
        """Extract material percentages from composition string.

        Args:
            composition: Composition string with percentages

        Returns:
            Dict[str, float]: Dictionary mapping materials to percentages
        """
        if not composition:
            return {}

        materials = {}

        # Pattern to match "XX% Material" format, handling comma-separated values
        percentage_pattern = re.compile(
            r"(\d+)\s*%\s*([a-zA-ZäöüÄÖÜß\s]+?)(?=\s*,\s*\d+\s*%|$)",
            re.IGNORECASE,
        )
        matches = percentage_pattern.findall(composition)

        for match in matches:
            percentage, material = float(match[0]), match[1]

            # Normalize the material name
            material_normalized = self._normalize_material_name(material.strip())
            materials[material_normalized] = percentage

        return materials

    def is_natural_fiber(self, composition: str) -> bool:
        """Check if composition contains primarily natural fibers.

        Args:
            composition: Composition string

        Returns:
            bool: True if primarily natural fibers, False otherwise
        """
        if not composition:
            return False

        natural_fibers = ["cotton", "wool", "merino wool", "alpaca", "silk", "linen"]
        materials = self.extract_material_percentages(composition)

        natural_percentage = sum(
            percentage
            for material, percentage in materials.items()
            if any(natural in material.lower() for natural in natural_fibers)
        )

        return natural_percentage > 50.0

    def validate_needle_size_range(self, needle_size: str) -> bool:
        """Validate if needle size is within reasonable range.

        Args:
            needle_size: Needle size string

        Returns:
            bool: True if within reasonable range, False otherwise
        """
        if not needle_size:
            return False

        # Extract numbers from needle size
        match = self.needle_size_pattern.search(needle_size)
        if not match:
            return False

        try:
            size1 = float(match.group(1).replace(",", "."))
            size2 = match.group(2)

            # Check if sizes are within reasonable range (1-25mm)
            if not (1.0 <= size1 <= 25.0):
                return False

            if size2:
                size2_float = float(size2.replace(",", "."))
                if not (1.0 <= size2_float <= 25.0) or size2_float <= size1:
                    return False

            return True
        except (ValueError, TypeError):
            return False
