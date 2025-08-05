"""Scraper manager for orchestrating multiple scraper implementations."""

import logging
import time
from typing import Any, Dict, List, Optional

from ..config.wool_list import get_wool_list
from ..models import ScrapingResult, WoolSearchQuery
from ..utils.error_handler import ErrorHandler
from ..utils.retry_handler import NETWORK_RETRY_CONFIG, RetryHandler
from .abstract_scraper import AbstractScraper
from .wollplatz_scraper import WollplatzScraper


class ScraperManager:
    """
    Manages multiple scraper implementations and orchestrates data collection.

    This class serves as the central coordinator for all scraping operations,
    managing different scraper implementations, handling errors, and providing
    a unified interface for wool data collection.

    The ScraperManager follows the Strategy pattern, allowing different scraper
    implementations to be registered and used interchangeably while maintaining
    consistent error handling and logging throughout the process.
    """

    def __init__(self, scrapers: Optional[List[AbstractScraper]] = None):
        """Initialize the scraper manager with optional scrapers.
        
        Args:
            scrapers: Optional list of scrapers to use. If None, default scrapers are registered.
        """
        self.scrapers: List[AbstractScraper] = []
        self.logger = logging.getLogger(__name__)
        self.error_handler = ErrorHandler()
        self.retry_handler = RetryHandler(**NETWORK_RETRY_CONFIG)

        if scrapers:
            # Use provided scrapers
            for scraper in scrapers:
                self.register_scraper(scraper)
        else:
            # Register default scrapers
            self._register_default_scrapers()

        self.logger.info(
            f"Initialized ScraperManager with {len(self.scrapers)} scrapers"
        )

    def _register_default_scrapers(self) -> None:
        """Register default scraper implementations."""
        try:
            # Register Wollplatz scraper
            wollplatz_scraper = WollplatzScraper()
            self.register_scraper(wollplatz_scraper)
            self.logger.info("Registered default scrapers successfully")
        except Exception as e:
            self.error_handler.handle_error(
                e, {"operation": "register_default_scrapers"}, "scraper_registration"
            )

    def register_scraper(self, scraper: AbstractScraper) -> None:
        """
        Register a new scraper implementation.

        Args:
            scraper: An instance of AbstractScraper implementation

        Raises:
            ValueError: If scraper is not a valid AbstractScraper instance
        """
        if not isinstance(scraper, AbstractScraper):
            raise ValueError(
                f"Scraper must be an instance of AbstractScraper, got {type(scraper)}"
            )

        # Check if scraper is already registered
        for existing_scraper in self.scrapers:
            if (
                existing_scraper.get_site_name() == scraper.get_site_name()
                and existing_scraper.get_base_url() == scraper.get_base_url()
            ):
                self.logger.warning(
                    f"Scraper for {scraper.get_site_name()} already registered"
                )
                return

        self.scrapers.append(scraper)
        self.logger.info(
            f"Registered scraper: {scraper.get_site_name()} ({scraper.get_base_url()})"
        )

    def unregister_scraper(self, site_name: str) -> bool:
        """
        Unregister a scraper by site name.

        Args:
            site_name: Name of the site to unregister

        Returns:
            True if scraper was found and removed, False otherwise
        """
        for i, scraper in enumerate(self.scrapers):
            if scraper.get_site_name() == site_name:
                removed_scraper = self.scrapers.pop(i)
                self.logger.info(
                    f"Unregistered scraper: {removed_scraper.get_site_name()}"
                )
                return True

        self.logger.warning(f"No scraper found for site: {site_name}")
        return False

    def get_registered_scrapers(self) -> List[Dict[str, str]]:
        """
        Get information about all registered scrapers.

        Returns:
            List of dictionaries containing scraper information
        """
        return [
            {
                "site_name": scraper.get_site_name(),
                "base_url": scraper.get_base_url(),
                "supported_features": scraper.get_supported_features(),
                "class_name": scraper.__class__.__name__,
            }
            for scraper in self.scrapers
        ]

    def validate_scrapers(self) -> Dict[str, bool]:
        """
        Validate connectivity for all registered scrapers.

        Returns:
            Dictionary mapping scraper site names to their connectivity status
        """
        validation_results = {}

        for scraper in self.scrapers:
            try:
                self.logger.info(
                    f"Validating connectivity for {scraper.get_site_name()}"
                )
                is_valid = scraper.validate_connection()
                validation_results[scraper.get_site_name()] = is_valid

                if is_valid:
                    self.logger.info(f"✓ {scraper.get_site_name()} is accessible")
                else:
                    self.logger.warning(
                        f"✗ {scraper.get_site_name()} is not accessible"
                    )

            except Exception as e:
                validation_results[scraper.get_site_name()] = False
                self.error_handler.handle_error(
                    e, {"scraper": scraper.get_site_name()}, "scraper_validation"
                )

        return validation_results

    def scrape_all_wools(
        self, wool_list: Optional[List[Dict[str, Any]]] = None
    ) -> ScrapingResult:
        """
        Scrape all wools from all registered scrapers.

        This is the main orchestration method that coordinates the entire
        scraping process across all registered scrapers and wool definitions.

        Args:
            wool_list: Optional list of wool definitions. If None, uses predefined list.

        Returns:
            ScrapingResult containing all scraped data and operation metadata
        """
        start_time = time.time()

        # Use predefined wool list if none provided
        if wool_list is None:
            wool_list = get_wool_list()

        self.logger.info(
            f"Starting scraping process for {len(wool_list)} wools across {len(self.scrapers)} scrapers"
        )

        # Initialize result container
        overall_result = ScrapingResult(
            total_processed=len(wool_list) * len(self.scrapers),
            scraper_name="ScraperManager",
        )

        # Validate scrapers before starting
        validation_results = self.validate_scrapers()
        valid_scrapers = [
            scraper
            for scraper in self.scrapers
            if validation_results.get(scraper.get_site_name(), False)
        ]

        if not valid_scrapers:
            error_msg = "No valid scrapers available for scraping"
            self.logger.error(error_msg)
            overall_result.errors.append(error_msg)
            overall_result.execution_time = time.time() - start_time
            return overall_result

        self.logger.info(
            f"Using {len(valid_scrapers)} valid scrapers out of {len(self.scrapers)} registered"
        )

        # Process each wool with each valid scraper
        for wool_def in wool_list:
            brand = wool_def.get("brand", "")
            name = wool_def.get("name", "")

            if not brand or not name:
                error_msg = f"Invalid wool definition: {wool_def}"
                self.logger.warning(error_msg)
                overall_result.add_failed_item(brand, name, "Invalid wool definition")
                continue

            self.logger.info(f"Processing wool: {brand} {name}")

            # Try each valid scraper for this wool
            wool_found = False
            for scraper in valid_scrapers:
                try:
                    scraper_result = self._scrape_single_wool_with_retry(
                        scraper, brand, name, wool_def
                    )

                    # Add successful results
                    for wool_data in scraper_result.successful_items:
                        overall_result.add_successful_item(wool_data)
                        wool_found = True

                    # Add failed items
                    for failed_item in scraper_result.failed_items:
                        overall_result.failed_items.append(failed_item)

                    # Add errors
                    overall_result.errors.extend(scraper_result.errors)

                except Exception as e:
                    self.error_handler.handle_error(
                        e,
                        {
                            "scraper": scraper.get_site_name(),
                            "brand": brand,
                            "name": name,
                        },
                        "scrape_single_wool",
                    )
                    overall_result.add_failed_item(
                        brand,
                        name,
                        f"Scraper {scraper.get_site_name()} failed: {str(e)}",
                    )

            if wool_found:
                self.logger.info(f"✓ Successfully found data for {brand} {name}")
            else:
                self.logger.warning(
                    f"✗ No data found for {brand} {name} across all scrapers"
                )

        # Calculate final statistics
        overall_result.execution_time = time.time() - start_time

        self.logger.info(
            f"Scraping completed in {overall_result.execution_time:.2f}s. "
            f"Success: {len(overall_result.successful_items)}, "
            f"Failed: {len(overall_result.failed_items)}, "
            f"Success rate: {overall_result.success_rate:.1f}%"
        )

        return overall_result

    def _scrape_single_wool_with_retry(
        self, scraper: AbstractScraper, brand: str, name: str, wool_def: Dict[str, Any]
    ) -> ScrapingResult:
        """
        Scrape a single wool with retry logic.

        Args:
            scraper: The scraper to use
            brand: Wool brand
            name: Wool name
            wool_def: Complete wool definition with search terms

        Returns:
            ScrapingResult for this specific wool and scraper combination
        """

        def _scrape_operation() -> ScrapingResult:
            return self._scrape_single_wool(scraper, brand, name, wool_def)

        try:
            return self.retry_handler.retry_with_backoff(
                _scrape_operation,
                retryable_exceptions=(Exception,),  # Retry on any exception
            )
        except Exception as e:
            # If all retries failed, return empty result with error
            result = ScrapingResult(
                total_processed=1, scraper_name=scraper.get_site_name()
            )
            result.add_failed_item(brand, name, f"All retries failed: {str(e)}")
            return result

    def _scrape_single_wool(
        self, scraper: AbstractScraper, brand: str, name: str, wool_def: Dict[str, Any]
    ) -> ScrapingResult:
        """
        Scrape a single wool using a specific scraper.

        Args:
            scraper: The scraper to use
            brand: Wool brand
            name: Wool name
            wool_def: Complete wool definition with search terms

        Returns:
            ScrapingResult for this specific operation
        """
        start_time = time.time()
        result = ScrapingResult(total_processed=1, scraper_name=scraper.get_site_name())

        try:
            self.logger.debug(f"Scraping {brand} {name} with {scraper.get_site_name()}")

            # Create search query
            search_query = WoolSearchQuery(
                brand=brand, name=name, search_terms=wool_def.get("search_terms", [])
            )

            # Perform the search
            wool_data_list = scraper.search_wool_with_query(search_query)

            if wool_data_list:
                for wool_data in wool_data_list:
                    result.add_successful_item(wool_data)
                    self.logger.debug(
                        f"Found wool data: {wool_data.brand} {wool_data.name} "
                        f"at {wool_data.price}€ from {scraper.get_site_name()}"
                    )
            else:
                result.add_failed_item(
                    brand, name, f"No results found on {scraper.get_site_name()}"
                )
                self.logger.debug(
                    f"No results found for {brand} {name} on {scraper.get_site_name()}"
                )

        except Exception as e:
            error_context = self.error_handler.handle_error(
                e,
                {
                    "scraper": scraper.get_site_name(),
                    "brand": brand,
                    "name": name,
                    "search_terms": wool_def.get("search_terms", []),
                },
                "single_wool_scraping",
            )
            result.add_failed_item(brand, name, str(e))

        result.execution_time = time.time() - start_time
        return result

    def scrape_specific_wool(
        self, brand: str, name: str, scraper_name: Optional[str] = None
    ) -> ScrapingResult:
        """
        Scrape a specific wool, optionally using a specific scraper.

        Args:
            brand: Wool brand to search for
            name: Wool name to search for
            scraper_name: Optional scraper site name to use exclusively

        Returns:
            ScrapingResult containing the scraped data
        """
        start_time = time.time()

        # Filter scrapers if specific scraper requested
        if scraper_name:
            target_scrapers = [
                scraper
                for scraper in self.scrapers
                if scraper.get_site_name() == scraper_name
            ]
            if not target_scrapers:
                result = ScrapingResult(total_processed=1, scraper_name=scraper_name)
                result.add_failed_item(
                    brand, name, f"Scraper '{scraper_name}' not found"
                )
                result.execution_time = time.time() - start_time
                return result
        else:
            target_scrapers = self.scrapers

        self.logger.info(
            f"Scraping specific wool: {brand} {name} using {len(target_scrapers)} scrapers"
        )

        # Create wool definition
        wool_def = {"brand": brand, "name": name, "search_terms": [f"{brand} {name}"]}

        # Use the main scraping method with single wool
        return self.scrape_all_wools([wool_def])

    def get_scraping_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about scraping operations.

        Returns:
            Dictionary containing scraping statistics and error summaries
        """
        error_summary = self.error_handler.get_error_summary()

        return {
            "registered_scrapers": len(self.scrapers),
            "scraper_details": self.get_registered_scrapers(),
            "error_summary": error_summary,
            "last_validation": getattr(self, "_last_validation_time", None),
        }

    def clear_error_history(self) -> None:
        """Clear the error history for a fresh start."""
        self.error_handler.clear_error_history()
        self.logger.info("Cleared error history")

    def __str__(self) -> str:
        """Return string representation of the scraper manager."""
        return f"ScraperManager(scrapers={len(self.scrapers)})"

    def __repr__(self) -> str:
        """Return detailed string representation of the scraper manager."""
        scraper_names = [scraper.get_site_name() for scraper in self.scrapers]
        return f"ScraperManager(scrapers={scraper_names})"
