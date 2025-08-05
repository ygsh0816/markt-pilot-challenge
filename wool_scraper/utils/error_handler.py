"""Error handling strategies and categorization system."""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from requests.exceptions import (
    ConnectionError,
    HTTPError,
    RequestException,
    Timeout,
    TooManyRedirects,
)

from .logger import log_extraction_error, log_network_error
from .retry_handler import NETWORK_RETRY_CONFIG, RATE_LIMIT_RETRY_CONFIG, RetryHandler


class ErrorCategory(Enum):
    """Categories of errors that can occur during scraping."""

    NETWORK = "network"
    PARSING = "parsing"
    VALIDATION = "validation"
    RATE_LIMITING = "rate_limiting"
    CONFIGURATION = "configuration"
    UNKNOWN = "unknown"


class ErrorSeverity(Enum):
    """Severity levels for errors."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ErrorContext:
    """Context information for error handling."""

    category: ErrorCategory
    severity: ErrorSeverity
    message: str
    original_exception: Optional[Exception] = None
    timestamp: datetime = field(default_factory=datetime.now)
    retry_count: int = 0
    max_retries: int = 0
    additional_info: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert error context to dictionary for logging."""
        return {
            "category": self.category.value,
            "severity": self.severity.value,
            "message": self.message,
            "exception_type": type(self.original_exception).__name__
            if self.original_exception
            else None,
            "exception_message": str(self.original_exception)
            if self.original_exception
            else None,
            "timestamp": self.timestamp.isoformat(),
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
            "additional_info": self.additional_info,
        }


