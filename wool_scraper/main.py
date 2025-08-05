#!/usr/bin/env python3
"""
Main CLI entry point for Granny's Wool Finder.

This module provides the command-line interface for running the wool scraper,
integrating all components into a unified execution flow with comprehensive
argument parsing and configuration options.
"""

import argparse
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

from wool_scraper.config.settings import (
    DEFAULT_EXPORT_CONFIG,
    DEFAULT_LOGGING_CONFIG,
    DEFAULT_SCRAPER_CONFIG,
    ExportConfig,
    LoggingConfig,
    ScraperConfig,
)
from wool_scraper.config.wool_list import get_wool_count, get_wool_list
from wool_scraper.exporters.excel_exporter import ExcelExporter
from wool_scraper.models.wool_data import ScrapingResult
from wool_scraper.scrapers.scraper_manager import ScraperManager
from wool_scraper.utils.logger import get_logger, setup_logging


class ApplicationState:
    """Manages application state and cleanup resources."""

    def __init__(self):
        """Initialize application state."""
        self.initialized = False
        self.start_time = None
        self.logger = None
        self.scraper_manager = None
        self.exporter = None
        self.temp_files = []
        self.error_count = 0
        self.warning_count = 0

    def add_temp_file(self, filepath: str) -> None:
        """Add a temporary file for cleanup."""
        self.temp_files.append(filepath)

    def cleanup_temp_files(self) -> None:
        """Clean up temporary files."""
        for filepath in self.temp_files:
            try:
                Path(filepath).unlink(missing_ok=True)
                if self.logger:
                    self.logger.debug(f"Cleaned up temp file: {filepath}")
            except Exception as e:
                if self.logger:
                    self.logger.warning(f"Failed to cleanup temp file {filepath}: {e}")

    def increment_error(self) -> None:
        """Increment error counter."""
        self.error_count += 1

    def increment_warning(self) -> None:
        """Increment warning counter."""
        self.warning_count += 1


