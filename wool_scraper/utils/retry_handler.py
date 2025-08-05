"""Retry handler with exponential backoff for network operations."""

import logging
import random
import time
from functools import wraps
from typing import Any, Callable, Tuple

from .logger import log_network_error, log_retry_attempt


class RetryError(Exception):
    """Exception raised when all retry attempts are exhausted."""

    def __init__(self, message: str, original_exception: Exception, attempts: int):
        super().__init__(message)
        self.original_exception = original_exception
        self.attempts = attempts


class RetryHandler:
    """Handles retry logic with exponential backoff for network operations."""

    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        backoff_factor: float = 2.0,
        jitter: bool = True,
    ):
        """
        Initialize retry handler with configurable parameters.

        Args:
            max_retries: Maximum number of retry attempts
            base_delay: Initial delay between retries in seconds
            max_delay: Maximum delay between retries in seconds
            backoff_factor: Multiplier for exponential backoff
            jitter: Whether to add random jitter to delays
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.backoff_factor = backoff_factor
        self.jitter = jitter
        self.logger = logging.getLogger(__name__)

    def _calculate_delay(self, attempt: int) -> float:
        """
        Calculate delay for the given attempt using exponential backoff.

        Args:
            attempt: Current attempt number (0-based)

        Returns:
            Delay in seconds
        """
        delay = self.base_delay * (self.backoff_factor**attempt)
        delay = min(delay, self.max_delay)

        if self.jitter:
            # Add random jitter (±25% of the delay)
            jitter_range = delay * 0.25
            delay += random.uniform(-jitter_range, jitter_range)
            delay = max(0, delay)  # Ensure delay is not negative

        return delay

    def retry_with_backoff(
        self,
        func: Callable,
        *args,
        retryable_exceptions: Tuple[type[Exception], ...] = (Exception,),
        **kwargs,
    ) -> Any:
        """
        Execute function with retry logic and exponential backoff.

        Args:
            func: Function to execute
            *args: Positional arguments for the function
            retryable_exceptions: Tuple of exception types that should trigger retries
            **kwargs: Keyword arguments for the function

        Returns:
            Result of the function call

        Raises:
            RetryError: When all retry attempts are exhausted
        """
        last_exception = None

        for attempt in range(self.max_retries + 1):  # +1 for initial attempt
            try:
                if attempt > 0:
                    delay = self._calculate_delay(attempt - 1)
                    log_retry_attempt(
                        self.logger,
                        attempt,
                        self.max_retries,
                        delay,
                    )
                    time.sleep(delay)

                result = func(*args, **kwargs)

                if attempt > 0:
                    self.logger.info(
                        f"Function {func.__name__} succeeded after {attempt} retries"
                    )

                return result

            except retryable_exceptions as e:
                last_exception = e

                if attempt == self.max_retries:
                    # Final attempt failed
                    error_msg = (
                        f"Function {func.__name__} failed after {self.max_retries} retries. "
                        f"Last error: {str(e)}"
                    )
                    log_network_error(self.logger, error_msg, e)
                    raise RetryError(error_msg, e, attempt + 1)

                # Log the error but continue retrying
                self.logger.warning(
                    f"Attempt {attempt + 1}/{self.max_retries + 1} failed for "
                    f"{func.__name__}: {str(e)}"
                )

            except Exception as e:
                # Non-retryable exception
                error_msg = f"Non-retryable error in {func.__name__}: {str(e)}"
                log_network_error(self.logger, error_msg, e)
                raise e

        # This should never be reached, but just in case
        raise RetryError(
            f"Unexpected error in retry logic for {func.__name__}",
            last_exception or Exception("Unknown error"),
            self.max_retries + 1,
        )


def retry_on_failure(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    backoff_factor: float = 2.0,
    jitter: bool = True,
    retryable_exceptions: tuple[type[Exception], ...] = (Exception,),
):
    """
    Decorator for automatic retry with exponential backoff.

    Args:
        max_retries: Maximum number of retry attempts
        base_delay: Initial delay between retries in seconds
        max_delay: Maximum delay between retries in seconds
        backoff_factor: Multiplier for exponential backoff
        jitter: Whether to add random jitter to delays
        retryable_exceptions: Tuple of exception types that should trigger retries

    Returns:
        Decorated function with retry logic
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            retry_handler = RetryHandler(
                max_retries=max_retries,
                base_delay=base_delay,
                max_delay=max_delay,
                backoff_factor=backoff_factor,
                jitter=jitter,
            )
            return retry_handler.retry_with_backoff(
                func, *args, retryable_exceptions=retryable_exceptions, **kwargs
            )

        return wrapper

    return decorator


# Common retry configurations for different scenarios
NETWORK_RETRY_CONFIG = {
    "max_retries": 5,  # Increased from 3
    "base_delay": 1.0,
    "max_delay": 30.0,
    "backoff_factor": 2.0,
    "jitter": True,
}

RATE_LIMIT_RETRY_CONFIG = {
    "max_retries": 5,
    "base_delay": 2.0,
    "max_delay": 120.0,
    "backoff_factor": 2.5,
    "jitter": True,
}

PARSING_RETRY_CONFIG = {
    "max_retries": 2,
    "base_delay": 0.5,
    "max_delay": 5.0,
    "backoff_factor": 2.0,
    "jitter": False,
}
