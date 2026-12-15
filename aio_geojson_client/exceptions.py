"""Exceptions for this library."""


class GeoJsonException(Exception):
    """GeoJSON Exception."""


# Errors raised when processing a feature whose data doesn't have the expected shape.
MALFORMED_DATA_ERRORS = (AttributeError, IndexError, KeyError, TypeError, ValueError)
