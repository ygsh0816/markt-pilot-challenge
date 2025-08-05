"""Predefined wool definitions for scraping."""

from typing import Any, Dict, List

# Predefined wools to search for as specified in requirements
PREDEFINED_WOOLS: List[Dict[str, Any]] = [
    {
        "brand": "DMC",
        "name": "Natura XL",
        "search_terms": ["DMC Natura XL", "Natura XL DMC"],
    },
    {
        "brand": "Drops",
        "name": "Safran",
        "search_terms": ["Drops Safran", "Safran Drops"],
    },
    {
        "brand": "Drops",
        "name": "Baby Merino Mix",
        "search_terms": ["Drops Baby Merino Mix", "Baby Merino Mix Drops"],
    },
    {
        "brand": "Hahn",
        "name": "Alpacca Speciale",
        "search_terms": ["Hahn Alpacca Speciale", "Alpacca Speciale Hahn"],
    },
    {
        "brand": "Stylecraft",
        "name": "Special double knit",
        "search_terms": [
            "Stylecraft Special double knit",
            "Special double knit Stylecraft",
        ],
    },
]


def get_wool_list() -> List[Dict[str, Any]]:
    """
    Get the list of predefined wools to scrape.

    Returns:
        List of wool dictionaries with brand, name, and search terms.
    """
    return PREDEFINED_WOOLS.copy()


def get_wool_by_brand(brand: str) -> List[Dict[str, Any]]:
    """
    Get wools filtered by brand.

    Args:
        brand: The brand name to filter by.

    Returns:
        List of wool dictionaries matching the brand.
    """
    return [wool for wool in PREDEFINED_WOOLS if wool["brand"].lower() == brand.lower()]


def get_wool_count() -> int:
    """
    Get the total number of predefined wools.

    Returns:
        Total count of predefined wools.
    """
    return len(PREDEFINED_WOOLS)
