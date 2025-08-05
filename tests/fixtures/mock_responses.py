"""Mock HTTP responses for testing."""

# Mock HTML responses for different scenarios
MOCK_SEARCH_RESULTS_SUCCESS = """
<!DOCTYPE html>
<html>
<head>
    <title>Wollplatz.de - Search Results</title>
</head>
<body>
    <div class="search-results">
        <div class="product-item">
            <a href="/product/dmc-natura-xl-cotton" class="product-link">
                <h3 class="product-title">DMC Natura XL Cotton</h3>
                <div class="product-brand">DMC</div>
                <div class="price">4,99 €</div>
            </a>
        </div>
        <div class="product-item">
            <a href="/product/drops-safran-cotton" class="product-link">
                <h3 class="product-title">Drops Safran Cotton</h3>
                <div class="product-brand">Drops</div>
                <div class="price">2,50 €</div>
            </a>
        </div>
        <div class="product-item">
            <a href="/product/drops-baby-merino-mix" class="product-link">
                <h3 class="product-title">Drops Baby Merino Mix</h3>
                <div class="product-brand">Drops</div>
                <div class="price">3,75 €</div>
            </a>
        </div>
    </div>
    <div class="pagination">
        <a href="?page=2">Next</a>
    </div>
</body>
</html>
"""

MOCK_SEARCH_RESULTS_EMPTY = """
<!DOCTYPE html>
<html>
<head>
    <title>Wollplatz.de - No Results</title>
</head>
<body>
    <div class="search-results">
        <div class="no-results">
            <p>Keine Ergebnisse für Ihre Suche gefunden.</p>
            <p>Versuchen Sie es mit anderen Suchbegriffen.</p>
        </div>
    </div>
</body>
</html>
"""

MOCK_PRODUCT_PAGE_DMC_NATURA = """
<!DOCTYPE html>
<html>
<head>
    <title>DMC Natura XL Cotton - Wollplatz.de</title>
</head>
<body>
    <div class="product-details">
        <div class="product-header">
            <h1 class="product-title">DMC Natura XL Cotton</h1>
            <div class="product-brand">DMC</div>
        </div>
        
        <div class="product-info">
            <div class="price-section">
                <span class="price current-price">4,99 €</span>
                <span class="price old-price">5,99 €</span>
            </div>
            
            <div class="availability in-stock">
                <span class="stock-status">Auf Lager</span>
                <span class="stock-count">15 Stück verfügbar</span>
            </div>
            
            <div class="product-specifications">
                <div class="spec-item">
                    <span class="spec-label">Nadelstärke:</span>
                    <span class="spec-value">6-7mm</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Material:</span>
                    <span class="spec-value">100% Baumwolle</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Lauflänge:</span>
                    <span class="spec-value">75m / 100g</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Maschenprobe:</span>
                    <span class="spec-value">13 M x 18 R = 10 x 10 cm</span>
                </div>
            </div>
        </div>
        
        <div class="product-description">
            <h3>Produktbeschreibung</h3>
            <p>DMC Natura XL ist ein weiches, natürliches Baumwollgarn...</p>
        </div>
    </div>
</body>
</html>
"""

MOCK_PRODUCT_PAGE_DROPS_SAFRAN = """
<!DOCTYPE html>
<html>
<head>
    <title>Drops Safran Cotton - Wollplatz.de</title>
</head>
<body>
    <div class="product-details">
        <div class="product-header">
            <h1 class="product-title">Drops Safran Cotton</h1>
            <div class="product-brand">Drops</div>
        </div>
        
        <div class="product-info">
            <div class="price-section">
                <span class="price current-price">2,50 €</span>
            </div>
            
            <div class="availability in-stock">
                <span class="stock-status">Sofort lieferbar</span>
            </div>
            
            <div class="product-specifications">
                <div class="spec-item">
                    <span class="spec-label">Empfohlene Nadelstärke:</span>
                    <span class="spec-value">3-4mm</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Zusammensetzung:</span>
                    <span class="spec-value">100% Baumwolle</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Gewicht:</span>
                    <span class="spec-value">50g</span>
                </div>
            </div>
        </div>
    </div>
</body>
</html>
"""

