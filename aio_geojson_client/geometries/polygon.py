"""GeoJSON polygon."""

from __future__ import annotations

from itertools import pairwise
import math

from .geometry import Geometry
from .point import Point, longitude_near


class Polygon(Geometry):
    """Represents a polygon."""

    def __init__(self, points: list[Point]):
        """Initialise polygon."""
        self._points = points

    def __repr__(self):
        """Return string representation of this polygon."""
        return f"<{self.__class__.__name__}(centroid={self.centroid})>"

    def __hash__(self) -> int:
        """Return unique hash of this polygon."""
        return hash(tuple(self.points))

    def __eq__(self, other: object) -> bool:
        """Return if this object is equal to other object."""
        if not isinstance(other, Polygon) or self.__class__ is not other.__class__:
            return False
        return self.points == other.points

    @property
    def points(self) -> list[Point]:
        """Return the points of this polygon."""
        return self._points

    @property
    def edges(self) -> list[tuple[Point, Point]]:
        """Return all edges of this polygon.

        Per RFC 7946 a polygon ring must be closed explicitly (first point
        equals last point). For robustness, rings that are not closed are
        treated as if they were.
        """
        edges = []
        for i in range(1, len(self.points)):
            previous = self.points[i - 1]
            current = self.points[i]
            edges.append((previous, current))
        if len(self.points) > 2 and self.points[0] != self.points[-1]:
            # Close the ring implicitly.
            edges.append((self.points[-1], self.points[0]))
        return edges

    @property
    def centroid(self) -> Point:
        """Find the polygon's centroid as a best approximation."""
        points = self.points
        if len(points) > 1 and points[0] == points[-1]:
            # Don't count the closing point of a ring twice.
            points = points[:-1]
        longitudes_list = [point.longitude for point in points]
        latitudes_list = [point.latitude for point in points]
        number_of_points = len(points)
        # fsum gives the same result on all Python versions (sum() changed in 3.12).
        longitude = math.fsum(longitudes_list) / number_of_points
        latitude = math.fsum(latitudes_list) / number_of_points
        return Point(latitude, longitude)

    def is_inside(self, point: Point | None) -> bool:
        """Check if the provided point is inside this polygon."""
        if point is None:
            return False
        edges = self.edges
        if not any(abs(a.longitude - b.longitude) > 180.0 for a, b in edges):
            return (
                sum(Polygon._ray_crosses_segment(point, edge) for edge in edges) % 2
                == 1
            )

        # Keep the ring in one continuous longitude range before casting the ray.
        ring = [edges[0][0]]
        for _, vertex in edges:
            longitude = longitude_near(vertex.longitude, ring[-1].longitude)
            ring.append(Point(vertex.latitude, longitude))
        longitudes = [vertex.longitude for vertex in ring]
        midpoint = (min(longitudes) + max(longitudes)) / 2.0
        query = Point(point.latitude, longitude_near(point.longitude, midpoint))
        crossings = sum(
            Polygon._ray_crosses_segment(query, edge) for edge in pairwise(ring)
        )
        return crossings % 2 == 1

    @staticmethod
    def _ray_crosses_segment(point: Point, edge: tuple[Point, Point]):
        """Use ray-casting algorithm to check provided point and edge."""
        a, b = edge
        px = point.longitude
        py = point.latitude
        ax = a.longitude
        ay = a.latitude
        bx = b.longitude
        by = b.latitude
        if ay > by:
            ax = b.longitude
            ay = b.latitude
            bx = a.longitude
            by = a.latitude
        if py in (ay, by):
            py += 0.00000001
        if (py > by or py < ay) or (px > max(ax, bx)):
            return False
        if px < min(ax, bx):
            return True

        red = ((by - ay) / (bx - ax)) if (ax != bx) else float("inf")
        blue = ((py - ay) / (px - ax)) if (ax != px) else float("inf")
        return blue >= red