class ErrorHandler:
    """Comprehensive error handling with categorization and recovery strategies."""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.error_history: List[ErrorContext] = []
        self.retry_handlers = {
            ErrorCategory.NETWORK: RetryHandler(**NETWORK_RETRY_CONFIG),
            ErrorCategory.RATE_LIMITING: RetryHandler(**RATE_LIMIT_RETRY_CONFIG),
            ErrorCategory.PARSING: RetryHandler(max_retries=2, base_delay=0.5),
        }

    def categorize_error(self, exception: Exception) -> ErrorCategory:
        """
        Categorize an exception into predefined error categories.

        Args:
            exception: The exception to categorize

        Returns:
            ErrorCategory enum value
        """
        # Check for network-related errors first
        if isinstance(exception, (ConnectionError, Timeout, TooManyRedirects)):
            return ErrorCategory.NETWORK

        if isinstance(exception, HTTPError):
            if hasattr(exception, "response") and exception.response is not None:
                status_code = exception.response.status_code
                if status_code == 429:  # Too Many Requests
                    return ErrorCategory.RATE_LIMITING
                if 500 <= status_code < 600:
                    return ErrorCategory.NETWORK
                if 400 <= status_code < 500:
                    return ErrorCategory.VALIDATION
            return ErrorCategory.NETWORK

        if isinstance(exception, RequestException):
            return ErrorCategory.NETWORK

        # Check for parsing-related errors
        if isinstance(exception, (ValueError, TypeError, AttributeError)):
            # These often occur during HTML parsing or data extraction
            return ErrorCategory.PARSING

        if isinstance(exception, (KeyError, IndexError)):
            # These typically occur during data extraction
            return ErrorCategory.PARSING

        # Default to unknown for unrecognized errors
        return ErrorCategory.UNKNOWN

    def _categorize_error(self, exception: Exception) -> str:
        """Private method for error categorization (returns string for backward compatibility).

        Args:
            exception: The exception to categorize

        Returns:
            str: Error category as string
        """
        category = self.categorize_error(exception)
        return category.value

    def determine_severity(
        self, category: ErrorCategory, exception: Exception
    ) -> ErrorSeverity:
        """
        Determine the severity of an error based on its category and type.

        Args:
            category: Error category
            exception: The original exception

        Returns:
            ErrorSeverity enum value
        """
        if category == ErrorCategory.NETWORK:
            if isinstance(exception, (ConnectionError, Timeout)):
                return ErrorSeverity.MEDIUM
            if isinstance(exception, HTTPError):
                if hasattr(exception, "response") and exception.response is not None:
                    status_code = exception.response.status_code
                    if status_code >= 500:
                        return ErrorSeverity.HIGH
                    if status_code >= 400:
                        return ErrorSeverity.MEDIUM
                return ErrorSeverity.MEDIUM
            return ErrorSeverity.MEDIUM

        if category == ErrorCategory.RATE_LIMITING:
            return ErrorSeverity.LOW  # Expected and recoverable

        if category == ErrorCategory.PARSING:
            return ErrorSeverity.MEDIUM  # May indicate site changes

        if category == ErrorCategory.VALIDATION:
            return ErrorSeverity.LOW  # Data quality issue

        if category == ErrorCategory.CONFIGURATION:
            return ErrorSeverity.CRITICAL  # System misconfiguration

        # Default severity for unknown errors
        return ErrorSeverity.HIGH  # Unknown errors are concerning

    def handle_error(
        self,
        exception: Exception,
        context_info: Optional[Dict[str, Any]] = None,
        operation_name: str = "unknown_operation",
    ) -> ErrorContext:
        """
        Handle an error with appropriate categorization and logging.

        Args:
            exception: The exception that occurred
            context_info: Additional context information
            operation_name: Name of the operation that failed

        Returns:
            ErrorContext with categorization and handling information
        """
        category = self.categorize_error(exception)
        severity = self.determine_severity(category, exception)

        error_context = ErrorContext(
            category=category,
            severity=severity,
            message=f"Error in {operation_name}: {str(exception)}",
            original_exception=exception,
            additional_info=context_info or {},
        )

        # Add to error history
        self.error_history.append(error_context)

        # Log the error with appropriate level
        self._log_error(error_context, operation_name)

        return error_context

    def _log_error(self, error_context: ErrorContext, operation_name: str):
        """Log error with appropriate level based on severity."""
        log_data = error_context.to_dict()

        if error_context.severity == ErrorSeverity.CRITICAL:
            self.logger.critical(
                f"CRITICAL ERROR in {operation_name}: {error_context.message}",
                extra={"error_context": log_data},
            )
        elif error_context.severity == ErrorSeverity.HIGH:
            self.logger.error(
                f"HIGH SEVERITY ERROR in {operation_name}: {error_context.message}",
                extra={"error_context": log_data},
            )
        elif error_context.severity == ErrorSeverity.MEDIUM:
            self.logger.warning(
                f"MEDIUM SEVERITY ERROR in {operation_name}: {error_context.message}",
                extra={"error_context": log_data},
            )
        else:  # LOW severity
            self.logger.info(
                f"LOW SEVERITY ERROR in {operation_name}: {error_context.message}",
                extra={"error_context": log_data},
            )

    def should_retry(self, error_context: ErrorContext) -> bool:
        """
        Determine if an operation should be retried based on error context.

        Args:
            error_context: Error context information

        Returns:
            True if the operation should be retried
        """
        # Don't retry critical errors or configuration errors
        if error_context.severity == ErrorSeverity.CRITICAL:
            return False

        if error_context.category == ErrorCategory.CONFIGURATION:
            return False

        # Check if we have a retry handler for this category
        return error_context.category in self.retry_handlers

    def get_retry_handler(self, category: ErrorCategory) -> Optional[RetryHandler]:
        """Get the appropriate retry handler for an error category."""
        return self.retry_handlers.get(category)

    def handle_network_error(
        self,
        exception: Exception,
        url: str,
        method: str = "GET",
        additional_context: Optional[Dict[str, Any]] = None,
    ) -> ErrorContext:
        """
        Specialized handler for network-related errors.

        Args:
            exception: Network exception
            url: URL that caused the error
            method: HTTP method used
            additional_context: Additional context information

        Returns:
            ErrorContext for the network error
        """
        context_info = {"url": url, "method": method, "error_type": "network"}

        if additional_context:
            context_info.update(additional_context)

        error_context = self.handle_error(
            exception, context_info, f"network_request_{method.lower()}"
        )

        # Additional network-specific logging
        log_network_error(self.logger, f"Network error for {url}", exception)

        return error_context

    def handle_parsing_error(
        self,
        exception: Exception,
        html_content: Optional[str] = None,
        selector: Optional[str] = None,
        additional_context: Optional[Dict[str, Any]] = None,
    ) -> ErrorContext:
        """
        Specialized handler for HTML parsing errors.

        Args:
            exception: Parsing exception
            html_content: HTML content being parsed (truncated for logging)
            selector: CSS/XPath selector that failed
            additional_context: Additional context information

        Returns:
            ErrorContext for the parsing error
        """
        context_info = {
            "error_type": "parsing",
            "selector": selector,
            "html_length": len(html_content) if html_content else 0,
            "html_preview": html_content[:200] + "..."
            if html_content and len(html_content) > 200
            else html_content,
        }

        if additional_context:
            context_info.update(additional_context)

        error_context = self.handle_error(exception, context_info, "html_parsing")

        # Additional parsing-specific logging
        log_extraction_error(
            self.logger,
            f"Parsing error with selector '{selector}'"
            if selector
            else "Parsing error",
            exception,
        )

        return error_context

    def handle_rate_limit_error(
        self,
        exception: Exception,
        retry_after: Optional[int] = None,
        additional_context: Optional[Dict[str, Any]] = None,
    ) -> ErrorContext:
        """
        Specialized handler for rate limiting errors.

        Args:
            exception: Rate limiting exception
            retry_after: Seconds to wait before retrying (from Retry-After header)
            additional_context: Additional context information

        Returns:
            ErrorContext for the rate limiting error
        """
        context_info = {
            "error_type": "rate_limiting",
            "retry_after": retry_after,
            "recommended_delay": retry_after or 60,
        }

        if additional_context:
            context_info.update(additional_context)

        error_context = self.handle_error(
            exception, context_info, "rate_limit_exceeded"
        )

        # Log rate limiting with specific guidance
        self.logger.warning(
            f"Rate limit exceeded. Recommended wait time: {retry_after or 60} seconds"
        )

        return error_context

    def get_error_summary(self) -> Dict[str, Any]:
        """
        Get a summary of all errors encountered.

        Returns:
            Dictionary with error statistics and summaries
        """
        if not self.error_history:
            return {"total_errors": 0, "categories": {}, "severities": {}}

        category_counts = {}
        severity_counts = {}

        for error in self.error_history:
            category_counts[error.category.value] = (
                category_counts.get(error.category.value, 0) + 1
            )
            severity_counts[error.severity.value] = (
                severity_counts.get(error.severity.value, 0) + 1
            )

        return {
            "total_errors": len(self.error_history),
            "categories": category_counts,
            "severities": severity_counts,
            "most_recent_error": self.error_history[-1].to_dict()
            if self.error_history
            else None,
        }

    def clear_error_history(self):
        """Clear the error history."""
        self.error_history.clear()


# Global error handler instance
_global_error_handler = None


def get_error_handler() -> ErrorHandler:
    """Get the global error handler instance."""
    global _global_error_handler
    if _global_error_handler is None:
        _global_error_handler = ErrorHandler()
    return _global_error_handler


def handle_graceful_error(
    exception: Exception,
    operation_name: str = "unknown_operation",
    context_info: Optional[Dict[str, Any]] = None,
    continue_on_error: bool = True,
) -> Optional[ErrorContext]:
    """
    Handle an error gracefully with the global error handler.

    Args:
        exception: The exception that occurred
        operation_name: Name of the operation that failed
        context_info: Additional context information
        continue_on_error: Whether to continue execution or re-raise

    Returns:
        ErrorContext if continue_on_error is True, None if re-raised

    Raises:
        The original exception if continue_on_error is False and error is critical
    """
    error_handler = get_error_handler()
    error_context = error_handler.handle_error(exception, context_info, operation_name)

    if not continue_on_error or error_context.severity == ErrorSeverity.CRITICAL:
        raise exception

    return error_context
