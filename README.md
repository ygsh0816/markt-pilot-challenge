# Granny's Wool Finder

A scalable, enterprise-grade wool price comparison portal that scrapes wool information from German website wollplatz.de. Built with modern Python development practices and designed for easy extension to multiple wool retailers.

## Overview

Granny's Wool Finder is a foundational wool price comparison system that automatically extracts pricing and availability data from wollplatz.de. The application follows SOLID principles and implements a plugin-based scraper architecture that can be easily extended to support additional wool retailers while maintaining clean, testable, and well-documented code.

### Key Features

- **Automated Scraping**: Searches for 5 predefined wools (DMC Natura XL, Drops Safran, Drops Baby Merino Mix, Hahn Alpacca Speciale, Stylecraft Special double knit)
- **Comprehensive Data Extraction**: Captures price, availability, needle size, and composition information
- **Excel Export**: Saves all scraped data to a structured Excel file (`wool_data.xlsx`)
- **Extensible Architecture**: Plugin-based scraper system for easy addition of new websites
- **Robust Error Handling**: Retry mechanisms with exponential backoff and graceful error recovery
- **Professional Logging**: Comprehensive logging with multiple levels and file/console output
- **Full Test Coverage**: Unit and integration tests with mocking for reliable testing
- **Modern Development Tools**: UV package management, Ruff linting, with plans for MyPy type checking integration
- **Code Quality**: Comprehensive linting and formatting with Ruff for consistent code style

## Architecture

### High-Level System Design

```mermaid
graph TB
    A[CLI Entry Point] --> B[Scraper Manager]
    B --> C[Abstract Scraper Interface]
    C --> D[Wollplatz Scraper Implementation]
    D --> E[HTTP Requests + HTML Parsing]
    E --> F[Data Pipeline & Validation]
    F --> G[Excel Exporter]
    
    H[Configuration Manager] --> B
    I[Logger System] --> B
    I --> D
    I --> F
    
    J[Retry Handler] --> E
    K[Error Handler] --> E
    K --> F
    
    style A fill:#e1f5fe
    style B fill:#f3e5f5
    style C fill:#fff3e0
    style D fill:#e8f5e8
    style F fill:#fce4ec
    style G fill:#f1f8e9
```

### Core Components

1. **CLI Entry Point** (`main.py`): Command-line interface with comprehensive argument parsing
2. **Scraper Manager** (`scraper_manager.py`): Orchestrates scraping across multiple scrapers
3. **Abstract Scraper Interface** (`abstract_scraper.py`): Defines contracts for scraper implementations
4. **Wollplatz Scraper** (`wollplatz_scraper.py`): Concrete implementation for wollplatz.de
5. **Data Pipeline** (`data_pipeline.py`): Validates and processes extracted data
6. **Excel Exporter** (`excel_exporter.py`): Handles Excel file creation and formatting
7. **Configuration System** (`settings.py`, `wool_list.py`): Manages application settings
8. **Utility Systems**: Logging, error handling, and retry mechanisms

### Data Flow

```mermaid
sequenceDiagram
    participant CLI as CLI Interface
    participant SM as Scraper Manager
    participant WS as Wollplatz Scraper
    participant DP as Data Pipeline
    participant EE as Excel Exporter
    
    CLI->>SM: Initialize with wool list
    SM->>WS: Search for each wool
    WS->>WS: HTTP request + HTML parsing
    WS->>DP: Raw wool data
    DP->>DP: Validate & clean data
    DP->>SM: Processed WoolData objects
    SM->>EE: Export results
    EE->>EE: Create Excel file
    EE->>CLI: Export complete
```

## Quick Start

### Prerequisites

- **Python 3.9 or higher**
- **UV package manager** (for dependency management)

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd wool-price-scraper

# Install all dependencies using UV
make install
```

### Basic Usage

```bash
# Run the wool scraper with default settings
make scrape

# Run with custom output filename
uv run python -m wool_scraper.main --output my_wool_data.xlsx

# Run with debug logging
uv run python -m wool_scraper.main --log-level DEBUG

# Validate scraper connectivity only
uv run python -m wool_scraper.main --validate-only

# List all predefined wools
uv run python -m wool_scraper.main --list-wools
```

### Development Commands

```bash
# Run the complete test suite
make test

# Run tests with coverage report
make test-cov

