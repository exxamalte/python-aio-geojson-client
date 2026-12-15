"""Test geometries."""

import pytest

from aio_geojson_client.geometries import Line, Point, Polygon


def test_point():
    """Test point."""
    point = Point(-37.1234, 149.2345)
    assert point.latitude == -37.1234
    assert point.longitude == 149.2345
    assert repr(point) == "<Point(latitude=-37.1234, longitude=149.2345)>"


def test_point_equality():
    """Test points."""
    point1 = Point(10.0, 15.0)
    point2 = Point(10.0, 15.0)
    assert point1 == point2
    assert hash(point1) == hash(point2)
    assert len({point1, point2}) == 1


def test_polygon():
    """Test polygon."""
    polygon = Polygon(
        [
            Point(-30.1, 150.1),
            Point(-30.2, 150.2),
            Point(-30.4, 150.4),
            Point(-30.8, 150.8),
            Point(-30.1, 150.1),
        ]
    )
    assert len(polygon.points) == 5
    assert polygon.centroid.latitude == pytest.approx(-30.375)
    assert polygon.centroid.longitude == pytest.approx(150.375)
    assert (
        repr(polygon) == "<Polygon(centroid="
        "<Point(latitude=-30.375, longitude=150.375)>)>"
    )


def test_polygon_equality():
    """Test points."""
    polygon1 = Polygon(
        [
            Point(30.0, 30.0),
            Point(30.0, 35.0),
            Point(35.0, 35.0),
            Point(35.0, 30.0),
            Point(30.0, 30.0),
        ]
    )
    polygon2 = Polygon(
        [
            Point(30.0, 30.0),
            Point(30.0, 35.0),
            Point(35.0, 35.0),
            Point(35.0, 30.0),
            Point(30.0, 30.0),
        ]
    )
    assert polygon1 == polygon2
    assert hash(polygon1) == hash(polygon2)
    assert len({polygon1, polygon2}) == 1


def test_point_in_polygon_1():
    """Test if point is in polygon."""
    polygon = Polygon(
        [Point(30.0, 30.0), Point(30.0, 35.0), Point(35.0, 35.0), Point(30.0, 30.0)]
    )
    # 1. Outside
    assert not polygon.is_inside(Point(20.0, 20.0))
    # 2. Inside
    assert polygon.is_inside(Point(31.0, 32.0))
    # 3. Inside
    assert polygon.is_inside(Point(30.0, 32.0))
    # 4. Inside
    assert polygon.is_inside(Point(30.0, 35.0))
    # 5. Outside
    assert not polygon.is_inside(Point(34.0, 31.0))


def test_point_in_polygon_2():
    """Test if point is in polygon."""
    polygon = Polygon(
        [
            Point(30.0, -30.0),
            Point(30.0, -25.0),
            Point(35.0, -25.0),
            Point(30.0, -30.0),
        ]
    )
    # 1. Outside
    assert not polygon.is_inside(Point(20.0, -40.0))
    # 2. Inside
    assert polygon.is_inside(Point(31.0, -28.0))
    # 3. Inside
    assert polygon.is_inside(Point(30.0, -28.0))
    # 4. Inside
    assert polygon.is_inside(Point(30.0, -25.0))
    # 5. Outside
    assert not polygon.is_inside(Point(34.0, -29.0))
    # 6. Invalid point
    assert not polygon.is_inside(None)


def test_polygon_centroid_closed_ring():
    """Test the closing point of a ring doesn't bias the centroid."""
    polygon = Polygon(
        [
            Point(0.0, 0.0),
            Point(0.0, 2.0),
            Point(2.0, 2.0),
            Point(2.0, 0.0),
            Point(0.0, 0.0),
        ]
    )
    assert polygon.centroid.latitude == pytest.approx(1.0)
    assert polygon.centroid.longitude == pytest.approx(1.0)


def test_polygon_centroid_unclosed_ring():
    """Test the centroid of a ring that isn't closed explicitly."""
    polygon = Polygon(
        [Point(0.0, 0.0), Point(0.0, 2.0), Point(2.0, 2.0), Point(2.0, 0.0)]
    )
    assert polygon.centroid.latitude == pytest.approx(1.0)
    assert polygon.centroid.longitude == pytest.approx(1.0)


def test_polygon_unclosed_ring():
    """Test polygon with a ring that isn't closed explicitly."""
    polygon = Polygon(
        [
            Point(30.0, 150.0),
            Point(30.0, 151.0),
            Point(31.0, 151.0),
            Point(31.0, 150.0),
        ]
    )
    # The closing edge from the last to the first point is added implicitly.
    assert len(polygon.edges) == 4
    assert polygon.edges[-1] == (Point(31.0, 150.0), Point(30.0, 150.0))
    assert polygon.is_inside(Point(30.5, 150.5))
    assert not polygon.is_inside(Point(30.5, 149.9))


def test_line():
    """Test line."""
    line = Line(
        [
            Point(-30.0, 150.0),
            Point(-30.5, 151.0),
            Point(-31.0, 152.0),
        ]
    )
    assert len(line.points) == 3
    assert len(line.edges) == 2
    assert line.centroid.latitude == -30.5
    assert line.centroid.longitude == 151.0
    assert repr(line) == "<Line(centroid=<Point(latitude=-30.5, longitude=151.0)>)>"


def test_line_equality():
    """Test lines."""
    line1 = Line([Point(30.0, 30.0), Point(31.0, 31.0)])
    line2 = Line([Point(30.0, 30.0), Point(31.0, 31.0)])
    assert line1 == line2
    assert hash(line1) == hash(line2)
    assert len({line1, line2}) == 1


def test_geometry_equality_with_other_types():
    """Test geometries are not equal to objects of other types."""
    point = Point(30.0, 31.0)
    line = Line([Point(30.0, 31.0), Point(31.0, 32.0)])
    polygon = Polygon([Point(30.0, 31.0), Point(31.0, 32.0), Point(30.0, 31.0)])
    assert point != "point"
    assert point != line
    assert line != polygon
    assert polygon != line
    assert point != None  # noqa: E711