MOCK_PRODUCT_PAGE_OUT_OF_STOCK = """
<!DOCTYPE html>
<html>
<head>
    <title>Drops Baby Merino Mix - Wollplatz.de</title>
</head>
<body>
    <div class="product-details">
        <div class="product-header">
            <h1 class="product-title">Drops Baby Merino Mix</h1>
            <div class="product-brand">Drops</div>
        </div>
        
        <div class="product-info">
            <div class="price-section">
                <span class="price current-price">3,75 €</span>
            </div>
            
            <div class="availability out-of-stock">
                <span class="stock-status">Nicht verfügbar</span>
                <span class="restock-info">Voraussichtlich wieder verfügbar: Ende März</span>
            </div>
            
            <div class="product-specifications">
                <div class="spec-item">
                    <span class="spec-label">Nadelstärke:</span>
                    <span class="spec-value">3-4mm</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Material:</span>
                    <span class="spec-value">50% Merino Wolle, 50% Acryl</span>
                </div>
            </div>
        </div>
    </div>
</body>
</html>
"""

MOCK_PRODUCT_PAGE_MINIMAL_INFO = """
<!DOCTYPE html>
<html>
<head>
    <title>Basic Wool Product</title>
</head>
<body>
    <div class="product-details">
        <h1>Basic Wool</h1>
        <div class="brand">Generic Brand</div>
        <div class="price">€ 1,99</div>
    </div>
</body>
</html>
"""

MOCK_MALFORMED_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Malformed Page</title>
<body>
    <div class="product-details">
        <h1>Product with missing closing tags
        <div class="price">4,99 €
        <div class="availability">In stock
    </div>
</html>
"""

MOCK_EMPTY_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Empty Page</title>
</head>
<body>
</body>
</html>
"""

# Mock responses for different HTTP status codes
MOCK_HTTP_RESPONSES = {
    200: {
        "search_success": MOCK_SEARCH_RESULTS_SUCCESS,
        "search_empty": MOCK_SEARCH_RESULTS_EMPTY,
        "product_dmc": MOCK_PRODUCT_PAGE_DMC_NATURA,
        "product_drops": MOCK_PRODUCT_PAGE_DROPS_SAFRAN,
        "product_out_of_stock": MOCK_PRODUCT_PAGE_OUT_OF_STOCK,
        "product_minimal": MOCK_PRODUCT_PAGE_MINIMAL_INFO,
        "malformed": MOCK_MALFORMED_HTML,
        "empty": MOCK_EMPTY_HTML,
    },
    404: "<!DOCTYPE html><html><head><title>404 Not Found</title></head><body><h1>Page Not Found</h1></body></html>",
    500: "<!DOCTYPE html><html><head><title>500 Server Error</title></head><body><h1>Internal Server Error</h1></body></html>",
    429: "<!DOCTYPE html><html><head><title>429 Too Many Requests</title></head><body><h1>Rate Limited</h1></body></html>",
    503: "<!DOCTYPE html><html><head><title>503 Service Unavailable</title></head><body><h1>Service Temporarily Unavailable</h1></body></html>",
}

# Mock JSON responses (if API endpoints are added later)
MOCK_JSON_RESPONSES = {
    "search_results": {
        "results": [
            {
                "id": 1,
                "name": "DMC Natura XL",
                "brand": "DMC",
                "price": 4.99,
                "availability": "in_stock",
                "url": "/product/dmc-natura-xl",
            },
            {
                "id": 2,
                "name": "Drops Safran",
                "brand": "Drops",
                "price": 2.50,
                "availability": "in_stock",
                "url": "/product/drops-safran",
            },
        ],
        "total": 2,
        "page": 1,
        "per_page": 20,
    },
    "product_details": {
        "id": 1,
        "name": "DMC Natura XL",
        "brand": "DMC",
        "price": 4.99,
        "availability": "in_stock",
        "needle_size": "6-7mm",
        "composition": "100% Cotton",
        "weight": "100g",
        "length": "75m",
        "images": ["/images/dmc-natura-xl-1.jpg"],
        "description": "Soft natural cotton yarn perfect for baby items...",
    },
    "error_response": {
        "error": "Product not found",
        "code": 404,
        "message": "The requested product could not be found",
    },
}

# Mock response headers
MOCK_RESPONSE_HEADERS = {
    "default": {
        "Content-Type": "text/html; charset=utf-8",
        "Server": "nginx/1.18.0",
        "Cache-Control": "no-cache",
        "X-Frame-Options": "SAMEORIGIN",
    },
    "json": {
        "Content-Type": "application/json; charset=utf-8",
        "Server": "nginx/1.18.0",
        "Cache-Control": "no-cache",
    },
    "rate_limited": {
        "Content-Type": "text/html; charset=utf-8",
        "Retry-After": "60",
        "X-RateLimit-Limit": "100",
        "X-RateLimit-Remaining": "0",
    },
}
