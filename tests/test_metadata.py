"""Tests for metadata-extraction methods on SnakyScraper."""

from snakyscraper import SnakyScraper


def test_title_strips_whitespace(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.title() == "Welcome to Example"


def test_title_none_when_missing(empty_html):
    s = SnakyScraper(html=empty_html)
    assert s.title() is None


def test_charset_html5(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.charset() == "UTF-8"


def test_charset_legacy_http_equiv(legacy_charset_html):
    """Regression test: the original implementation could not read
    charset declared via <meta http-equiv="Content-Type" content="...">."""
    s = SnakyScraper(html=legacy_charset_html)
    assert s.charset() == "ISO-8859-1"


def test_charset_none_when_missing(empty_html):
    s = SnakyScraper(html=empty_html)
    assert s.charset() is None


def test_viewport_string(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.viewport_string() == "width=device-width, initial-scale=1.0"


def test_viewport_list(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.viewport() == ["width=device-width", "initial-scale=1.0"]


def test_canonical(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.canonical() == "https://example.com/canonical"


def test_canonical_none_when_missing(empty_html):
    s = SnakyScraper(html=empty_html)
    assert s.canonical() is None


def test_csrf_token_from_meta(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.csrf_token() == "abc123"


def test_csrf_token_from_input_fallback():
    html = '<html><body><input name="csrf-token" value="from-input"></body></html>'
    s = SnakyScraper(html=html)
    assert s.csrf_token() == "from-input"


def test_csrf_token_none_when_missing(empty_html):
    s = SnakyScraper(html=empty_html)
    assert s.csrf_token() is None


def test_author(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.author() == "Jane Doe"


def test_description(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.description() == "An example page for testing."


def test_image_og(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.image() == "https://example.com/og.png"


def test_keywords_list(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.keywords() == ["example", "testing", "html"]


def test_keyword_string(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.keyword_string() == "example, testing, html"


def test_keywords_none_when_missing(empty_html):
    s = SnakyScraper(html=empty_html)
    assert s.keywords() is None


def test_open_graph_single_prop(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.open_graph("og:title") == "Example OG Title"


def test_open_graph_dict(sample_html):
    s = SnakyScraper(html=sample_html)
    og = s.open_graph()
    assert og["og:site_name"] == "Example Site"
    assert og["og:title"] == "Example OG Title"
    assert og["og:image"] == "https://example.com/og.png"


def test_twitter_card_single_prop(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.twitter_card("twitter:card") == "summary_large_image"


def test_twitter_card_dict(sample_html):
    s = SnakyScraper(html=sample_html)
    card = s.twitter_card()
    assert card["twitter:title"] == "Example Twitter Title"
    assert card["twitter:image"] is None
