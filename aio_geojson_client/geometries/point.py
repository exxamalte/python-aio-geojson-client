"""GeoJSON point."""

from __future__ import annotations

from .geometry import Geometry


def longitude_near(longitude: float, reference: float) -> float:
    """Return the equivalent longitude closest to the reference longitude."""
    offset = longitude - reference
    if -180.0 <= offset <= 180.0:
        return longitude
    return reference + ((offset + 180.0) % 360.0 - 180.0)


class Point(Geometry):
    """Represents a point."""

    def __init__(self, latitude: float, longitude: float):
        """Initialise point."""
        self._latitude = latitude
        self._longitude = longitude

    def __repr__(self):
        """Return string representation of this point."""
        return f"<{self.__class__.__name__}(latitude={self.latitude}, longitude={self.longitude})>"

    def __hash__(self) -> int:
        """Return unique hash of this point."""
        return hash((self.latitude, self.longitude))

    def __eq__(self, other: object) -> bool:
        """Return if this object is equal to other object."""
        if not isinstance(other, Point) or self.__class__ is not other.__class__:
            return False
        return self.latitude == other.latitude and self.longitude == other.longitude

    @property
    def latitude(self) -> float:
        """Return the latitude of this point."""
        return self._latitude

    @property
    def longitude(self) -> float:
        """Return the longitude of this point."""
        return self._longitude
