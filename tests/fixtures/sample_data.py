"""Sample data for testing."""

from datetime import datetime

from wool_scraper.models.wool_data import ScrapingResult, WoolData, WoolSearchQuery

# Sample wool data for testing
SAMPLE_WOOL_DATA = [
    {
        "name": "Natura XL",
        "brand": "DMC",
        "price": 4.99,
        "availability": "In stock",
        "needle_size": "6-7mm",
        "composition": "100% Cotton",
    },
    {
        "name": "Safran",
        "brand": "Drops",
        "price": 2.50,
        "availability": "In stock",
        "needle_size": "3-4mm",
        "composition": "100% Cotton",
    },
    {
        "name": "Baby Merino Mix",
        "brand": "Drops",
        "price": 3.75,
        "availability": "Out of stock",
        "needle_size": "3-4mm",
        "composition": "50% Merino, 50% Acrylic",
    },
]

# Sample WoolData objects for testing
SAMPLE_WOOL_OBJECTS = [
    WoolData(
        name="Natura XL",
        brand="DMC",
        price=4.99,
        availability="In stock",
        needle_size="6-7mm",
        composition="100% Cotton",
        source_url="https://example.com/dmc-natura-xl",
        scraped_at=datetime(2024, 1, 1, 12, 0, 0),
    ),
    WoolData(
        name="Safran",
        brand="Drops",
        price=2.50,
        availability="In stock",
        needle_size="3-4mm",
        composition="100% Cotton",
        source_url="https://example.com/drops-safran",
        scraped_at=datetime(2024, 1, 1, 12, 5, 0),
    ),
    WoolData(
        name="Baby Merino Mix",
        brand="Drops",
        price=3.75,
        availability="Out of stock",
        needle_size="3-4mm",
        composition="50% Merino, 50% Acrylic",
        source_url="https://example.com/drops-baby-merino",
        scraped_at=datetime(2024, 1, 1, 12, 10, 0),
    ),
]

# Sample search queries for testing
SAMPLE_SEARCH_QUERIES = [
    WoolSearchQuery(brand="DMC", name="Natura XL"),
    WoolSearchQuery(brand="Drops", name="Safran", search_terms=["cotton"]),
    WoolSearchQuery(brand="Drops", name="Baby Merino Mix", exact_match=True),
]

# Sample scraping result for testing
SAMPLE_SCRAPING_RESULT = ScrapingResult(
    successful_items=SAMPLE_WOOL_OBJECTS[:2],
    failed_items=[
        {
            "brand": "TestBrand",
            "name": "TestWool",
            "error": "Product not found",
            "timestamp": datetime(2024, 1, 1, 12, 15, 0),
        }
    ],
    total_processed=3,
    execution_time=45.5,
    errors=["Failed to scrape TestBrand TestWool: Product not found"],
    scraper_name="TestScraper",
)

# Mock HTML responses for testing
MOCK_HTML_RESPONSES = {
    "search_results": """
    <html>
        <body>
            <div class="search-results">
                <div class="sqr-resultItem">
                    <a href="/product/dmc-natura-xl" class="productlist-imgholder">
                        <img src="image1.jpg" alt="DMC Natura XL">
                    </a>
                    <h3>DMC Natura XL</h3>
                </div>
                <div class="sqr-resultItem">
                    <a href="/product/drops-safran" class="productlist-imgholder">
                        <img src="image2.jpg" alt="Drops Safran">
                    </a>
                    <h3>Drops Safran</h3>
                </div>
            </div>
        </body>
    </html>
    """,
    "product_page": """
    <html>
        <body>
            <div class="product-details">
                <h1 class="pageheadertitle">DMC Natura XL</h1>
                <span class="price">4,99 €</span>
                <div class="availability">lagernd</div>
                <table>
                    <tr>
                        <td>Marke</td>
                        <td>DMC</td>
                    </tr>
                    <tr>
                        <td>Nadelstärke</td>
                        <td>6-7mm</td>
                    </tr>
                    <tr>
                        <td>Zusammenstellung</td>
                        <td>100% Baumwolle</td>
                    </tr>
                </table>
            </div>
        </body>
    </html>
    """,
    "empty_search": """
    <html>
        <body>
            <div class="search-results">
                <p>Keine Ergebnisse gefunden</p>
            </div>
        </body>
    </html>
    """,
}

# Price test cases for validation
PRICE_TEST_CASES = [
    ("4,99 €", 4.99),
    ("€ 12.50", 12.50),
    ("2,50 EUR", 2.50),
    ("EUR 15.99", 15.99),
    ("10.99", 10.99),
    ("7,25", 7.25),
    ("invalid", None),
    ("", None),
    ("€€€", None),
    ("-5.99", None),  # Negative price should be invalid
]

# Availability test cases for validation
AVAILABILITY_TEST_CASES = [
    ("Auf Lager", "In stock"),
    ("verfügbar", "In stock"),
    ("sofort lieferbar", "In stock"),
    ("nicht verfügbar", "Out of stock"),
    ("ausverkauft", "Out of stock"),
    ("In stock", "In stock"),
    ("Out of stock", "Out of stock"),
    ("wenige verfügbar", "Limited stock"),
    ("", "Unknown"),
]

# Composition test cases for validation
COMPOSITION_TEST_CASES = [
    ("100% Baumwolle", "100% Cotton"),
    ("50% Wolle, 50% Acryl", "50% Wool, 50% Acrylic"),
    ("100% cotton", "100% Cotton"),
    ("Material: 75% Merino, 25% Seide", "75% Merino Wool, 25% Silk"),
    ("", "Unknown"),
]

# Needle size test cases for validation
NEEDLE_SIZE_TEST_CASES = [
    ("6-7mm", "6-7mm"),
    ("Nadelstärke: 4mm", "4mm"),
    ("3,5mm", "3.5mm"),
    ("needle size: 5-6mm", "5-6mm"),
    ("", "Unknown"),
]
