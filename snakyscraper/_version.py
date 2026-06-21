"""Single source of truth for the package version.

Keeping the version in its own tiny module means :mod:`pyproject.toml`,
``snakyscraper.__init__``, and any build tooling can all import the same
value instead of three copies drifting out of sync.
"""

__version__ = "1.1.0"
