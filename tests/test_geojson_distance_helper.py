"""Tests for base classes."""

from unittest.mock import ANY, MagicMock

import pytest

from aio_geojson_client.geojson_distance_helper import GeoJsonDistanceHelper
from aio_geojson_client.geometries.line import Line
from aio_geojson_client.geometries.point import Point
from aio_geojson_client.geometries.polygon import Polygon


def test_extract_coordinates_from_point():
    """Test extracting coordinates from point."""
    point = Point(-30.0, 151.0)
    latitude, longitude = GeoJsonDistanceHelper.extract_coordinates(point)
    assert latitude == -30.0
    assert longitude == 151.0


def test_extract_coordinates_from_polygon():
    """Test extracting coordinates from polygon."""
    polygon = Polygon(
        [
            Point(-30.0, 151.0),
            Point(-30.0, 151.5),
            Point(-30.5, 151.5),
            Point(-30.5, 151.0),
            Point(-30.0, 151.0),
        ]
    )
    latitude, longitude = GeoJsonDistanceHelper.extract_coordinates(polygon)
    assert latitude == pytest.approx(-30.2, 0.1)
    assert longitude == pytest.approx(151.2, 0.1)


def test_extract_coordinates_from_unsupported_geometry():
    """Test extracting coordinates from unsupported geometry."""
    mock_unsupported_geometry = MagicMock()
    latitude, longitude = GeoJsonDistanceHelper.extract_coordinates(
        mock_unsupported_geometry
    )
    assert latitude is None
    assert longitude is None


def test_distance_to_point():
    """Test calculating distance to point."""
    home_coordinates = (-31.0, 150.0)
    point = Point(-30.0, 151.0)
    distance = GeoJsonDistanceHelper.distance_to_geometry(home_coordinates, point)
    assert distance == pytest.approx(146.8, 0.1)


def test_distance_to_polygon_1():
    """Test calculating distance to point."""
    home_coordinates = (-31.0, 150.0)
    polygon = Polygon(
        [
            Point(-30.0, 151.0),
            Point(-30.0, 151.5),
            Point(-30.5, 151.5),
            Point(-30.5, 151.0),
            Point(-30.0, 151.0),
        ]
    )
    distance = GeoJsonDistanceHelper.distance_to_geometry(home_coordinates, polygon)
    assert distance == pytest.approx(110.6, 0.1)


def test_distance_to_polygon_2():
    """Test calculating distance to polygon."""
    home_coordinates = (-30.2, 151.2)
    polygon = Polygon(
        [
            Point(-30.0, 151.0),
            Point(-30.0, 151.5),
            Point(-30.5, 151.5),
            Point(-30.5, 151.0),
            Point(-30.0, 151.0),
        ]
    )
    distance = GeoJsonDistanceHelper.distance_to_geometry(home_coordinates, polygon)
    assert distance == pytest.approx(0.0, 0.1)


def test_distance_to_polygon_3():
    """Test calculating distance to polygon."""
    home_coordinates = (-29.0, 151.2)
    polygon = Polygon(
        [
            Point(-30.0, 151.0),
            Point(-30.0, 151.5),
            Point(-30.5, 151.5),
            Point(-30.5, 151.0),
            Point(-30.0, 151.0),
        ]
    )
    distance = GeoJsonDistanceHelper.distance_to_geometry(home_coordinates, polygon)
    assert distance == pytest.approx(111.2, 0.1)


def test_distance_to_polygon_4():
    """Test calculating distance to polygon."""
    home_coordinates = (30.0, 151.3)
    polygon = Polygon(
        [
            Point(30.0, 151.0),
            Point(30.0, 151.5),
            Point(30.5, 151.5),
            Point(30.5, 151.0),
            Point(30.0, 151.0),
        ]
    )
    distance = GeoJsonDistanceHelper.distance_to_geometry(home_coordinates, polygon)
    assert distance == pytest.approx(0.0, 0.1)


def test_distance_to_polygon_5():
    """Test calculating distance to polygon."""
    polygon = Polygon(
        [
            Point(30.0, 179.0),
            Point(30.0, -179.5),
            Point(30.5, -179.5),
            Point(30.5, 179.0),
            Point(30.0, 179.0),
        ]
    )
    home_coordinates = (30.2, -177.0)
    distance = GeoJsonDistanceHelper.distance_to_geometry(home_coordinates, polygon)
    assert distance == pytest.approx(240.3, 0.1)
    home_coordinates = (30.1, 178.0)
    distance = GeoJsonDistanceHelper.distance_to_geometry(home_coordinates, polygon)
    assert distance == pytest.approx(96.2, 0.1)
    home_coordinates = (31.0, -179.8)
    distance = GeoJsonDistanceHelper.distance_to_geometry(home_coordinates, polygon)
    assert distance == pytest.approx(55.6, 0.1)
    home_coordinates = (31.0, 179.8)
    distance = GeoJsonDistanceHelper.distance_to_geometry(home_coordinates, polygon)
    assert distance == pytest.approx(55.6, 0.1)