# Check code quality (ruff + mypy)
make lint



# Format code automatically
make format

# Clean up generated files
make clean

# Complete development setup
make dev-setup
```

## Project Structure

```
wool-price-scraper/
├── pyproject.toml              # Project configuration and dependencies
├── Makefile                    # Development automation commands
├── README.md                   # This documentation
├── uv.lock                     # Dependency lock file
├── wool_scraper/               # Main application package
│   ├── __init__.py
│   ├── main.py                 # CLI entry point
│   ├── config/                 # Configuration management
│   │   ├── __init__.py
│   │   ├── settings.py         # Application settings and configs
│   │   └── wool_list.py        # Predefined wool definitions
│   ├── scrapers/               # Scraper implementations
│   │   ├── __init__.py
│   │   ├── abstract_scraper.py # Abstract scraper interface
│   │   ├── wollplatz_scraper.py # Wollplatz.de implementation
│   │   └── scraper_manager.py  # Scraper orchestration
│   ├── models/                 # Data models
│   │   ├── __init__.py
│   │   └── wool_data.py        # WoolData, ScrapingResult models
│   ├── pipeline/               # Data processing pipeline
│   │   ├── __init__.py
│   │   ├── data_pipeline.py    # Main data processing logic
│   │   └── validators.py       # Data validation functions
│   ├── exporters/              # Export functionality
│   │   ├── __init__.py
│   │   └── excel_exporter.py   # Excel export implementation
│   └── utils/                  # Utility functions
│       ├── __init__.py
│       ├── logger.py           # Logging configuration
│       ├── retry_handler.py    # Retry logic with backoff
│       └── error_handler.py    # Error categorization and handling
├── tests/                      # Test suite
│   ├── __init__.py
│   ├── conftest.py            # Pytest configuration
│   ├── unit/                  # Unit tests
│   │   ├── test_scrapers.py
│   │   ├── test_pipeline.py
│   │   ├── test_models.py
│   │   └── test_validators.py
│   ├── integration/           # Integration tests
│   │   ├── test_end_to_end.py
│   │   ├── test_excel_export.py
│   │   └── test_error_handling.py
│   └── fixtures/              # Test data and utilities
│       ├── sample_data.py
│       ├── mock_responses.py
│       └── test_utilities.py
└── logs/                      # Application logs
    └── wool_scraper.log       # Main log file
```

## Configuration

### Predefined Wools

The system scrapes these 5 predefined wools from wollplatz.de:

1. **DMC Natura XL** - 100% Cotton yarn
2. **Drops Safran** - Cotton blend yarn
3. **Drops Baby Merino Mix** - Merino wool blend
4. **Hahn Alpacca Speciale** - Alpaca blend yarn
5. **Stylecraft Special Double Knit** - Acrylic yarn

### Configuration Options

The application supports extensive configuration through command-line arguments:

```bash
# Output configuration
--output FILENAME           # Custom Excel filename
--output-dir DIRECTORY      # Custom output directory
--no-metadata              # Skip metadata sheet
--sheet-name NAME          # Custom Excel sheet name

# Scraping configuration
--max-retries N            # Maximum retry attempts (default: 3)
--timeout SECONDS          # Request timeout (default: 30)
--rate-limit-delay SECONDS # Delay between requests (default: 1.0)

# Logging configuration
--log-level LEVEL          # DEBUG, INFO, WARNING, ERROR
--log-file PATH            # Custom log file path
--console-log-level LEVEL  # Console logging level