class WoolScraperCLI:
    """Command-line interface for the wool scraper application."""

    def __init__(self):
        """Initialize the CLI application."""
        self.app_state = ApplicationState()
        self.config_validation_errors = []

    def create_argument_parser(self) -> argparse.ArgumentParser:
        """
        Create and configure the argument parser.

        Returns:
            Configured ArgumentParser instance.
        """
        parser = argparse.ArgumentParser(
            prog="wool-scraper",
            description="Granny's Wool Finder - Scrape wool prices from German retailers",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Examples:
  %(prog)s                          # Run with default settings
  %(prog)s --output my_wool_data.xlsx  # Custom output filename
  %(prog)s --log-level DEBUG        # Enable debug logging
  %(prog)s --no-metadata           # Skip metadata in Excel export
  %(prog)s --validate-only         # Only validate scraper connectivity
            """,
        )

        # Output configuration
        output_group = parser.add_argument_group("Output Options")
        output_group.add_argument(
            "-o",
            "--output",
            type=str,
            default=DEFAULT_EXPORT_CONFIG.output_filename,
            help=f"Output Excel filename (default: {DEFAULT_EXPORT_CONFIG.output_filename})",
        )
        output_group.add_argument(
            "--output-dir",
            type=str,
            default=DEFAULT_EXPORT_CONFIG.output_directory,
            help=f"Output directory (default: {DEFAULT_EXPORT_CONFIG.output_directory})",
        )
        output_group.add_argument(
            "--no-metadata",
            action="store_true",
            help="Skip metadata sheet in Excel export",
        )
        output_group.add_argument(
            "--sheet-name",
            type=str,
            default=DEFAULT_EXPORT_CONFIG.sheet_name,
            help=f"Excel sheet name (default: {DEFAULT_EXPORT_CONFIG.sheet_name})",
        )

        # Scraping configuration
        scraping_group = parser.add_argument_group("Scraping Options")
        scraping_group.add_argument(
            "--max-retries",
            type=int,
            default=DEFAULT_SCRAPER_CONFIG.max_retries,
            help=f"Maximum retry attempts (default: {DEFAULT_SCRAPER_CONFIG.max_retries})",
        )
        scraping_group.add_argument(
            "--timeout",
            type=int,
            default=DEFAULT_SCRAPER_CONFIG.timeout,
            help=f"Request timeout in seconds (default: {DEFAULT_SCRAPER_CONFIG.timeout})",
        )
        scraping_group.add_argument(
            "--rate-limit-delay",
            type=float,
            default=DEFAULT_SCRAPER_CONFIG.rate_limit_delay,
            help=f"Delay between requests in seconds (default: {DEFAULT_SCRAPER_CONFIG.rate_limit_delay})",
        )

        # Logging configuration
        logging_group = parser.add_argument_group("Logging Options")
        logging_group.add_argument(
            "--log-level",
            choices=["DEBUG", "INFO", "WARNING", "ERROR"],
            default=DEFAULT_LOGGING_CONFIG.log_level,
            help=f"Logging level (default: {DEFAULT_LOGGING_CONFIG.log_level})",
        )
        logging_group.add_argument(
            "--log-file",
            type=str,
            default=DEFAULT_LOGGING_CONFIG.log_file,
            help=f"Log file path (default: {DEFAULT_LOGGING_CONFIG.log_file})",
        )
        logging_group.add_argument(
            "--console-log-level",
            choices=["DEBUG", "INFO", "WARNING", "ERROR"],
            default=DEFAULT_LOGGING_CONFIG.console_log_level,
            help=f"Console logging level (default: {DEFAULT_LOGGING_CONFIG.console_log_level})",
        )

        # Operation modes
        mode_group = parser.add_argument_group("Operation Modes")
        mode_group.add_argument(
            "--validate-only",
            action="store_true",
            help="Only validate scraper connectivity without scraping",
        )
        mode_group.add_argument(
            "--list-wools", action="store_true", help="List predefined wools and exit"
        )
        mode_group.add_argument(
            "--stats-only", action="store_true", help="Show scraper statistics and exit"
        )

        # Development options
        dev_group = parser.add_argument_group("Development Options")
        dev_group.add_argument(
            "--dry-run",
            action="store_true",
            help="Perform a dry run without actual scraping",
        )
        dev_group.add_argument(
            "--verbose",
            action="store_true",
            help="Enable verbose output (equivalent to --log-level DEBUG)",
        )
        dev_group.add_argument(
            "--quiet", action="store_true", help="Suppress console output except errors"
        )

        return parser

    def parse_arguments(self, args: Optional[list] = None) -> argparse.Namespace:
        """
        Parse command line arguments.

        Args:
            args: Optional list of arguments. Uses sys.argv if None.

        Returns:
            Parsed arguments namespace.
        """
        parser = self.create_argument_parser()
        parsed_args = parser.parse_args(args)

        # Handle conflicting options
        if parsed_args.verbose and parsed_args.quiet:
            parser.error("--verbose and --quiet cannot be used together")

        # Adjust log levels based on verbose/quiet flags
        if parsed_args.verbose:
            parsed_args.log_level = "DEBUG"
            parsed_args.console_log_level = "DEBUG"
        elif parsed_args.quiet:
            parsed_args.console_log_level = "ERROR"

        return parsed_args

    def create_configurations(
        self, args: argparse.Namespace
    ) -> tuple[ScraperConfig, ExportConfig, LoggingConfig]:
        """
        Create configuration objects from parsed arguments.

        Args:
            args: Parsed command line arguments.

        Returns:
            Tuple of (ScraperConfig, ExportConfig, LoggingConfig).
        """
        scraper_config = ScraperConfig(
            max_retries=args.max_retries,
            timeout=args.timeout,
            rate_limit_delay=args.rate_limit_delay,
            retry_delay=DEFAULT_SCRAPER_CONFIG.retry_delay,
            user_agent=DEFAULT_SCRAPER_CONFIG.user_agent,
            base_delay=DEFAULT_SCRAPER_CONFIG.base_delay,
        )

        export_config = ExportConfig(
            output_filename=args.output,
            output_directory=args.output_dir,
            include_metadata=not args.no_metadata,
            sheet_name=args.sheet_name,
            metadata_sheet_name=DEFAULT_EXPORT_CONFIG.metadata_sheet_name,
            include_timestamps=DEFAULT_EXPORT_CONFIG.include_timestamps,
            include_source_info=DEFAULT_EXPORT_CONFIG.include_source_info,
            include_statistics=DEFAULT_EXPORT_CONFIG.include_statistics,
            auto_adjust_columns=DEFAULT_EXPORT_CONFIG.auto_adjust_columns,
            currency_symbol=DEFAULT_EXPORT_CONFIG.currency_symbol,
        )

        logging_config = LoggingConfig(
            log_level=args.log_level,
            log_file=args.log_file,
            console_log_level=args.console_log_level,
            file_log_level=DEFAULT_LOGGING_CONFIG.file_log_level,
            max_log_size=DEFAULT_LOGGING_CONFIG.max_log_size,
            backup_count=DEFAULT_LOGGING_CONFIG.backup_count,
        )

        return scraper_config, export_config, logging_config

    def validate_configuration(self, args: argparse.Namespace) -> bool:
        """
        Validate configuration parameters.

        Args:
            args: Parsed command line arguments.

        Returns:
            True if configuration is valid, False otherwise.
        """
        self.config_validation_errors = []

        # Validate output directory
        output_dir = Path(args.output_dir)
        if not output_dir.exists():
            try:
                output_dir.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                self.config_validation_errors.append(
                    f"Cannot create output directory {output_dir}: {e}"
                )
        elif not output_dir.is_dir():
            self.config_validation_errors.append(
                f"Output path {output_dir} is not a directory"
            )

        # Validate log file directory
        log_file = Path(args.log_file)
        log_dir = log_file.parent
        if not log_dir.exists():
            try:
                log_dir.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                self.config_validation_errors.append(
                    f"Cannot create log directory {log_dir}: {e}"
                )

        # Validate numeric parameters
        if args.max_retries < 0:
            self.config_validation_errors.append("Max retries must be non-negative")

        if args.timeout <= 0:
            self.config_validation_errors.append("Timeout must be positive")

        if args.rate_limit_delay < 0:
            self.config_validation_errors.append(
                "Rate limit delay must be non-negative"
            )

        # Validate output filename
        if not args.output.endswith(".xlsx"):
            self.config_validation_errors.append(
                "Output filename must have .xlsx extension"
            )

        return len(self.config_validation_errors) == 0

    def initialize_application(self, args: argparse.Namespace) -> bool:
        """
        Initialize the application with configurations.

        Args:
            args: Parsed command line arguments.

        Returns:
            True if initialization successful, False otherwise.
        """
        try:
            self.app_state.start_time = time.time()

            # Validate configuration first
            if not self.validate_configuration(args):
                for error in self.config_validation_errors:
                    print(f"CONFIG ERROR: {error}", file=sys.stderr)
                return False

            # Create configurations
            scraper_config, export_config, logging_config = self.create_configurations(
                args
            )

            # Setup logging
            setup_logging(logging_config)
            self.app_state.logger = get_logger(__name__)

            # Log startup information
            self.app_state.logger.info("=" * 60)
            self.app_state.logger.info("Granny's Wool Finder - Starting Up")
            self.app_state.logger.info("=" * 60)
            self.app_state.logger.info("Version: 1.0.0")
            self.app_state.logger.info(f"Python: {sys.version}")
            self.app_state.logger.info(f"Working directory: {Path.cwd()}")
            self.app_state.logger.info(f"Log level: {logging_config.log_level}")
            self.app_state.logger.info(f"Log file: {logging_config.log_file}")
            self.app_state.logger.info(f"Output file: {export_config.output_filename}")
            self.app_state.logger.info(
                f"Output directory: {export_config.output_directory}"
            )
            self.app_state.logger.info(f"Max retries: {scraper_config.max_retries}")
            self.app_state.logger.info(f"Timeout: {scraper_config.timeout}s")
            self.app_state.logger.info(
                f"Rate limit delay: {scraper_config.rate_limit_delay}s"
            )

            # Initialize components
            self.app_state.logger.info("Initializing scraper manager...")
            self.app_state.scraper_manager = ScraperManager()

            self.app_state.logger.info("Initializing Excel exporter...")
            self.app_state.exporter = ExcelExporter(export_config)

            # Validate system requirements
            self._validate_system_requirements()

            self.app_state.initialized = True
            self.app_state.logger.info("Application initialized successfully")
            return True

        except Exception as e:
            if self.app_state.logger:
                self.app_state.logger.error(f"Failed to initialize application: {e}")
                self.app_state.increment_error()
            else:
                print(f"ERROR: Failed to initialize application: {e}", file=sys.stderr)
            return False

    def _validate_system_requirements(self) -> None:
        """Validate system requirements and dependencies."""
        try:
            # Check required modules
            import openpyxl
            import pandas
            import requests

            self.app_state.logger.debug("All required dependencies are available")

            # Check disk space (basic check)
            output_dir = Path(self.app_state.exporter.config.output_directory)
            if output_dir.exists():
                stat = output_dir.stat()
                self.app_state.logger.debug(
                    f"Output directory accessible: {output_dir}"
                )

        except ImportError as e:
            self.app_state.logger.warning(f"Missing optional dependency: {e}")
            self.app_state.increment_warning()
        except Exception as e:
            self.app_state.logger.warning(f"System validation warning: {e}")
            self.app_state.increment_warning()

    def list_predefined_wools(self) -> None:
        """List all predefined wools and exit."""
        print("\nPredefined Wools for Scraping:")
        print("=" * 40)

        wools = get_wool_list()
        for i, wool in enumerate(wools, 1):
            print(f"{i}. {wool['brand']} - {wool['name']}")
            if wool.get("search_terms"):
                print(f"   Search terms: {', '.join(wool['search_terms'])}")

        print(f"\nTotal: {get_wool_count()} wools")

    def validate_scrapers_only(self) -> int:
        """
        Validate scraper connectivity only.

        Returns:
            Exit code (0 for success, 1 for failure).
        """
        self.app_state.logger.info("Validating scraper connectivity...")

        validation_results = self.app_state.scraper_manager.validate_scrapers()

        print("\nScraper Validation Results:")
        print("=" * 30)

        all_valid = True
        for scraper_name, is_valid in validation_results.items():
            status = "✓ PASS" if is_valid else "✗ FAIL"
            print(f"{scraper_name}: {status}")
            if not is_valid:
                all_valid = False
                self.app_state.increment_error()

        if all_valid:
            self.app_state.logger.info("All scrapers validated successfully")
            print("\n✓ All scrapers are accessible")
            return 0
        else:
            self.app_state.logger.warning("Some scrapers failed validation")
            self.app_state.increment_warning()
            print("\n✗ Some scrapers are not accessible")
            return 1

    def show_scraper_statistics(self) -> None:
        """Show scraper statistics and exit."""
        stats = self.app_state.scraper_manager.get_scraping_statistics()

        print("\nScraper Statistics:")
        print("=" * 20)
        print(f"Registered scrapers: {stats['registered_scrapers']}")

        print("\nScraper Details:")
        for scraper in stats["scraper_details"]:
            print(f"  • {scraper['site_name']}")
            print(f"    URL: {scraper['base_url']}")
            print(f"    Class: {scraper['class_name']}")
            print(f"    Features: {', '.join(scraper['supported_features'])}")

        if stats["error_summary"]:
            print("\nError Summary:")
            for category, count in stats["error_summary"].items():
                print(f"  {category}: {count}")

    def perform_dry_run(self) -> int:
        """
        Perform a dry run without actual scraping.

        Returns:
            Exit code (0 for success).
        """
        self.app_state.logger.info("Performing dry run...")

        wools = get_wool_list()
        scrapers = self.app_state.scraper_manager.get_registered_scrapers()

        print("\nDry Run Summary:")
        print(f"  Wools to scrape: {len(wools)}")
        print(f"  Available scrapers: {len(scrapers)}")
        print(f"  Total operations: {len(wools) * len(scrapers)}")

        print("\nWould scrape:")
        for wool in wools:
            print(f"  • {wool['brand']} - {wool['name']}")

        print("\nUsing scrapers:")
        for scraper in scrapers:
            print(f"  • {scraper['site_name']} ({scraper['base_url']})")

        self.app_state.logger.info("Dry run completed")
        return 0

    def run_scraping_process(self) -> tuple[ScrapingResult, int]:
        """
        Run the main scraping process.

        Returns:
            Tuple of (ScrapingResult, exit_code).
        """
        self.app_state.logger.info("Starting wool scraping process...")

        # Get wool list
        wool_list = get_wool_list()
        self.app_state.logger.info(f"Loaded {len(wool_list)} predefined wools")

        # Log wool details
        for wool in wool_list:
            self.app_state.logger.debug(
                f"Will scrape: {wool['brand']} - {wool['name']}"
            )

        # Perform scraping
        result = self.app_state.scraper_manager.scrape_all_wools(wool_list)

        # Update application state counters
        self.app_state.error_count += len(result.failed_items)
        if len(result.failed_items) > 0:
            self.app_state.increment_warning()

        # Log results
        self.app_state.logger.info(
            f"Scraping completed in {result.execution_time:.2f}s"
        )
        self.app_state.logger.info(f"Successful items: {len(result.successful_items)}")
        self.app_state.logger.info(f"Failed items: {len(result.failed_items)}")
        self.app_state.logger.info(f"Success rate: {result.success_rate:.1f}%")

        # Log detailed results
        if result.successful_items:
            self.app_state.logger.info("Successfully scraped wools:")
            for wool in result.successful_items:
                price_str = f"€{wool.price:.2f}" if wool.price else "N/A"
                self.app_state.logger.info(
                    f"  • {wool.brand} {wool.name} - {price_str}"
                )

        if result.failed_items:
            self.app_state.logger.warning("Failed to scrape:")
            for failed in result.failed_items:
                self.app_state.logger.warning(
                    f"  • {failed.get('brand', 'Unknown')} {failed.get('name', 'Unknown')}: {failed.get('error', 'Unknown error')}"
                )

        # Determine exit code based on results
        if len(result.successful_items) == 0:
            self.app_state.logger.error("No wool data was successfully scraped")
            self.app_state.increment_error()
            return result, 1
        elif len(result.failed_items) > 0:
            self.app_state.logger.warning(
                f"{len(result.failed_items)} items failed to scrape"
            )
            return result, 0  # Partial success is still success
        else:
            self.app_state.logger.info("All items scraped successfully")
            return result, 0

    def export_results(self, result: ScrapingResult) -> bool:
        """
        Export scraping results to Excel.

        Args:
            result: ScrapingResult to export.

        Returns:
            True if export successful, False otherwise.
        """
        try:
            if not result.successful_items:
                self.app_state.logger.warning("No successful items to export")
                # Still create an empty file with metadata
                output_path = self.app_state.exporter.export_scraping_result(result)
            else:
                self.app_state.logger.info(
                    f"Exporting {len(result.successful_items)} items to Excel..."
                )
                output_path = self.app_state.exporter.export_scraping_result(result)

            self.app_state.logger.info(f"Export completed: {output_path}")

            # Verify file was created
            if Path(output_path).exists():
                file_size = Path(output_path).stat().st_size
                self.app_state.logger.info(f"Export file size: {file_size:,} bytes")

                # Add to temp files for potential cleanup
                self.app_state.add_temp_file(output_path)
                return True
            else:
                self.app_state.logger.error("Export file was not created")
                self.app_state.increment_error()
                return False

        except Exception as e:
            self.app_state.logger.error(f"Export failed: {e}")
            self.app_state.increment_error()
            return False

    def generate_execution_statistics(self) -> Dict[str, Any]:
        """
        Generate comprehensive execution statistics.

        Returns:
            Dictionary containing execution statistics.
        """
        execution_time = (
            time.time() - self.app_state.start_time if self.app_state.start_time else 0
        )

        stats = {
            "execution_time": execution_time,
            "initialized": self.app_state.initialized,
            "error_count": self.app_state.error_count,
            "warning_count": self.app_state.warning_count,
            "temp_files_created": len(self.app_state.temp_files),
            "python_version": sys.version,
            "working_directory": str(Path.cwd()),
        }

        # Add scraper statistics if available
        if self.app_state.scraper_manager:
            try:
                scraper_stats = self.app_state.scraper_manager.get_scraping_statistics()
                stats.update(
                    {
                        "registered_scrapers": scraper_stats.get(
                            "registered_scrapers", 0
                        ),
                        "scraper_error_summary": scraper_stats.get("error_summary", {}),
                    }
                )
            except Exception:
                pass  # Ignore errors during cleanup

        return stats

    def cleanup_application(self) -> None:
        """Perform comprehensive application cleanup."""
        try:
            if self.app_state.logger:
                # Generate and log final statistics
                stats = self.generate_execution_statistics()

                self.app_state.logger.info("=" * 60)
                self.app_state.logger.info("APPLICATION SHUTDOWN")
                self.app_state.logger.info("=" * 60)
                self.app_state.logger.info(
                    f"Total execution time: {stats['execution_time']:.2f}s"
                )
                self.app_state.logger.info(
                    f"Application initialized: {stats['initialized']}"
                )
                self.app_state.logger.info(f"Total errors: {stats['error_count']}")
                self.app_state.logger.info(f"Total warnings: {stats['warning_count']}")
                self.app_state.logger.info(
                    f"Temp files created: {stats['temp_files_created']}"
                )

                if stats.get("registered_scrapers"):
                    self.app_state.logger.info(
                        f"Scrapers used: {stats['registered_scrapers']}"
                    )

                # Log scraper error summary if available
                if stats.get("scraper_error_summary"):
                    self.app_state.logger.info("Scraper error summary:")
                    for category, count in stats["scraper_error_summary"].items():
                        self.app_state.logger.info(f"  {category}: {count}")

                # Clean up temporary files if needed (optional)
                # self.app_state.cleanup_temp_files()

                self.app_state.logger.info("Application shutdown complete")
                self.app_state.logger.info("=" * 60)

        except Exception as e:
            # Ensure cleanup doesn't fail the application
            if self.app_state.logger:
                self.app_state.logger.error(f"Error during cleanup: {e}")
            else:
                print(f"Cleanup error: {e}", file=sys.stderr)

    def run(self, args: Optional[list] = None) -> int:
        """
        Main entry point for the CLI application.

        Args:
            args: Optional command line arguments. Uses sys.argv if None.

        Returns:
            Exit code (0 for success, non-zero for failure).
        """
        exit_code = 0

        try:
            # Parse arguments
            parsed_args = self.parse_arguments(args)

            # Handle special modes that don't require full initialization
            if parsed_args.list_wools:
                self.list_predefined_wools()
                return 0

            # Initialize application
            if not self.initialize_application(parsed_args):
                return 1

            # Handle other special modes
            if parsed_args.stats_only:
                self.show_scraper_statistics()
                return 0

            if parsed_args.validate_only:
                return self.validate_scrapers_only()

            if parsed_args.dry_run:
                return self.perform_dry_run()

            # Run main scraping process
            result, scraping_exit_code = self.run_scraping_process()
            exit_code = scraping_exit_code

            # Export results
            if not self.export_results(result):
                exit_code = 1

            # Print summary to console
            self.print_execution_summary(result)

        except KeyboardInterrupt:
            if self.app_state.logger:
                self.app_state.logger.info("Process interrupted by user")
            else:
                print("\nProcess interrupted by user", file=sys.stderr)
            exit_code = 130  # Standard exit code for SIGINT

        except Exception as e:
            if self.app_state.logger:
                self.app_state.logger.error(f"Unexpected error: {e}")
                self.app_state.increment_error()
            else:
                print(f"ERROR: {e}", file=sys.stderr)
            exit_code = 1

        finally:
            self.cleanup_application()

        return exit_code

    def print_execution_summary(self, result: ScrapingResult) -> None:
        """
        Print comprehensive execution summary to console.

        Args:
            result: ScrapingResult to summarize.
        """
        # Get application statistics
        app_stats = self.generate_execution_statistics()

        print("\n" + "=" * 60)
        print("GRANNY'S WOOL FINDER - EXECUTION SUMMARY")
        print("=" * 60)

        # Basic execution info
        print(f"Execution time: {app_stats['execution_time']:.2f}s")
        print(f"Application errors: {app_stats['error_count']}")
        print(f"Application warnings: {app_stats['warning_count']}")

        # Scraping results
        print("\nSCRAPING RESULTS:")
        print(f"  Total items processed: {result.total_processed}")
        print(f"  Successful items: {len(result.successful_items)}")
        print(f"  Failed items: {len(result.failed_items)}")
        print(f"  Success rate: {result.success_rate:.1f}%")
        print(f"  Scraping time: {result.execution_time:.2f}s")

        # Successful items details
        if result.successful_items:
            print("\nSUCCESSFULLY SCRAPED WOOLS:")

            # Calculate price statistics
            prices = [
                wool.price for wool in result.successful_items if wool.price is not None
            ]
            if prices:
                avg_price = sum(prices) / len(prices)
                min_price = min(prices)
                max_price = max(prices)
                print(
                    f"  Price range: €{min_price:.2f} - €{max_price:.2f} (avg: €{avg_price:.2f})"
                )

            # Show individual items
            for wool in result.successful_items[:5]:  # Show first 5
                price_str = f"€{wool.price:.2f}" if wool.price else "N/A"
                availability = wool.availability or "Unknown"
                print(f"  • {wool.brand} {wool.name} - {price_str} ({availability})")

            if len(result.successful_items) > 5:
                print(f"  ... and {len(result.successful_items) - 5} more items")

        # Failed items details
        if result.failed_items:
            print("\nFAILED ITEMS:")
            for failed in result.failed_items[:3]:  # Show first 3
                brand = failed.get("brand", "Unknown")
                name = failed.get("name", "Unknown")
                error = failed.get("error", "Unknown error")
                print(f"  • {brand} {name}: {error}")

            if len(result.failed_items) > 3:
                print(f"  ... and {len(result.failed_items) - 3} more failures")

        # Export information
        if self.app_state.exporter:
            export_config = self.app_state.exporter.config
            output_path = (
                Path(export_config.output_directory) / export_config.output_filename
            )
            if output_path.exists():
                file_size = output_path.stat().st_size
                print("\nEXPORT INFORMATION:")
                print(f"  Output file: {output_path}")
                print(f"  File size: {file_size:,} bytes")
                print(f"  Includes metadata: {export_config.include_metadata}")

        # Scraper information
        if app_stats.get("registered_scrapers"):
            print("\nSCRAPER INFORMATION:")
            print(f"  Registered scrapers: {app_stats['registered_scrapers']}")

            if app_stats.get("scraper_error_summary"):
                print("  Scraper errors:")
                for category, count in app_stats["scraper_error_summary"].items():
                    print(f"    {category}: {count}")

        # Final status
        print("\n" + "=" * 60)
        if result.successful_items:
            if result.failed_items:
                print("STATUS: PARTIAL SUCCESS - Some items failed to scrape")
            else:
                print("STATUS: SUCCESS - All items scraped successfully")
        else:
            print("STATUS: FAILURE - No items were successfully scraped")

        print("=" * 60)


def main() -> int:
    """
    Main entry point for the application.

    Returns:
        Exit code (0 for success, non-zero for failure).
    """
    cli = WoolScraperCLI()
    return cli.run()


if __name__ == "__main__":
    sys.exit(main())
