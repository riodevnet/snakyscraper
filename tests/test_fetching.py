"""Tests for URL validation, HTTP fetching, and error handling.

Network calls are mocked with the `responses` library — no real
requests are made.
"""

import requests
import responses

from snakyscraper import (
    FetchError,
    HTTPStatusError,
    InvalidURLError,
    SnakyScraper,
)


# ----------------------------------------------------------------------
# URL validation
# ----------------------------------------------------------------------

def test_empty_url_is_invalid():
    s = SnakyScraper("")
    assert not s.ok()
    assert isinstance(s.error, InvalidURLError)


def test_none_url_is_invalid():
    s = SnakyScraper(None)
    assert not s.ok()
    assert isinstance(s.error, InvalidURLError)


def test_non_string_url_is_invalid():
    s = SnakyScraper(12345)  # type: ignore[arg-type]
    assert not s.ok()
    assert isinstance(s.error, InvalidURLError)


def test_url_without_scheme_is_invalid():
    s = SnakyScraper("example.com")
    assert not s.ok()
    assert isinstance(s.error, InvalidURLError)


def test_ftp_scheme_is_invalid():
    """Regression: original `_is_valid_url` accepted any scheme (ftp://,
    javascript://, etc.) as long as netloc was present."""
    s = SnakyScraper("ftp://example.com/file")
    assert not s.ok()
    assert isinstance(s.error, InvalidURLError)


def test_raise_on_error_true_raises():
    try:
        SnakyScraper("not-a-url", raise_on_error=True)
        assert False, "expected InvalidURLError to be raised"
    except InvalidURLError:
        pass


def test_raise_on_error_false_is_default_and_silent():
    s = SnakyScraper("not-a-url")
    assert s.error is not None
    assert not s.ok()


# ----------------------------------------------------------------------
# Successful fetch
# ----------------------------------------------------------------------

@responses.activate
def test_successful_fetch_sets_soup_and_status():
    responses.add(
        responses.GET,
        "https://example.com",
        body="<html><title>Hi</title></html>",
        status=200,
    )
    s = SnakyScraper("https://example.com")
    assert s.ok()
    assert s.status_code == 200
    assert s.title() == "Hi"
    assert s.error is None


@responses.activate
def test_default_user_agent_is_sent():
    responses.add(responses.GET, "https://example.com", body="<html></html>", status=200)
    SnakyScraper("https://example.com")
    sent_headers = responses.calls[0].request.headers
    assert "SnakyScraper" in sent_headers["User-Agent"]


@responses.activate
def test_custom_headers_override_defaults():
    responses.add(responses.GET, "https://example.com", body="<html></html>", status=200)
    SnakyScraper("https://example.com", headers={"User-Agent": "MyBot/1.0"})
    sent_headers = responses.calls[0].request.headers
    assert sent_headers["User-Agent"] == "MyBot/1.0"


# ----------------------------------------------------------------------
# HTTP error status codes — regression: originally a 404/500 page was
# silently parsed as if it were a normal page.
# ----------------------------------------------------------------------

@responses.activate
def test_404_status_sets_error_not_soup():
    responses.add(responses.GET, "https://example.com/missing", body="Not Found", status=404)
    s = SnakyScraper("https://example.com/missing")
    assert not s.ok()
    assert s.status_code == 404
    assert isinstance(s.error, HTTPStatusError)
    assert s.error.status_code == 404


@responses.activate
def test_500_status_sets_error_not_soup():
    responses.add(responses.GET, "https://example.com/oops", body="Server Error", status=500)
    s = SnakyScraper("https://example.com/oops")
    assert not s.ok()
    assert isinstance(s.error, HTTPStatusError)


@responses.activate
def test_404_raises_when_raise_on_error_true():
    responses.add(responses.GET, "https://example.com/missing", body="Not Found", status=404)
    try:
        SnakyScraper("https://example.com/missing", raise_on_error=True)
        assert False, "expected HTTPStatusError to be raised"
    except HTTPStatusError as exc:
        assert exc.status_code == 404


# ----------------------------------------------------------------------
# Network failures
# ----------------------------------------------------------------------

@responses.activate
def test_connection_error_sets_fetch_error():
    responses.add(
        responses.GET,
        "https://example.com",
        body=requests.exceptions.ConnectionError("boom"),
    )
    s = SnakyScraper("https://example.com")
    assert not s.ok()
    assert isinstance(s.error, FetchError)


@responses.activate
def test_timeout_sets_fetch_error():
    responses.add(
        responses.GET,
        "https://example.com",
        body=requests.exceptions.Timeout("timed out"),
    )
    s = SnakyScraper("https://example.com")
    assert not s.ok()
    assert isinstance(s.error, FetchError)


# ----------------------------------------------------------------------
# html= shortcut (no network)
# ----------------------------------------------------------------------

def test_html_kwarg_skips_network_entirely():
    s = SnakyScraper(html="<title>No network</title>")
    assert s.ok()
    assert s.title() == "No network"
    assert s.status_code is None


# ----------------------------------------------------------------------
# bool() / repr()
# ----------------------------------------------------------------------

def test_bool_true_when_ok(sample_html):
    s = SnakyScraper(html=sample_html)
    assert bool(s) is True


def test_bool_false_when_not_ok():
    s = SnakyScraper("invalid")
    assert bool(s) is False


def test_repr_contains_url_and_status():
    s = SnakyScraper("invalid")
    assert "invalid" in repr(s)
    assert "InvalidURLError" in repr(s)
