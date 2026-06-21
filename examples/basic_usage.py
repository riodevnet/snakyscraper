"""
Basic usage examples for SnakyScraper.

Run with:
    python examples/basic_usage.py
"""

from snakyscraper import SnakyScraper, HTTPStatusError, InvalidURLError, FetchError


def example_live_scrape() -> None:
    """Scrape a real page and print common metadata."""
    scraper = SnakyScraper("https://example.com")

    if not scraper.ok():
        print(f"Failed to scrape: {scraper.error}")
        return

    print("Title:", scraper.title())
    print("Description:", scraper.description())
    print("H1 tags:", scraper.h1())
    print("Open Graph:", scraper.open_graph())
    print("Links found:", len(scraper.links() or []))


def example_parse_local_html() -> None:
    """Parse raw HTML directly — no network call at all."""
    html = """
    <html>
        <head><title>Local Page</title></head>
        <body>
            <h1>Hello from local HTML</h1>
            <div class="card" id="card-1">
                <h3>Card Title</h3>
                <p class="title">A subtitle</p>
            </div>
        </body>
    </html>
    """
    scraper = SnakyScraper(html=html)
    print("Title:", scraper.title())
    print("H1:", scraper.h1())
    print(
        "Card content:",
        scraper.filter("div", {"id": "card-1"}, extract=["h3", ".title"]),
    )


def example_strict_error_handling() -> None:
    """Use raise_on_error=True to fail fast instead of checking .error."""
    try:
        SnakyScraper("not-a-valid-url", raise_on_error=True)
    except InvalidURLError as exc:
        print("Invalid URL:", exc)

    try:
        SnakyScraper("https://example.com/this-page-should-not-exist-12345", raise_on_error=True)
    except HTTPStatusError as exc:
        print(f"HTTP error {exc.status_code}: {exc}")
    except FetchError as exc:
        print("Network error:", exc)


if __name__ == "__main__":
    print("=== Live scrape ===")
    example_live_scrape()

    print("\n=== Local HTML parse ===")
    example_parse_local_html()

    print("\n=== Strict error handling ===")
    example_strict_error_handling()