# Operation modes
--validate-only            # Test scraper connectivity
--list-wools              # Show predefined wools
--dry-run                 # Simulate scraping without execution
--stats-only              # Show scraper statistics
```

## Development

### Technology Stack

- **Python 3.9+**: Core programming language
- **UV**: Fast Python package manager and dependency resolver
- **Requests**: HTTP library for web scraping
- **BeautifulSoup4**: HTML parsing and extraction
- **OpenPyXL**: Excel file creation and manipulation
- **Pandas**: Data manipulation and analysis
- **Pytest**: Testing framework with fixtures and mocking
- **Ruff**: Lightning-fast Python linter and formatter
- **MyPy**: Static type checking for Python
- **Scrapy**: Web scraping framework (for advanced features)

### Code Quality Standards

The project enforces strict code quality standards to ensure robustness and maintainability:

- **Linting**: Ruff checks for code style, imports, unused variables, and common programming issues
- **Code Formatting**: Automatic code formatting with Ruff for consistent style across the codebase
- **Test Coverage**: Minimum 80% test coverage requirement with comprehensive unit and integration tests
- **Documentation**: Comprehensive docstrings for all public APIs following Google/NumPy style
- **Type Hints**: Basic type annotations are used where beneficial for code clarity

### Future Enhancements

#### Static Type Checking with MyPy

For future iterations, we plan to integrate MyPy static type checking to make the codebase even more robust. This enhancement would provide:

**Development Benefits:**
- **Early Error Detection**: Catch type-related bugs during development rather than runtime
- **Better IDE Support**: Enhanced autocomplete, refactoring, and navigation in modern IDEs
- **Self-Documenting Code**: Type hints serve as inline documentation for function signatures
- **Safer Refactoring**: Type checker validates that changes don't break existing contracts
- **Team Collaboration**: Clear interfaces make it easier for multiple developers to work on the codebase

**Web Scraping Specific Benefits:**
- **Dynamic Data Handling**: Validate unpredictable HTML structures and data extraction
- **API Contract Validation**: Ensure scraped data conforms to expected models before processing
- **Error Prevention**: Catch common scraping errors like accessing non-existent dictionary keys
- **Data Pipeline Integrity**: Validate that data transformations maintain expected types

**Implementation Plan:**
```bash
# Future commands (not yet implemented)
make type-check                    # Run MyPy type checking
make lint                          # Run Ruff linting + MyPy
uv run mypy wool_scraper/          # Direct MyPy execution
```

The integration would involve:
1. Adding comprehensive type annotations throughout the codebase
2. Configuring strict MyPy settings for maximum type safety
3. Integrating type checking into the CI/CD pipeline
4. Adding type stubs for external dependencies

This enhancement would be particularly valuable for web scraping projects due to the dynamic nature of HTML parsing and data extraction, where type safety can prevent many runtime errors.

### Testing Strategy

```bash
# Run all tests
make test

# Run specific test categories
uv run pytest tests/unit/          # Unit tests only
uv run pytest tests/integration/   # Integration tests only
uv run pytest -m "not slow"       # Skip slow tests

# Run with coverage
make test-cov

# Code quality checks
make lint                          # Run Ruff linting
uv run ruff check .                # Direct Ruff linting
uv run ruff format .               # Format code with Ruff
```

**Test Categories:**
- **Unit Tests**: Test individual components in isolation with mocking
- **Integration Tests**: Test component interactions and end-to-end workflows
- **Mock Strategy**: All HTTP requests and file operations are mocked for reliability

### Adding New Scrapers

To add support for a new wool retailer website:

1. **Create Scraper Class**: Implement `AbstractScraper` interface
2. **Add Configuration**: Update wool list and settings
3. **Write Tests**: Create unit and integration tests
4. **Register Scraper**: Add to scraper manager

Example:

```python
from wool_scraper.scrapers.abstract_scraper import AbstractScraper
from wool_scraper.models import WoolData

class NewSiteScraper(AbstractScraper):
    def get_site_name(self) -> str:
        return "NewSite.com"
    
    def get_base_url(self) -> str:
        return "https://www.newsite.com"
    
    def search_wool(self, brand: str, name: str) -> List[WoolData]:
        # Implement site-specific scraping logic
        pass
```

## Error Handling

The system implements comprehensive error handling with multiple strategies:

### Error Categories

1. **Network Errors**: Connection timeouts, DNS failures, HTTP errors
2. **Parsing Errors**: HTML structure changes, missing elements
3. **Data Validation Errors**: Invalid price formats, missing required fields
4. **Rate Limiting**: HTTP 429 responses, temporary blocks

### Recovery Strategies

- **Automatic Retry**: Exponential backoff for transient failures
- **Graceful Degradation**: Continue processing other items on individual failures
- **Comprehensive Logging**: Detailed error context for troubleshooting
- **User Feedback**: Clear error messages and suggestions

### Logging

The application provides multi-level logging:

```bash
# Log levels: DEBUG, INFO, WARNING, ERROR
# Outputs: Console + File (logs/wool_scraper.log)
# Features: Timestamps, context, structured messages
```

## API Plan

Future versions will include a comprehensive REST API built with FastAPI, transforming the current file-based system into a full-featured web service.

### Planned API Architecture

```mermaid
graph TB
    A[FastAPI Application] --> B[Authentication Layer]
    B --> C[API Endpoints]
    C --> D[Service Layer]
    D --> E[Current Scraper System]
    D --> F[Database Layer]
    F --> G[PostgreSQL Database]
    
    H[Background Tasks] --> I[Celery Workers]
    I --> E
    
    J[Caching Layer] --> K[Redis Cache]
    C --> J
    
    style A fill:#e3f2fd
    style C fill:#f3e5f5
    style D fill:#e8f5e8
    style F fill:#fff3e0
    style G fill:#fce4ec
