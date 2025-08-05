"""Data models for wool scraper application."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class WoolData:
    """Primary data model for wool information.

    This dataclass represents a single wool product with all its attributes
    extracted from a wool retailer website.

    Attributes:
        name: The name of the wool product
        brand: The brand/manufacturer of the wool
        price: The price as a numerical value (e.g., 2.99), None if not available
        availability: Availability status (e.g., "In stock", "Out of stock")
        needle_size: Recommended needle size information
        composition: Material composition (e.g., "100% cotton")
        source_url: URL where the data was scraped from
        scraped_at: Timestamp when the data was scraped
    """

    name: str
    brand: str
    price: Optional[float] = None
    availability: Optional[str] = None
    needle_size: Optional[str] = None
    composition: Optional[str] = None
    source_url: Optional[str] = None
    scraped_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self) -> None:
        """Validate data after initialization."""
        if not self.name or not self.name.strip():
            raise ValueError("Wool name cannot be empty")
        if not self.brand or not self.brand.strip():
            raise ValueError("Wool brand cannot be empty")
        # Only validate numeric prices - string prices will be validated by pipeline
        if (
            self.price is not None
            and isinstance(self.price, (int, float))
            and self.price < 0
        ):
            raise ValueError("Price cannot be negative")


@dataclass
class ScrapingResult:
    """Container for scraping operation results.

    This dataclass encapsulates the results of a scraping operation,
    including successful items, failures, and metadata about the operation.

    Attributes:
        successful_items: List of successfully scraped WoolData items
        failed_items: List of items that failed to scrape with error details
        total_processed: Total number of items attempted to process
        execution_time: Time taken for the scraping operation in seconds
        errors: List of error messages encountered during scraping
        scraper_name: Name of the scraper that produced these results
    """

    successful_items: List[WoolData] = field(default_factory=list)
    failed_items: List[Dict[str, Any]] = field(default_factory=list)
    total_processed: int = 0
    execution_time: float = 0.0
    errors: List[str] = field(default_factory=list)
    scraper_name: str = ""

    @property
    def success_rate(self) -> float:
        """Calculate the success rate as a percentage."""
        if self.total_processed == 0:
            return 0.0
        return (len(self.successful_items) / self.total_processed) * 100

    @property
    def failure_count(self) -> int:
        """Get the number of failed items."""
        return len(self.failed_items)

    def add_successful_item(self, item: WoolData) -> None:
        """Add a successfully scraped item."""
        self.successful_items.append(item)

    def add_failed_item(self, brand: str, name: str, error: str) -> None:
        """Add a failed item with error details."""
        self.failed_items.append(
            {"brand": brand, "name": name, "error": error, "timestamp": datetime.now()}
        )
        self.errors.append(f"Failed to scrape {brand} {name}: {error}")


@dataclass
class WoolSearchQuery:
    """Search query parameters for wool lookup.

    This dataclass represents the search parameters used to find
    a specific wool on a retailer website.

    Attributes:
        brand: The brand name to search for
        name: The wool name to search for
        search_terms: Additional search terms to improve matching
        exact_match: Whether to require exact matching of brand and name
    """

    brand: str
    name: str
    search_terms: List[str] = field(default_factory=list)
    exact_match: bool = False

    def __post_init__(self) -> None:
        """Validate search query after initialization."""
        if not self.brand or not self.brand.strip():
            raise ValueError("Brand cannot be empty")
        if not self.name or not self.name.strip():
            raise ValueError("Name cannot be empty")

    @property
    def full_search_term(self) -> str:
        """Generate a full search term combining brand, name, and additional terms."""
        terms = [self.brand, self.name] + self.search_terms
        return " ".join(term.strip() for term in terms if term.strip())

    def to_dict(self) -> Dict[str, Any]:
        """Convert the search query to a dictionary."""
        return {
            "brand": self.brand,
            "name": self.name,
            "search_terms": self.search_terms,
            "exact_match": self.exact_match,
            "full_search_term": self.full_search_term,
        }
