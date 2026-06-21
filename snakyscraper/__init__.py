"""
SnakyScraper — a lightweight, Pythonic HTML & metadata scraping toolkit.

    from snakyscraper import SnakyScraper

    scraper = SnakyScraper("https://example.com")
    print(scraper.title())

See the project README for full documentation, or `core.py` for the
implementation of :class:`SnakyScraper`.
"""

from ._version import __version__
from .core import SnakyScraper
from .exceptions import (
    FetchError,
    HTTPStatusError,
    InvalidURLError,
    ParseError,
    SnakyScraperError,
)

__all__ = [
    "SnakyScraper",
    "SnakyScraperError",
    "InvalidURLError",
    "FetchError",
    "HTTPStatusError",
    "ParseError",
    "__version__",
]