```

### Core API Features

#### 1. Scraping Operations
```python
# Trigger background scraping
POST /api/v1/scrape/trigger
{
    "wools": ["all"] | ["specific", "wool", "names"],
    "scrapers": ["all"] | ["wollplatz"],
    "priority": "normal" | "high",
    "callback_url": "https://example.com/webhook"
}

# Get scraping status
GET /api/v1/scrape/status/{job_id}
```

#### 2. Data Retrieval
```python
# Get wool data with pagination and filtering
GET /api/v1/wools?page=1&limit=50&brand=DMC&min_price=5.00

# Get specific wool details
GET /api/v1/wools/{wool_id}

# Get price history
GET /api/v1/wools/{wool_id}/price-history
```

#### 3. Management Endpoints
```python
# Health check and system status
GET /api/v1/health

# Scraper statistics and performance
GET /api/v1/scrapers/stats

# Configuration management
GET /api/v1/config
PUT /api/v1/config
```

### Database Migration Strategy

#### Phase 1: Dual-Write System
- Maintain current Excel export functionality
- Add database writes alongside Excel exports
- Implement data synchronization between Excel and database
- Validate data consistency

#### Phase 2: API-First Approach
- Implement REST API endpoints
- Add background task processing with Celery
- Implement caching layer with Redis
- Add authentication and rate limiting

#### Phase 3: Full Migration
- Migrate existing Excel data to database
- Deprecate Excel-only workflows
- Implement advanced features (webhooks, real-time updates)
- Add monitoring and alerting

### Database Schema Design

```sql
-- Core tables
CREATE TABLE wools (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    brand VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE wool_prices (
    id SERIAL PRIMARY KEY,
    wool_id INTEGER REFERENCES wools(id),
    price DECIMAL(10,2),
    availability VARCHAR(100),
    needle_size VARCHAR(50),
    composition TEXT,
    source_url TEXT,
    scraped_at TIMESTAMP DEFAULT NOW(),
    scraper_name VARCHAR(100)
);

CREATE TABLE scraping_jobs (
    id SERIAL PRIMARY KEY,
    status VARCHAR(50) NOT NULL,
    started_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP,
    total_items INTEGER,
    successful_items INTEGER,
    failed_items INTEGER,
    error_details JSONB
);
```

### Authentication & Security

- **API Keys**: Simple API key authentication for basic access
- **OAuth2**: Integration with external identity providers
- **Rate Limiting**: Per-key rate limiting with Redis backend
- **Input Validation**: Comprehensive request validation with Pydantic
- **CORS**: Configurable CORS policies for web applications

### Monitoring & Observability

- **Health Checks**: Endpoint health monitoring
- **Metrics**: Prometheus-compatible metrics export
- **Logging**: Structured JSON logging for better analysis
- **Alerting**: Integration with monitoring systems (PagerDuty, Slack)
- **Performance**: Request timing and database query optimization

### Deployment Architecture

```yaml
# Docker Compose example
version: '3.8'
services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/wooldb
      - REDIS_URL=redis://redis:6379
    depends_on:
      - db
      - redis
  
  worker:
    build: .
    command: celery worker -A wool_scraper.celery
    depends_on:
      - db
      - redis
  
  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=wooldb
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
  
  redis:
    image: redis:7-alpine
```

### Migration Timeline

- **Phase 1** (Months 1-2): Database integration and dual-write system
- **Phase 2** (Months 3-4): API development and background processing
- **Phase 3** (Months 5-6): Full migration and advanced features
- **Phase 4** (Months 7+): Monitoring, optimization, and scaling
