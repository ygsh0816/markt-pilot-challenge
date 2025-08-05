"""Abstract scraper interface for wool price scraping."""

from abc import ABC, abstractmethod
from typing import List

from ..models import WoolData, WoolSearchQuery


class AbstractScraper(ABC):
    """Abstract base class for all wool scrapers.

    This class defines the interface that all concrete scraper implementations
    must follow. It ensures consistency across different website scrapers and
    enables easy extension to new wool retailer websites.

    The abstract scraper follows the Template Method pattern, where concrete
    implementations provide site-specific logic while maintaining a consistent
    interface for the scraper manager.
    """

    @abstractmethod
    def get_site_name(self) -> str:
        """Return the human-readable name of the website being scraped.

        This method should return a descriptive name for the website
        that this scraper targets, used for logging and identification.

        Returns:
            str: The name of the website (e.g., "Wollplatz.de")

        Example:
            >>> scraper = WollplatzScraper()
            >>> scraper.get_site_name()
            'Wollplatz.de'
        """
        pass

    @abstractmethod
    def get_base_url(self) -> str:
        """Return the base URL of the website being scraped.

        This method should return the root URL of the target website,
        used for constructing absolute URLs and validation.

        Returns:
            str: The base URL of the website (e.g., "https://www.wollplatz.de")

        Example:
            >>> scraper = WollplatzScraper()
            >>> scraper.get_base_url()
            'https://www.wollplatz.de'
        """
        pass

    @abstractmethod
    def search_wool(self, brand: str, name: str) -> List[WoolData]:
        """Search for a specific wool by brand and name.

        This method performs the core scraping functionality by searching
        for a wool product on the target website and extracting relevant
        product information.

        The implementation should:
        1. Construct appropriate search queries for the target site
        2. Handle HTTP requests with proper error handling
        3. Parse HTML responses to extract product data
        4. Return structured WoolData objects
        5. Handle cases where no products are found gracefully

        Args:
            brand (str): The brand name to search for (e.g., "DMC")
            name (str): The wool name to search for (e.g., "Natura XL")

        Returns:
            List[WoolData]: A list of WoolData objects representing found wools.
                           Returns empty list if no wools are found.

        Raises:
            ScrapingError: If there are critical errors during scraping
            NetworkError: If there are network connectivity issues

        Example:
            >>> scraper = WollplatzScraper()
            >>> results = scraper.search_wool("DMC", "Natura XL")
            >>> len(results)
            1
            >>> results[0].name
            'Natura XL'
        """
        pass

    def search_wool_with_query(self, query: WoolSearchQuery) -> List[WoolData]:
        """Search for wool using a structured query object.

        This method provides a convenience wrapper around search_wool()
        that accepts a WoolSearchQuery object instead of separate parameters.

        This method has a default implementation that delegates to search_wool(),
        but concrete implementations can override it to take advantage of
        additional search parameters in the query object.

        Args:
            query (WoolSearchQuery): The search query containing brand, name,
                                   and optional additional search parameters

        Returns:
            List[WoolData]: A list of WoolData objects representing found wools

        Example:
            >>> query = WoolSearchQuery(brand="DMC", name="Natura XL")
            >>> results = scraper.search_wool_with_query(query)
        """
        return self.search_wool(query.brand, query.name)

    def validate_connection(self) -> bool:
        """Validate that the scraper can connect to the target website.

        This method performs a basic connectivity check to ensure the
        target website is accessible. It's useful for health checks
        and troubleshooting connectivity issues.

        Returns:
            bool: True if the website is accessible, False otherwise

        Note:
            This method has a default implementation that attempts to
            access the base URL, but concrete implementations can override
            it for more sophisticated health checks.
        """
        try:
            import requests

            response = requests.get(self.get_base_url(), timeout=10)
            return response.status_code == 200
        except Exception:
            return False

    def get_supported_features(self) -> List[str]:
        """Return a list of features supported by this scraper.

        This method allows scrapers to advertise their capabilities,
        which can be useful for feature detection and scraper selection.

        Returns:
            List[str]: List of supported feature names

        Note:
            This method has a default implementation returning basic features,
            but concrete implementations should override it to reflect
            their actual capabilities.
        """
        return ["basic_search", "price_extraction", "availability_check"]

    def __str__(self) -> str:
        """Return a string representation of the scraper."""
        return f"{self.__class__.__name__}({self.get_site_name()})"

    def __repr__(self) -> str:
        """Return a detailed string representation of the scraper."""
        return f"{self.__class__.__name__}(site='{self.get_site_name()}', url='{self.get_base_url()}')"
