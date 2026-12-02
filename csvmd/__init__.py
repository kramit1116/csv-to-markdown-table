"""csvmd: convert CSV into a GitHub Flavored Markdown pipe table."""

from .core import CsvmdError, convert, escape_cell

__all__ = ["CsvmdError", "convert", "escape_cell"]
