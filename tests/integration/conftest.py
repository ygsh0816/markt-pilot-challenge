"""Shared fixtures for integration tests."""

import pytest
import responses
from urllib.parse import quote


@pytest.fixture(scope="session")
def mock_responses():
    """Provide pre-configured mock responses for all integration tests."""
    with responses.RequestsMock(assert_all_requests_are_fired=False) as rsps:
        # Common search response with proper URL encoding
        query = quote("DMC Natura XL")
        rsps.add(
            responses.GET,
            f"https://www.wollplatz.de/#sqr:(q[{query}])",
            body='<html><div class="search-results"><div class="product-item"><h3>DMC Natura XL</h3><a class="productlist-imgholder" href="/product/dmc-natura-xl"></a></div></div></html>',
            status=200,
        )

        # Common test endpoint for error handling
        rsps.add(
            responses.GET,
            "https://www.wollplatz.de/test",
            body='{"success": true}',
            status=200,
        )

        # Product page response
        rsps.add(
            responses.GET,
            "https://www.wollplatz.de/product/dmc-natura-xl",
            body='<html><div class="product-details"><h1 class="pageheadertitle">DMC Natura XL</h1><span class="price">4.99€</span><div class="availability">auf Lager</div></div></html>',
            status=200,
        )

        yield rsps