def test_distance_to_polygon_6():
    """Test calculating distance to polygon."""
    polygon = Polygon(
        [
            Point(-30.0, 179.0),
            Point(-30.0, -179.5),
            Point(-29.5, -179.5),
            Point(-29.5, 179.0),
            Point(-30.0, 179.0),
        ]
    )
    home_coordinates = (-29.8, -177.0)
    distance = GeoJsonDistanceHelper.distance_to_geometry(home_coordinates, polygon)
    assert distance == pytest.approx(241.2, 0.1)
    home_coordinates = (-29.9, 178.0)
    distance = GeoJsonDistanceHelper.distance_to_geometry(home_coordinates, polygon)
    assert distance == pytest.approx(96.4, 0.1)
    home_coordinates = (-29.0, -179.8)
    distance = GeoJsonDistanceHelper.distance_to_geometry(home_coordinates, polygon)
    assert distance == pytest.approx(55.6, 0.1)
    home_coordinates = (-29.0, 179.8)
    distance = GeoJsonDistanceHelper.distance_to_geometry(home_coordinates, polygon)
    assert distance == pytest.approx(55.6, 0.1)


@pytest.mark.parametrize("longitude", [179.95, -179.95])
def test_distance_inside_antimeridian_polygon(longitude):
    """Keep points on either side of an antimeridian-crossing ring inside it."""
    polygon = Polygon(
        [
            Point(30.0, 179.9),
            Point(30.0, -179.9),
            Point(30.5, -179.9),
            Point(30.5, 179.9),
        ]
    )
    assert GeoJsonDistanceHelper.distance_to_geometry((30.2, longitude), polygon) == 0.0


def test_distance_to_unsupported_geometry():
    """Test calculating distance to unsupported geometry."""
    home_coordinates = (-31.0, 150.0)
    mock_unsupported_geometry = MagicMock()
    distance = GeoJsonDistanceHelper.distance_to_geometry(
        home_coordinates, mock_unsupported_geometry
    )
    assert distance == float("inf")


def test_perpendicular_point_edge_case():
    """Test edge case when calculating perpendicular point."""
    edge = (Point(-31.0, 150.0), Point(-31.0, 150.0))
    result = GeoJsonDistanceHelper._perpendicular_point(edge, ANY)  # noqa: SLF001
    assert result is None


def test_perpendicular_point_outside_segment():
    """Test perpendicular point beyond the end of the edge."""
    edge = (Point(-31.0, 150.0), Point(-32.0, 151.0))
    result = GeoJsonDistanceHelper._perpendicular_point(  # noqa: SLF001
        edge, Point(-35.0, 154.0)
    )
    assert result is None


def test_perpendicular_point_negative_slope():
    """Test perpendicular point for an edge with a negative slope.

    Longitude increases while latitude decreases. The old implementation
    mirrored such edges and was unable to find the perpendicular point.
    """
    edge = (Point(-31.0, 150.0), Point(-32.0, 151.0))
    point = Point(-31.3, 150.3)
    result = GeoJsonDistanceHelper._perpendicular_point(edge, point)  # noqa: SLF001
    assert result is not None
    assert result.latitude == pytest.approx(-31.3, abs=1e-9)
    assert result.longitude == pytest.approx(150.3, abs=1e-9)


def test_extract_coordinates_from_line():
    """Test extracting coordinates from line."""
    line = Line([Point(-30.0, 151.0), Point(-30.5, 151.5)])
    latitude, longitude = GeoJsonDistanceHelper.extract_coordinates(line)
    assert latitude == pytest.approx(-30.25)
    assert longitude == pytest.approx(151.25)


def test_distance_to_line():
    """Test calculating distance to a line."""
    line = Line([Point(-31.0, 150.0), Point(-32.0, 151.0)])
    # Home coordinates are on the line itself.
    distance = GeoJsonDistanceHelper.distance_to_geometry((-31.5, 150.5), line)
    assert distance == pytest.approx(0.0, abs=1e-6)
    # Home coordinates are off the line.
    distance = GeoJsonDistanceHelper.distance_to_geometry((-31.0, 151.0), line)
    assert distance == pytest.approx(73.1, abs=0.1)


def test_distance_to_unclosed_polygon():
    """Test calculating distance to a polygon with an unclosed ring."""
    polygon = Polygon(
        [
            Point(30.0, 150.0),
            Point(30.0, 151.0),
            Point(31.0, 151.0),
            Point(31.0, 150.0),
        ]
    )
    # Coordinates are right next to the implicit closing edge at longitude
    # 150.0, while the closest polygon point is more than 50 km away.
    distance = GeoJsonDistanceHelper.distance_to_geometry((30.5, 149.98), polygon)
    assert distance == pytest.approx(1.9, abs=0.1)
