"""Tests for heading/text/list/image/link extraction methods."""

from snakyscraper import SnakyScraper


def test_h1_multiple(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.h1() == ["Main Heading", "Second H1"]


def test_h2(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.h2() == ["Sub Heading"]


def test_h3_empty_when_absent(empty_html):
    s = SnakyScraper(html=empty_html)
    assert s.h3() == []


def test_p(sample_html):
    s = SnakyScraper(html=sample_html)
    # The fixture also contains a <p class="title"> inside each .card,
    # so all <p> text on the page is returned, in document order.
    assert s.p() == [
        "First paragraph.",
        "Second paragraph.",
        "Card paragraph title",
        "Second card title",
    ]


def test_ul(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.ul() == ["Item A", "Item B"]


def test_ol(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.ol() == ["Step 1", "Step 2"]


def test_images(sample_html):
    s = SnakyScraper(html=sample_html)
    assert s.images() == ["/images/pic1.jpg", "/images/pic2.jpg"]


def test_image_details(sample_html):
    s = SnakyScraper(html=sample_html)
    details = s.image_details()
    assert details[0] == {"url": "/images/pic1.jpg", "alt_text": "Picture one", "title": "Pic 1"}
    assert details[1] == {"url": "/images/pic2.jpg", "alt_text": "Picture two", "title": None}


def test_links_skips_missing_href(sample_html):
    s = SnakyScraper(html=sample_html)
    links = s.links()
    assert "https://external.com" in links
    assert "/internal" in links
    assert len(links) == 2  # the href-less anchor is excluded


def test_link_details_skips_href_less_anchor(sample_html):
    """Regression test: an <a> with no href used to be included and could
    crash when deriving `protocol`. It should now simply be skipped."""
    s = SnakyScraper(html=sample_html)
    details = s.link_details()
    urls = [d["url"] for d in details]
    assert "https://external.com" in urls
    assert "/internal" in urls
    assert len(details) == 2


def test_link_details_rel_flags(sample_html):
    s = SnakyScraper(html=sample_html)
    external = next(d for d in s.link_details() if d["url"] == "https://external.com")
    assert external["is_nofollow"] is True
    assert external["is_noopener"] is True
    assert external["is_ugc"] is False
    assert external["protocol"] == "https"
    assert external["target"] == "_blank"
    assert external["text"] == "External link"


def test_link_details_relative_url_protocol_empty(sample_html):
    s = SnakyScraper(html=sample_html)
    internal = next(d for d in s.link_details() if d["url"] == "/internal")
    assert internal["protocol"] == ""


def test_none_returned_on_empty_scraper():
    s = SnakyScraper(url=None)
    assert s.h1() is None
    assert s.p() is None
    assert s.ul() is None
    assert s.images() is None
    assert s.links() is None
    assert s.link_details() is None
