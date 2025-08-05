"""Integration tests for error handling and retry mechanisms."""

import pytest
import responses
from unittest.mock import Mock, patch
from requests.exceptions import ConnectionError, Timeout

from wool_scraper.scrapers.wollplatz_scraper import WollplatzScraper
from wool_scraper.utils.error_handler import ErrorHandler, ErrorCategory
from wool_scraper.utils.retry_handler import RetryHandler, RetryError


@pytest.mark.integration
class TestErrorHandlingIntegration:
    """Integration tests for error handling across components."""

    @pytest.fixture(autouse=True)
    def setup(self, retry_handler, mock_responses):
        """Set up test fixtures."""
        self.scraper = WollplatzScraper()
        self.error_handler = ErrorHandler()
        self.retry_handler = retry_handler
        self.test_url = "https://www.wollplatz.de/test"

    @responses.activate
    def test_network_error_retry_integration(self):
        """Test network error handling with retry mechanism."""
        # Add failing response first, then success
        responses.add(
            responses.GET,
            self.test_url,
            status=500,
            body="Server Error",
        )
        responses.add(
            responses.GET,
            self.test_url,
            status=200,
            json={"success": True},
        )

        result = self.scraper.validate_connection()
        assert result is False  # Should handle error gracefully

    @patch("wool_scraper.utils.retry_handler.time.sleep")
    def test_retry_handler_exponential_backoff(self, mock_sleep):
        """Test retry handler exponential backoff timing."""

        def failing_function():
            raise ConnectionError("Test failure")

        try:
            self.retry_handler.retry_with_backoff(
                failing_function, retryable_exceptions=(ConnectionError,)
            )
        except RetryError as e:
            # Verify backoff was used correctly
            assert mock_sleep.call_count == self.retry_handler.max_retries
            delays = [call[0][0] for call in mock_sleep.call_args_list]
            assert all(delays[i] <= delays[i + 1] for i in range(len(delays) - 1))
        else:
            pytest.fail("Expected RetryError")

    def test_error_handler_categorization(self):
        """Test error handler properly categorizes errors."""
        # Test network error
        error = ConnectionError("Connection refused")  # Using requests.ConnectionError
        category = self.error_handler.categorize_error(error)
        assert isinstance(category, ErrorCategory)
        assert category == ErrorCategory.NETWORK

        # Test timeout error
        error = Timeout("Request timed out")  # Using requests.Timeout
        category = self.error_handler.categorize_error(error)
        assert category == ErrorCategory.NETWORK

        # Test parsing error
        error = ValueError("Invalid data format")
        category = self.error_handler.categorize_error(error)
        assert category == ErrorCategory.PARSING

        # Test unknown error
        error = Exception("Unknown error")
        category = self.error_handler.categorize_error(error)
        assert category == ErrorCategory.UNKNOWN


@pytest.mark.integration
class TestRetryMechanismIntegration:
    """Integration tests specifically for retry mechanisms."""

    def setup_method(self):
        """Set up test fixtures."""
        self.retry_handler = RetryHandler(max_retries=2, base_delay=0.01)

    def test_retry_success_after_failure(self):
        """Test successful retry after initial failure."""
        call_count = 0

        def sometimes_failing_function():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise Exception("Temporary failure")
            return "success"

        result = self.retry_handler.retry_with_backoff(
            sometimes_failing_function, retryable_exceptions=(Exception,)
        )

        assert result == "success"
        assert call_count == 2

    def test_retry_exhaustion(self):
        """Test behavior when all retries are exhausted."""

        def always_failing_function():
            raise Exception("Always fails")

        try:
            self.retry_handler.retry_with_backoff(
                always_failing_function, retryable_exceptions=(Exception,)
            )
        except RetryError as e:
            assert (
                str(e)
                == "Function always_failing_function failed after 2 retries. Last error: Always fails"
            )
        else:
            pytest.fail("Expected RetryError")

    def test_non_retryable_exception(self):
        """Test that non-retryable exceptions are not retried."""
        call_count = 0

        def function_with_non_retryable_error():
            nonlocal call_count
            call_count += 1
            raise ValueError("Non-retryable error")

        with pytest.raises(ValueError) as excinfo:
            self.retry_handler.retry_with_backoff(
                function_with_non_retryable_error,
                retryable_exceptions=(ConnectionError,),  # ValueError not in list
            )

        assert str(excinfo.value) == "Non-retryable error"
        assert call_count == 1  # Should not retry
