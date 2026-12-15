"""GeoJSON line."""

from __future__ import annotations

import math

from .geometry import Geometry
from .point import Point


class Line(Geometry):
    """Represents a line (e.g. a GeoJSON LineString)."""

    def __init__(self, points: list[Point]):
        """Initialise line."""
        self._points = points

    def __repr__(self):
        """Return string representation of this line."""
        return f"<{self.__class__.__name__}(centroid={self.centroid})>"

    def __hash__(self) -> int:
        """Return unique hash of this line."""
        return hash(tuple(self.points))

    def __eq__(self, other: object) -> bool:
        """Return if this object is equal to other object."""
        if not isinstance(other, Line) or self.__class__ is not other.__class__:
            return False
        return self.points == other.points

    @property
    def points(self) -> list[Point]:
        """Return the points of this line."""
        return self._points

    @property
    def edges(self) -> list[tuple[Point, Point]]:
        """Return all edges of this line."""
        edges = []
        for i in range(1, len(self.points)):
            previous = self.points[i - 1]
            current = self.points[i]
            edges.append((previous, current))
        return edges

    @property
    def centroid(self) -> Point:
        """Find the line's center as a best approximation."""
        longitudes_list = [point.longitude for point in self.points]
        latitudes_list = [point.latitude for point in self.points]
        number_of_points = len(self.points)
        # fsum gives the same result on all Python versions (sum() changed in 3.12).
        longitude = math.fsum(longitudes_list) / number_of_points
        latitude = math.fsum(latitudes_list) / number_of_points
        return Point(latitude, longitude)
