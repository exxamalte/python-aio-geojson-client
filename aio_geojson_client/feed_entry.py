"""Feed Entry."""

from __future__ import annotations

from abc import ABC, abstractmethod
import logging

import geojson
from geojson import Feature

from .exceptions import MALFORMED_DATA_ERRORS
from .geojson_distance_helper import GeoJsonDistanceHelper
from .geometries import Geometry, Line, Point, Polygon

_LOGGER = logging.getLogger(__name__)


class FeedEntry(ABC):
    """Feed entry base class."""

    def __init__(self, home_coordinates: tuple[float, float], feature: Feature):
        """Initialise this feed entry."""
        self._home_coordinates = home_coordinates
        self._feature = feature
        self._geometries: list[Geometry] | None = None
        self._geometries_cached = False

    def __repr__(self):
        """Return string representation of this entry."""
        return f"<{self.__class__.__name__}(id={self.external_id})>"

    @property
    def geometries(self) -> list[Geometry] | None:
        """Return all geometry details of this entry."""
        # The result is cached, as the underlying feature is immutable and
        # wrapping geometries can be an expensive operation. Note that this
        # assumes that self._feature is not changed after initialisation.
        if not self._geometries_cached:
            try:
                self._geometries = (
                    FeedEntry._wrap(self._feature.geometry) if self._feature else None
                )
            except MALFORMED_DATA_ERRORS as ex:
                _LOGGER.warning("Skipping malformed geometry: %s", ex)
                self._geometries = None
            self._geometries_cached = True
        return self._geometries

    @staticmethod
    def _coordinates_to_point(coordinates: list) -> Point | None:
        """Convert GeoJSON coordinates (longitude, latitude) to a Point."""
        if (
            not coordinates
            or len(coordinates) < 2
            or coordinates[0] is None
            or coordinates[1] is None
        ):
            _LOGGER.debug("Invalid coordinates found: %s", coordinates)
            return None
        longitude, latitude = coordinates[0], coordinates[1]
        if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
            # Reject the whole geometry before haversine checks it during filtering.
            raise ValueError(f"Coordinates out of range: {longitude}, {latitude}")
        return Point(latitude, longitude)

    @staticmethod
    def _coordinates_to_points(coordinates: list) -> list[Point]:
        """Convert a list of GeoJSON coordinates into a list of Points."""
        return [
            point
            for point in map(FeedEntry._coordinates_to_point, coordinates)
            if point is not None
        ]

    @staticmethod
    def _wrap_point(geometry: geojson.geometry.Point) -> list[Geometry] | None:
        """Wrap a GeoJSON point."""
        point = FeedEntry._coordinates_to_point(geometry.coordinates)
        return [point] if point else None

    @staticmethod
    def _wrap_multi_point(
        geometry: geojson.geometry.MultiPoint,
    ) -> list[Geometry] | None:
        """Wrap GeoJSON multi-point coordinates."""
        points = FeedEntry._coordinates_to_points(geometry.coordinates)
        return list(points) if points else None

    @staticmethod
    def _wrap_line_string(
        geometry: geojson.geometry.LineString,
    ) -> list[Geometry] | None:
        """Wrap a GeoJSON line string."""
        points = FeedEntry._coordinates_to_points(geometry.coordinates)
        return [Line(points)] if len(points) >= 2 else None

    @staticmethod
    def _wrap_multi_line_string(
        geometry: geojson.geometry.MultiLineString,
    ) -> list[Geometry] | None:
        """Wrap GeoJSON multi-line-string coordinates."""
        lines = [
            Line(FeedEntry._coordinates_to_points(line))
            for line in geometry.coordinates
        ]
        return [line for line in lines if len(line.points) >= 2] or None

    @staticmethod
    def _wrap_polygon(geometry: geojson.geometry.Polygon) -> list[Geometry] | None:
        """Wrap a GeoJSON polygon.

        Currently only the outer ring is supported, i.e. polygons with holes
        (https://tools.ietf.org/html/rfc7946#page-23) are treated as if they
        don't have holes.
        """
        if not geometry.coordinates:
            return None
        points = FeedEntry._coordinates_to_points(geometry.coordinates[0])
        return [Polygon(points)] if len(points) >= 3 else None

    @staticmethod
    def _wrap_multi_polygon(
        geometry: geojson.geometry.MultiPolygon,
    ) -> list[Geometry] | None:
        """Wrap GeoJSON multi-polygon coordinates.

        Like for polygons, only the outer ring of each polygon is supported.
        """
        polygons: list[Geometry] = []
        for polygon_coordinates in geometry.coordinates:
            if not polygon_coordinates:
                continue
            points = FeedEntry._coordinates_to_points(polygon_coordinates[0])
            if len(points) >= 3:
                polygons.append(Polygon(points))
        return polygons or None

    @staticmethod
    def _wrap_geometry_collection(
        geometry: geojson.geometry.GeometryCollection,
    ) -> list[Geometry] | None:
        """Wrap all geometries of a GeoJSON geometry collection."""
        result = []
        for entry in geometry.geometries:
            wrapped_geometry = FeedEntry._wrap(entry)
            if wrapped_geometry:
                result += wrapped_geometry
        return result or None

    # Mapping of GeoJSON geometry types to their wrapper functions. The
    # wrapper is looked up along the MRO of the geometry class, so the
    # lookup order here follows the class hierarchy of the geojson library
    # (e.g. LineString is a subclass of MultiPoint).
    _GEOMETRY_WRAPPERS = {
        geojson.geometry.Point: _wrap_point,
        geojson.geometry.LineString: _wrap_line_string,
        geojson.geometry.MultiPoint: _wrap_multi_point,
        geojson.geometry.MultiLineString: _wrap_multi_line_string,
        geojson.geometry.Polygon: _wrap_polygon,
        geojson.geometry.MultiPolygon: _wrap_multi_polygon,
        geojson.geometry.GeometryCollection: _wrap_geometry_collection,
    }

    @staticmethod
    def _wrap(geometry: geojson.geometry.Geometry) -> list[Geometry] | None:
        """Wrap data of the provided GeoJSON geometry."""
        for geometry_class in type(geometry).__mro__:
            wrapper = FeedEntry._GEOMETRY_WRAPPERS.get(geometry_class)
            if wrapper is not None:
                return wrapper(geometry)
        _LOGGER.debug("Not implemented: %s", type(geometry))
        return None

    @property
    def coordinates(self) -> tuple[float | None, float | None] | None:
        """Return the best coordinates (latitude, longitude) of this entry."""
        # This looks for the first point in the list of geometries. If there
        # is no point then return the first entry.
        if self.geometries and len(self.geometries) >= 1:
            for entry in self.geometries:
                if isinstance(entry, Point):
                    return GeoJsonDistanceHelper.extract_coordinates(entry)
            # No point found.
            return GeoJsonDistanceHelper.extract_coordinates(self.geometries[0])
        return None

    @property
    @abstractmethod
    def title(self) -> str | None:
        """Return the title of this entry."""
        return None

    @property
    @abstractmethod
    def external_id(self) -> str | None:
        """Return the external id of this entry."""
        return None

    @property
    def attribution(self) -> str | None:
        """Return the attribution of this entry."""
        return None

    @property
    def distance_to_home(self) -> float:
        """Return the distance in km of this entry to the home coordinates."""
        # This goes through all geometries and reports back the closest
        # distance to any of them.
        distance = float("inf")
        if self.geometries and len(self.geometries) >= 1:
            for geometry in self.geometries:
                distance = min(
                    distance,
                    GeoJsonDistanceHelper.distance_to_geometry(
                        self._home_coordinates, geometry
                    ),
                )
        return distance

    def _search_in_feature(self, name):
        """Find an attribute in the feature object."""
        if self._feature and name in self._feature:
            return self._feature[name]
        return None

    def _search_in_properties(self, name):
        """Find an attribute in the feed entry's properties."""
        if (
            self._feature
            and self._feature.properties
            and name in self._feature.properties
        ):
            return self._feature.properties[name]
        return None
