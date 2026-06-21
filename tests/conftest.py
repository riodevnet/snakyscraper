"""Shared pytest fixtures for the SnakyScraper test suite."""

import pytest

SAMPLE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>  Welcome to Example  </title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="canonical" href="https://example.com/canonical">
    <meta name="author" content="Jane Doe">
    <meta name="description" content="An example page for testing.">
    <meta name="keywords" content="example, testing, html">
    <meta name="csrf-token" content="abc123">
    <meta property="og:site_name" content="Example Site">
    <meta property="og:type" content="website">
    <meta property="og:title" content="Example OG Title">
    <meta property="og:description" content="Example OG description">
    <meta property="og:url" content="https://example.com">
    <meta property="og:image" content="https://example.com/og.png">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="Example Twitter Title">
</head>
<body>
    <h1>Main Heading</h1>
    <h1>Second H1</h1>
    <h2>Sub Heading</h2>
    <p>First paragraph.</p>
    <p>Second paragraph.</p>
    <ul>
        <li>Item A</li>
        <li>Item B</li>
    </ul>
    <ol>
        <li>Step 1</li>
        <li>Step 2</li>
    </ol>
    <img src="/images/pic1.jpg" alt="Picture one" title="Pic 1">
    <img src="/images/pic2.jpg" alt="Picture two">
    <a href="https://external.com" rel="nofollow noopener" target="_blank" title="External">External link</a>
    <a href="/internal">Internal link</a>
    <a>No href anchor</a>
    <div class="card" id="card-1">
        <h3>Card Title</h3>
        <p class="title">Card paragraph title</p>
        <span id="desc">Card description text</span>
    </div>
    <div class="card" id="card-2">
        <h3>Second Card</h3>
        <p class="title">Second card title</p>
    </div>
    <form>
        <input type="hidden" name="csrf-token" value="form-token-456">
    </form>
</body>
</html>
"""

LEGACY_CHARSET_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta http-equiv="Content-Type" content="text/html; charset=ISO-8859-1">
    <title>Legacy Page</title>
</head>
<body><p>Legacy content</p></body>
</html>
"""

EMPTY_HTML = "<html><head></head><body></body></html>"


@pytest.fixture
def sample_html():
    return SAMPLE_HTML


@pytest.fixture
def legacy_charset_html():
    return LEGACY_CHARSET_HTML


@pytest.fixture
def empty_html():
    return EMPTY_HTML
