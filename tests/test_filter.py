"""Tests for the generic filter() DOM-query method."""

from snakyscraper import SnakyScraper


def test_filter_single_returns_html(sample_html):
    s = SnakyScraper(html=sample_html)
    result = s.filter("div", {"id": "card-1"}, multiple=False, return_html=True)
    assert result.startswith("<div")
    assert "Card Title" in result


def test_filter_single_returns_text(sample_html):
    s = SnakyScraper(html=sample_html)
    result = s.filter("div", {"id": "card-1"}, multiple=False, return_html=False)
    assert "Card Title" in result
    assert "<" not in result


def test_filter_single_no_match_returns_none(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.filter("div", {"id": "does-not-exist"}) is None


def test_filter_multiple_returns_list(sample_html):
    s = SnakyScraper(html=sample_html)
    results = s.filter("div", {"class": "card"}, multiple=True, return_html=False)
    assert len(results) == 2
    assert "Card Title" in results[0]
    assert "Second Card" in results[1]


def test_filter_extract_tag_class_id_selectors(sample_html):
    s = SnakyScraper(html=sample_html)
    result = s.filter(
        "div",
        {"id": "card-1"},
        multiple=False,
        extract=["h3", ".title", "#desc"],
    )
    assert result == {
        "h3": "Card Title",
        "class__title": "Card paragraph title",
        "id__desc": "Card description text",
    }


def test_filter_extract_multiple_elements(sample_html):
    s = SnakyScraper(html=sample_html)
    results = s.filter(
        "div",
        {"class": "card"},
        multiple=True,
        extract=["h3", ".title"],
    )
    assert results[0] == {"h3": "Card Title", "class__title": "Card paragraph title"}
    assert results[1] == {"h3": "Second Card", "class__title": "Second card title"}


def test_filter_extract_missing_selector_is_none(sample_html):
    s = SnakyScraper(html=sample_html)
    result = s.filter("div", {"id": "card-2"}, multiple=False, extract=["#desc"])
    assert result == {"id__desc": None}


def test_filter_invalid_attributes_returns_none(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.filter("div", attributes="not-a-dict") is None  # type: ignore[arg-type]


def test_filter_on_empty_scraper_returns_none():
    s = SnakyScraper(url=None)
    assert s.filter("div", {"class": "card"}) is None
