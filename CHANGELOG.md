# Changelog

All notable changes to SnakyScraper are documented in this file.

## [1.1.0] — 2026-06-22

### Restructured

- Split the single-file `snakyscraper/__init__.py` into a proper multi-module package:
  - `core.py` — the `SnakyScraper` implementation
  - `exceptions.py` — the exception hierarchy
  - `_version.py` — single source of truth for `__version__`
  - `__init__.py` — thin public API surface
- Added `py.typed` (PEP 561) so type checkers pick up the library's inline annotations.
- Added a full `[project]` section to `pyproject.toml` (description, classifiers, dependencies, optional `[lxml]`/`[dev]` extras, URLs) so the package can actually be built and published.
- Added `tests/` (63 tests, 92% coverage via `pytest` + `responses`) and `examples/basic_usage.py`.

### Fixed

- **HTTP error pages were treated as successful.** The constructor never checked the response status, so a 404 or 500 page would be parsed and returned as if it were normal content. `response.raise_for_status()` is now called, and failures surface through `.error` (an `HTTPStatusError` with `.status_code`) instead.
- **`charset()` missed legacy declarations.** Pages using `<meta http-equiv="Content-Type" content="text/html; charset=...">` (still common on older sites) returned `None`. Both the HTML5 `<meta charset>` form and this legacy form are now supported.
- **`title()` returned a `NavigableString`, not `str`.** This could cause subtle bugs when serializing results to JSON or comparing values. It now returns a plain, whitespace-stripped `str`.
- **`link_details()` could break on anchors without `href`.** These are now skipped, matching the behavior `links()` already had.
- **`filter()` used a bare `except:`.** This silently caught everything, including `KeyboardInterrupt` and `SystemExit`. Narrowed to `(AttributeError, TypeError, KeyError)`.
- **No control over request behavior.** Many sites reject the bare `python-requests/X.Y` User-Agent or need custom headers/cookies/timeouts. A default desktop-style User-Agent is now sent, and it's fully overridable.
- **`_is_valid_url` accepted any scheme.** URLs like `ftp://example.com` or `javascript:alert(1)` passed validation as long as a netloc was present. Validation is now restricted to `http://`/`https://`.
- **`rel` attribute normalization.** BeautifulSoup can return `rel` as either a string or a list depending on the parser; this is now normalized consistently before computing `is_nofollow`/`is_ugc`/etc.

### Added

- `html=` constructor keyword to parse raw HTML directly, with no network request — useful for tests, cached content, or HTML obtained from another source (e.g. a headless browser).
- `raise_on_error=True` constructor option to opt into exceptions instead of silent failure capture.
- `headers=`, `timeout=`, `session=`, and `parser=` constructor options.
- `.ok()`, `.error`, and `.status_code` for inspecting fetch/parse results without exceptions.
- `__bool__` and `__repr__` for friendlier debugging (`if scraper:`, `print(scraper)`).
- Typed exception hierarchy: `SnakyScraperError` → `InvalidURLError`, `FetchError` → `HTTPStatusError`, `ParseError`.
- Full type hints across the public API.

### Changed

- Project ownership/branding moved from `riodevnet` to **ioodev** (repository URLs, package author, README links).
- Internal `_tag_list()` and friends now use `get_text(strip=True)` consistently (previously some used `.text.strip()`, which behaves the same but was inconsistent).

---

## [1.0.0] — 2025

- Initial release: `SnakyScraper` class with metadata extraction (title, description, keywords, Open Graph, Twitter Card, CSRF token, canonical URL, charset, viewport), heading/paragraph/list extraction, image/link extraction, and a generic `filter()` DOM query method.
