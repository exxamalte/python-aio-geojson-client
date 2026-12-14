"""Filter definitions."""

from __future__ import annotations


class GeoJsonFeedFilterDefinition:
    """Filter definition."""

    def __init__(self, radius: float | None = None):
        """Initialise filter definition."""
        self._radius = radius

    @property
    def radius(self) -> float | None:
        """Return the radius."""
        return self._radius

    @radius.setter
    def radius(self, value: float | None):
        """Set radius."""
        self._radius = value
