"""Wollplatz.de scraper implementation."""

import logging
import re
from typing import List, Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from ..models import WoolData
from ..utils.error_handler import ErrorHandler
from ..utils.retry_handler import NETWORK_RETRY_CONFIG, RetryHandler
from .abstract_scraper import AbstractScraper


class WollplatzScraper(AbstractScraper):
    """Concrete implementation for wollplatz.de scraping.

    This scraper implements the AbstractScraper interface specifically for
    wollplatz.de website. It handles search functionality, HTML parsing,
    and data extraction for wool products.
    """

    def __init__(self):
        """Initialize the Wollplatz scraper with configuration."""
        self.base_url = "https://www.wollplatz.de"
        # Configure session with appropriate headers
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                "Accept-Language": "de-DE,de;q=0.9,en-US;q=0.8,en;q=0.7",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "none",
                "Sec-Fetch-User": "?1",
                "Cache-Control": "max-age=0",
            }
        )

        # Initialize retry handler with network-specific configuration
        self.retry_handler = RetryHandler(**NETWORK_RETRY_CONFIG)
        self.error_handler = ErrorHandler()
        self.logger = logging.getLogger(__name__)

        # Timeout configuration
        self.timeout = 30

        self.logger.info(f"Initialized {self.get_site_name()} scraper")

    def get_site_name(self) -> str:
        """Return the human-readable name of the website being scraped."""
        return "Wollplatz.de"

    def get_base_url(self) -> str:
        """Return the base URL of the website being scraped."""
        return self.base_url

    def search_wool(self, brand: str, name: str) -> List[WoolData]:
        """Search for a specific wool by brand and name.

        Args:
            brand: The brand name to search for (e.g., "DMC")
            name: The wool name to search for (e.g., "Natura XL")

        Returns:
            List of WoolData objects representing found wools
        """
        self.logger.info(f"Searching for wool: {brand} {name}")

        try:
            # Construct search query
            search_query = f"{brand} {name}".strip()

            # Perform search with retry logic
            search_results = self._perform_search_with_retry(search_query)

            if not search_results:
                self.logger.warning(f"No search results found for: {search_query}")
                return []

            # Extract wool data from search results
            wool_data_list = []
            for result_url in search_results[
                :1
            ]:  # Only try the first result for exact matches
                try:
                    wool_data = self._extract_wool_data_with_retry(
                        result_url, brand, name
                    )
                    if wool_data and self._is_matching_wool(wool_data, brand, name):
                        wool_data_list.append(wool_data)
                        self.logger.info(
                            f"Successfully extracted data for {brand} {name}"
                        )
                    else:
                        self.logger.debug(
                            f"Skipping non-matching result from {result_url}"
                        )
                except Exception as e:
                    self.error_handler.handle_error(
                        e,
                        {"url": result_url, "brand": brand, "name": name},
                        "extract_wool_data",
                    )
                    continue

            self.logger.info(
                f"Found {len(wool_data_list)} wool products for {brand} {name}"
            )
            return wool_data_list

        except Exception as e:
            self.error_handler.handle_error(
                e, {"brand": brand, "name": name}, "search_wool"
            )
            return []

    def _perform_search_with_retry(self, search_query: str) -> List[str]:
        """Perform search with retry logic and return product URLs.

        Args:
            search_query: The search query string

        Returns:
            List of product URLs found
        """
        try:
            return self.retry_handler.retry_with_backoff(
                self._perform_search,
                search_query,
                retryable_exceptions=(
                    requests.exceptions.RequestException,
                    requests.exceptions.HTTPError,
                    requests.exceptions.ConnectionError,
                    requests.exceptions.Timeout,
                ),
            )
        except Exception as e:
            self.logger.error(f"Failed to perform search after retries: {str(e)}")
            return []

    def _perform_search(self, search_query: str) -> List[str]:
        """Perform the actual search request using hash-based URL format.

        Args:
            search_query: The search query string

        Returns:
            List of product URLs found

        Raises:
            requests.HTTPError: For HTTP errors (4xx, 5xx)
            requests.RequestException: For other network-related errors
        """
        # URL encode the search query
        encoded_query = requests.utils.quote(search_query)
        search_url = f"{self.base_url}/#sqr:(q[{encoded_query}])"

        self.logger.debug(f"Using search URL: {search_url}")

        try:
            # Fetch search results page
            response = self.session.get(search_url, timeout=self.timeout)
            if response.status_code >= 400:
                self.logger.warning(
                    f"HTTP {response.status_code} error from {search_url}"
                )
                raise requests.HTTPError(
                    f"HTTP {response.status_code}", response=response
                )

            # Parse search results
            soup = BeautifulSoup(response.content, "html.parser")
            product_urls = self._extract_product_urls_from_search(soup)

            if not product_urls:
                self.logger.warning(f"No search results found at URL: {search_url}")

            return product_urls

        except requests.exceptions.HTTPError as e:
            self.logger.warning(f"HTTP error during search: {str(e)}")
            raise  # Re-raise to trigger retry
        except requests.exceptions.RequestException as e:
            self.logger.warning(f"Network error during search: {str(e)}")
            raise  # Re-raise to trigger retry
        except Exception as e:
            self.logger.error(f"Unexpected error during search: {str(e)}")
            raise

    def _extract_product_urls_from_search(self, soup: BeautifulSoup) -> List[str]:
        """Extract product URLs from search results page using specific Wollplatz selectors.

        Args:
            soup: BeautifulSoup object of the search results page

        Returns:
            List of absolute product URLs
        """
        product_urls = []

        try:
            # Use specific Wollplatz selectors
            product_items = soup.select("div.sqr-resultItem")
            self.logger.debug(f"Found {len(product_items)} product items")

            for item in product_items:
                # Extract product link using the specific selector
                link = item.select_one("a.productlist-imgholder")
                if link:
                    href = link.get("href")
                    if href:
                        # Convert relative URLs to absolute
                        if href.startswith("/"):
                            absolute_url = urljoin(self.base_url, href)
                        elif href.startswith("http"):
                            absolute_url = href
                        else:
                            continue

                        # Avoid duplicates
                        if absolute_url not in product_urls:
                            product_urls.append(absolute_url)

            # Limit results to avoid overwhelming the system
            if len(product_urls) > 10:
                product_urls = product_urls[:10]
                self.logger.debug("Limited search results to first 10 products")

            self.logger.debug(f"Extracted {len(product_urls)} product URLs")

        except Exception as e:
            self.error_handler.handle_parsing_error(
                e, str(soup)[:500] if soup else None, "product URL extraction"
            )

        return product_urls

    def _extract_wool_data_with_retry(
        self, url: str, brand: str, name: str
    ) -> Optional[WoolData]:
        """Extract wool data from product page with retry logic.

        Args:
            url: Product page URL
            brand: Expected brand name
            name: Expected wool name

        Returns:
            WoolData object if extraction successful, None otherwise
        """

        def _extract_data() -> Optional[WoolData]:
            return self._extract_wool_data(url, brand, name)

        try:
            return self.retry_handler.retry_with_backoff(
                _extract_data,
                retryable_exceptions=(
                    requests.RequestException,
                    ConnectionError,
                    TimeoutError,
                ),
            )
        except Exception as e:
            self.logger.error(
                f"Failed to extract wool data from {url} after retries: {str(e)}"
            )
            return None

    def _extract_wool_data(self, url: str, brand: str, name: str) -> Optional[WoolData]:
        """Extract wool data from a product page using specific Wollplatz selectors.

        Args:
            url: Product page URL
            brand: Expected brand name
            name: Expected wool name

        Returns:
            WoolData object if extraction successful, None otherwise
        """
        self.logger.debug(f"Extracting wool data from: {url}")

        try:
            # Fetch product page
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()

            # Parse HTML
            soup = BeautifulSoup(response.content, "html.parser")

            # Initialize data with defaults
            extracted_name = "N/A"
            extracted_brand = "N/A"
            price = None
            availability = False
            needle_size = None
            composition = None

            # Extract product name using specific selector
            name_element = soup.select_one("h1.pageheadertitle")
            if name_element:
                extracted_name = name_element.get_text(strip=True)

            # Extract price using specific selector
            price_element = soup.select_one("span.price")
            if price_element:
                price_str = price_element.get_text(strip=True)
                if price_str:
                    price_str = price_str.replace(",", ".").replace("€", "").strip()
                    try:
                        price = float(price_str) if price_str else None
                    except ValueError:
                        price = None

            # Extract availability using specific selector
            availability_element = soup.select_one("div.availability")
            if availability_element:
                availability_text = availability_element.get_text(strip=True).lower()
                availability = (
                    "lagernd" in availability_text
                    or "auf lager" in availability_text
                    or "in stock" in availability_text
                )

            # Extract data from product details table
            table_div = soup.select_one("div.product-details table")
            if table_div:
                for row in table_div.select("tr"):
                    cols = row.select("td")
                    if len(cols) < 2:
                        continue

                    key = cols[0].get_text(strip=True)
                    value = cols[1].get_text(strip=True)

                    if key == "Nadelstärke":
                        needle_size = self._parse_needle_size(value)
                    elif key == "Zusammenstellung":
                        composition = self._parse_composition(value)
                    elif key == "Marke":
                        extracted_brand = value

            # Use expected values as fallback
            if extracted_name == "N/A":
                extracted_name = name
            if extracted_brand == "N/A":
                extracted_brand = brand

            # Convert availability boolean to string
            availability_str = "In stock" if availability else "Out of stock"

            # Create WoolData object
            wool_data = WoolData(
                name=extracted_name,
                brand=extracted_brand,
                price=price,
                availability=availability_str,
                needle_size=needle_size,
                composition=composition,
                source_url=url,
            )

            self.logger.debug(f"Successfully extracted wool data: {wool_data}")
            return wool_data

        except Exception as e:
            self.error_handler.handle_error(
                e, {"url": url, "brand": brand, "name": name}, "extract_wool_data"
            )
            return None

    def _parse_needle_size(self, needle_size_str: str) -> Optional[str]:
        """Parse needle size from string format.

        Args:
            needle_size_str: Raw needle size string

        Returns:
            Parsed needle size as string with 'mm' suffix, or None
        """
        if not needle_size_str:
            return None

        match = re.search(r"(\d[\d,\.]*)\s*mm", needle_size_str)
        if match:
            size_str = match.group(1).replace(",", ".")
            try:
                size = float(size_str)
                return f"{size}mm"
            except ValueError:
                return None
        return None

    def _parse_composition(self, composition_raw: str) -> Optional[str]:
        """Parse composition from raw string format.

        Args:
            composition_raw: Raw composition string

        Returns:
            Formatted composition string, or None
        """
        if not composition_raw:
            return None

        composition_parts = []

        # Split by common separators
        parts = re.split(r"[;,]\s*|\s+and\s+", composition_raw)

        for part in parts:
            part = part.strip()
            if not part:
                continue

            # Match percentage and material pattern
            match = re.match(r"(\d+)%\s*(.*)", part)
            if match:
                percentage = match.group(1)
                material = match.group(2).strip()
                composition_parts.append(f"{percentage}% {material}")
            else:
                # If no percentage found, add as-is
                composition_parts.append(part)

        if composition_parts:
            return ", ".join(composition_parts)

        return composition_raw.strip() if composition_raw else None

    def _is_matching_wool(self, wool_data: WoolData, brand: str, name: str) -> bool:
        """Check if the wool data matches the requested brand and name.

        Args:
            wool_data: WoolData object to check
            brand: Expected brand name
            name: Expected wool name

        Returns:
            True if the wool matches the expected brand and name
        """
        wool_brand = wool_data.brand.lower().strip()
        wool_name = wool_data.name.lower().strip()
        expected_brand = brand.lower().strip()
        expected_name = name.lower().strip()

        # Check if brand matches exactly and name contains the expected name
        return wool_brand == expected_brand and expected_name in wool_name
