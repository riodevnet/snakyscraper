"""
Custom exception types used across SnakyScraper.

Keeping these separate from :mod:`snakyscraper.core` makes it possible to
``except`` specific failure modes (network vs. validation vs. parsing)
without having to inspect error strings.
"""

from __future__ import annotations


class SnakyScraperError(Exception):
    """Base class for all exceptions raised by SnakyScraper."""


class InvalidURLError(SnakyScraperError):
    """Raised when the URL given to :class:`SnakyScraper` is malformed.

    A URL is considered invalid if it is empty, not a string, or missing
    a scheme (``http://``/``https://``) or network location.
    """


class FetchError(SnakyScraperError):
    """Raised when the HTTP request to the target URL fails.

    This wraps the underlying :mod:`requests` exception (timeouts,
    connection errors, DNS failures, etc.) so callers only need to
    handle one exception type.
    """


class HTTPStatusError(FetchError):
    """Raised when the server responds with a 4xx/5xx HTTP status code.

    Attributes
    ----------
    status_code:
        The HTTP status code returned by the server.
    """

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class ParseError(SnakyScraperError):
    """Raised when the fetched content could not be parsed as HTML."""
