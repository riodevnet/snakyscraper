"""
Core scraping engine for SnakyScraper.

This module contains the :class:`SnakyScraper` class — the single public
entry point of the library. Everything here is intentionally
dependency-light (``requests`` + ``BeautifulSoup``) so the library stays
easy to vendor, audit, and extend.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Union
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from bs4.element import Tag

from .exceptions import FetchError, HTTPStatusError, InvalidURLError, ParseError

#: Default User-Agent. Many sites silently reject (or serve degraded HTML
#: to) the bare "python-requests/X.Y" UA that requests sends by default.
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (compatible; SnakyScraper/1.1; "
    "+https://github.com/ioodev/snakyscraper)"
)

DEFAULT_TIMEOUT = 10


def _as_str(value: Any) -> Optional[str]:
    """Normalize a BeautifulSoup attribute value to ``str | None``.

    bs4 types tag attribute values as ``str | list[str] | None`` because
    a few HTML attributes (like ``class``) are multi-valued. The
    attributes SnakyScraper reads (``content``, ``href``, ``charset``,
    ...) are always single-valued in practice; this helper joins the
    rare list case defensively instead of letting it leak out as a
    surprising type.
    """
    if value is None:
        return None
    if isinstance(value, list):
        return " ".join(value)
    return str(value)


class SnakyScraper:
    """A lightweight, Pythonic HTML/metadata scraper.

    Parameters
    ----------
    url:
        The page to fetch and parse. Must be an absolute URL
        (``http://`` or ``https://``). Optional when ``html`` is given.
    html:
        Raw HTML to parse directly, skipping the network request
        entirely. Useful for testing or when the HTML was obtained
        through another channel (e.g. a headless browser, a cached
        copy, an upload). When provided, no HTTP request is made.
    timeout:
        Request timeout in seconds. Defaults to 10.
    headers:
        Extra HTTP headers to send. Merged on top of a sane default
        User-Agent, so you only need to pass overrides.
    session:
        An existing :class:`requests.Session` to reuse (connection
        pooling, cookies, proxies, auth, etc.). If omitted, a fresh
        request is made directly via the ``requests`` module.
    raise_on_error:
        If ``True`` (default ``False``), constructor errors
        (invalid URL, network failure, non-2xx status, parse failure)
        raise :class:`~snakyscraper.exceptions.SnakyScraperError`
        subclasses instead of silently leaving the scraper "empty".
        Set this to ``True`` during development to catch problems
        early; leave it ``False`` in pipelines where you'd rather
        check :attr:`error` / :meth:`ok` than handle exceptions.
    parser:
        BeautifulSoup parser to use. Defaults to ``"html.parser"``
        (stdlib, zero extra dependencies). Pass ``"lxml"`` if you have
        ``lxml`` installed and want faster parsing.

    Attributes
    ----------
    url:
        The original URL passed in (``None`` if constructed from raw HTML).
    soup:
        The parsed :class:`bs4.BeautifulSoup` document, or ``None`` if
        fetching/parsing failed.
    status_code:
        HTTP status code of the response, if a request was made.
    error:
        The exception instance raised internally, if any. ``None`` on
        success. Inspect this when ``raise_on_error=False`` (the
        default) to find out why ``soup`` ended up empty.

    Examples
    --------
    >>> scraper = SnakyScraper("https://example.com")
    >>> scraper.ok()
    True
    >>> scraper.title()
    'Example Domain'

    Parsing a string you already have, with no network call::

    >>> scraper = SnakyScraper(html="<title>Hi</title>")
    >>> scraper.title()
    'Hi'
    """

    def __init__(
        self,
        url: Optional[str] = None,
        *,
        html: Optional[str] = None,
        timeout: int = DEFAULT_TIMEOUT,
        headers: Optional[Dict[str, str]] = None,
        session: Optional[requests.Session] = None,
        raise_on_error: bool = False,
        parser: str = "html.parser",
    ) -> None:
        self.url = url
        self.soup: Optional[BeautifulSoup] = None
        self.status_code: Optional[int] = None
        self.error: Optional[Exception] = None

        self._timeout = timeout
        self._parser = parser

        try:
            if html is not None:
                self.soup = BeautifulSoup(html, parser)
                return

            if not url or not isinstance(url, str) or not self._is_valid_url(url):
                raise InvalidURLError(
                    f"'{url}' is not a valid absolute URL "
                    "(expected something like 'https://example.com')."
                )

            request_headers = {"User-Agent": DEFAULT_USER_AGENT}
            if headers:
                request_headers.update(headers)

            http = session or requests
            try:
                response = http.get(url, timeout=timeout, headers=request_headers)
            except requests.RequestException as exc:
                raise FetchError(f"Failed to fetch '{url}': {exc}") from exc

            self.status_code = response.status_code

            try:
                response.raise_for_status()
            except requests.HTTPError as exc:
                raise HTTPStatusError(
                    f"'{url}' returned HTTP {response.status_code}.",
                    status_code=response.status_code,
                ) from exc

            try:
                self.soup = BeautifulSoup(response.content, parser)
            except Exception as exc:  # pragma: no cover - bs4 is very lenient
                raise ParseError(f"Failed to parse HTML from '{url}': {exc}") from exc

        except Exception as exc:
            self.soup = None
            self.error = exc
            if raise_on_error:
                raise

    # ------------------------------------------------------------------
    # Status helpers
    # ------------------------------------------------------------------

    def ok(self) -> bool:
        """Return ``True`` if the page was fetched and parsed successfully."""
        return self.soup is not None

    @staticmethod
    def _is_valid_url(url: str) -> bool:
        parsed = urlparse(url)
        return bool(parsed.scheme in ("http", "https") and parsed.netloc)

    # ------------------------------------------------------------------
    # Metadata
    # ------------------------------------------------------------------

    def title(self) -> Optional[str]:
        """Return the contents of ``<title>``, or ``None``."""
        if not self.soup or not self.soup.title:
            return None
        text = self.soup.title.string
        return str(text).strip() if text else None

    def charset(self) -> Optional[str]:
        """Return the document charset.

        Looks first for ``<meta charset="...">`` (HTML5), then falls
        back to parsing ``<meta http-equiv="Content-Type"
        content="text/html; charset=...">`` (legacy HTML4/XHTML), which
        the original implementation did not handle.
        """
        if not self.soup:
            return None

        tag = self.soup.find("meta", attrs={"charset": True})
        if tag and tag.get("charset"):
            return _as_str(tag["charset"])

        tag = self.soup.find(
            "meta", attrs={"http-equiv": lambda v: bool(v) and str(v).lower() == "content-type"}
        )
        content = _as_str(tag.get("content")) if tag else None
        if content and "charset=" in content.lower():
            return content.split("charset=", 1)[-1].strip().strip('"\'')

        return None

    def viewport(self) -> Optional[List[str]]:
        """Return the ``viewport`` meta content split into a list of parts."""
        content = self.viewport_string()
        return [part.strip() for part in content.split(",")] if content else None

    def viewport_string(self) -> Optional[str]:
        """Return the raw ``viewport`` meta content string."""
        return self._meta_content("name", "viewport")

    def canonical(self) -> Optional[str]:
        """Return the canonical URL (``<link rel="canonical">``)."""
        if not self.soup:
            return None
        tag = self.soup.find("link", attrs={"rel": "canonical"})
        return _as_str(tag.get("href")) if tag else None

    def content_type(self) -> Optional[str]:
        """Return the ``Content-Type`` meta tag content, if present."""
        if not self.soup:
            return None
        tag = self.soup.find(
            "meta", attrs={"http-equiv": lambda v: bool(v) and str(v).lower() == "content-type"}
        )
        return _as_str(tag.get("content")) if tag else None

    def csrf_token(self) -> Optional[str]:
        """Return a CSRF token from either a meta tag or a hidden input.

        Checks ``<meta name="csrf-token" content="...">`` first, then
        falls back to ``<input name="csrf-token" value="...">``.
        """
        if not self.soup:
            return None

        meta = self.soup.find("meta", attrs={"name": "csrf-token"})
        if meta and meta.get("content"):
            return _as_str(meta["content"])

        input_tag = self.soup.find("input", attrs={"name": "csrf-token"})
        return _as_str(input_tag.get("value")) if input_tag else None

    def author(self) -> Optional[str]:
        """Return the ``<meta name="author">`` content."""
        return self._meta_content("name", "author")

    def description(self) -> Optional[str]:
        """Return the ``<meta name="description">`` content."""
        return self._meta_content("name", "description")

    def image(self) -> Optional[str]:
        """Return the ``og:image`` URL, if present."""
        return self._meta_content("property", "og:image")

    def keywords(self) -> Optional[List[str]]:
        """Return ``<meta name="keywords">`` content as a list."""
        content = self.keyword_string()
        return [kw.strip() for kw in content.split(",")] if content else None

    def keyword_string(self) -> Optional[str]:
        """Return the raw ``<meta name="keywords">`` content string."""
        return self._meta_content("name", "keywords")

    def open_graph(
        self, prop: Optional[str] = None
    ) -> Optional[Union[str, Dict[str, Optional[str]]]]:
        """Return one Open Graph property, or a dict of common ones.

        Parameters
        ----------
        prop:
            A specific property name (e.g. ``"og:title"``). When
            omitted, returns a dict covering the most common
            properties (``og:site_name``, ``og:type``, ``og:title``,
            ``og:description``, ``og:url``, ``og:image``).
        """
        if not self.soup:
            return None
        if prop:
            return self._meta_content("property", prop)

        props = ["og:site_name", "og:type", "og:title", "og:description", "og:url", "og:image"]
        return {p: self._meta_content("property", p) for p in props}

    def twitter_card(
        self, prop: Optional[str] = None
    ) -> Optional[Union[str, Dict[str, Optional[str]]]]:
        """Return one Twitter Card property, or a dict of common ones."""
        if not self.soup:
            return None
        if prop:
            return self._meta_content("name", prop)

        props = ["twitter:card", "twitter:title", "twitter:description", "twitter:url", "twitter:image"]
        return {p: self._meta_content("name", p) for p in props}

    def _meta_content(self, attr_name: str, attr_value: str) -> Optional[str]:
        """Shared helper for ``<meta attr_name="attr_value" content="...">`` lookups."""
        if not self.soup:
            return None
        tag = self.soup.find("meta", attrs={attr_name: attr_value})
        return _as_str(tag.get("content")) if tag else None

    # ------------------------------------------------------------------
    # Headings & text
    # ------------------------------------------------------------------

    def _tag_list(self, tag_name: str) -> Optional[List[str]]:
        if not self.soup:
            return None
        return [tag.get_text(strip=True) for tag in self.soup.find_all(tag_name)]

    def h1(self) -> Optional[List[str]]:
        """Return the text of every ``<h1>`` on the page."""
        return self._tag_list("h1")

    def h2(self) -> Optional[List[str]]:
        """Return the text of every ``<h2>`` on the page."""
        return self._tag_list("h2")

    def h3(self) -> Optional[List[str]]:
        """Return the text of every ``<h3>`` on the page."""
        return self._tag_list("h3")

    def h4(self) -> Optional[List[str]]:
        """Return the text of every ``<h4>`` on the page."""
        return self._tag_list("h4")

    def h5(self) -> Optional[List[str]]:
        """Return the text of every ``<h5>`` on the page."""
        return self._tag_list("h5")

    def h6(self) -> Optional[List[str]]:
        """Return the text of every ``<h6>`` on the page."""
        return self._tag_list("h6")

    def p(self) -> Optional[List[str]]:
        """Return the text of every ``<p>`` on the page."""
        return self._tag_list("p")

    def ul(self) -> Optional[List[str]]:
        """Return the text of every ``<li>`` inside any ``<ul>``."""
        if not self.soup:
            return None
        items: List[str] = []
        for ul in self.soup.find_all("ul"):
            items.extend(li.get_text(strip=True) for li in ul.find_all("li"))
        return items

    def ol(self) -> Optional[List[str]]:
        """Return the text of every ``<li>`` inside any ``<ol>``."""
        if not self.soup:
            return None
        items: List[str] = []
        for ol in self.soup.find_all("ol"):
            items.extend(li.get_text(strip=True) for li in ol.find_all("li"))
        return items

    # ------------------------------------------------------------------
    # Images & links
    # ------------------------------------------------------------------

    def images(self) -> Optional[List[Optional[str]]]:
        """Return the ``src`` of every ``<img>`` on the page."""
        if not self.soup:
            return None
        return [_as_str(img.get("src")) for img in self.soup.find_all("img")]

    def image_details(self) -> Optional[List[Dict[str, Optional[str]]]]:
        """Return ``src``/``alt``/``title`` for every ``<img>`` on the page."""
        if not self.soup:
            return None
        return [
            {
                "url": _as_str(img.get("src")),
                "alt_text": _as_str(img.get("alt")),
                "title": _as_str(img.get("title")),
            }
            for img in self.soup.find_all("img")
        ]

    def links(self) -> Optional[List[str]]:
        """Return the ``href`` of every ``<a>`` that has one."""
        if not self.soup:
            return None
        return [_as_str(a["href"]) for a in self.soup.find_all("a") if a.get("href")]  # type: ignore[misc]

    def link_details(self) -> Optional[List[Dict[str, Any]]]:
        """Return detailed info (url, text, rel flags, ...) for every ``<a>``.

        Anchors without an ``href`` are skipped (the original
        implementation included them and could crash deriving
        ``protocol`` from a ``None`` href).
        """
        if not self.soup:
            return None

        result: List[Dict[str, Any]] = []
        for a in self.soup.find_all("a"):
            href = _as_str(a.get("href"))
            if not href:
                continue

            rel_raw = a.get("rel")
            rel: List[str] = rel_raw.split() if isinstance(rel_raw, str) else list(rel_raw or [])

            result.append(
                {
                    "url": href,
                    "protocol": href.split(":", 1)[0] if ":" in href else "",
                    "text": a.get_text(strip=True),
                    "title": _as_str(a.get("title", "")) or "",
                    "target": _as_str(a.get("target", "")) or "",
                    "rel": rel,
                    "is_nofollow": "nofollow" in rel,
                    "is_ugc": "ugc" in rel,
                    "is_noopener": "noopener" in rel,
                    "is_noreferrer": "noreferrer" in rel,
                }
            )
        return result

    # ------------------------------------------------------------------
    # Generic DOM filtering
    # ------------------------------------------------------------------

    def filter(
        self,
        element: str,
        attributes: Dict[str, Any],
        multiple: bool = False,
        extract: Optional[List[str]] = None,
        return_html: bool = True,
    ) -> Optional[Union[str, Dict[str, Optional[str]], List[Any]]]:
        """Find one or more elements and optionally extract nested content.

        Parameters
        ----------
        element:
            Tag name to search for (e.g. ``"div"``).
        attributes:
            Attribute filters passed to ``soup.find``/``find_all``
            (e.g. ``{"class": "card"}``).
        multiple:
            If ``True``, return a list of all matches; otherwise just
            the first one.
        extract:
            A list of selectors to pull out of each matched tag.
            Selectors starting with ``.`` match by class
            (``class__<name>``), ``#`` matches by id (``id__<name>``),
            and anything else is treated as a tag name.
        return_html:
            When ``extract`` is not used: if ``True`` (default) return
            the tag's outer HTML as a string; if ``False`` return its
            stripped text content.

        Returns
        -------
        Depending on ``multiple``/``extract``: ``None`` (no soup or
        invalid arguments), a string, a dict, or a list of strings/dicts.
        """
        if not self.soup or not isinstance(attributes, dict):
            return None

        def extract_content_from_tag(tag: Tag, selectors: List[str]) -> Dict[str, Optional[str]]:
            result: Dict[str, Optional[str]] = {}
            for sel in selectors:
                if sel.startswith("."):
                    key = f"class__{sel[1:]}"
                    found = tag.find(attrs={"class": sel[1:]})
                elif sel.startswith("#"):
                    key = f"id__{sel[1:]}"
                    found = tag.find(attrs={"id": sel[1:]})
                else:
                    key = sel
                    found = tag.find(sel)
                result[key] = found.get_text(strip=True) if found else None
            return result

        try:
            if multiple:
                tags = self.soup.find_all(element, attributes)
                results: List[Any] = []
                for tag in tags:
                    if extract and isinstance(extract, list):
                        results.append(extract_content_from_tag(tag, extract))
                    else:
                        results.append(str(tag) if return_html else tag.get_text(strip=True))
                return results

            match = self.soup.find(element, attributes)
            if not match:
                return None
            if extract and isinstance(extract, list):
                return extract_content_from_tag(match, extract)
            return str(match) if return_html else match.get_text(strip=True)
        except (AttributeError, TypeError, KeyError):
            return None

    # ------------------------------------------------------------------
    # Dunder helpers
    # ------------------------------------------------------------------

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        if self.ok():
            status = "ok"
        elif self.error is not None:
            status = f"error={self.error.__class__.__name__}"
        else:
            status = "empty"
        return f"<SnakyScraper url={self.url!r} status={status}>"

    def __bool__(self) -> bool:
        return self.ok()
