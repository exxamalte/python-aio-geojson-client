"""Test for the generic geojson feed entry."""

import geojson

from aio_geojson_client.feed_entry import FeedEntry
from tests import MockSimpleFeedEntry


def test_simple_feed_entry():
    """Test feed entry behaviour."""
    feed_entry = MockSimpleFeedEntry(None, None)
    assert repr(feed_entry) == "<MockSimpleFeedEntry(id=mock id)>"
    assert feed_entry.geometries is None
    assert feed_entry.coordinates is None
    assert feed_entry.title == "mock title"
    assert feed_entry.external_id == "mock id"
    assert feed_entry.attribution is None


def test_wrap_unsupported_geometry():
    """Test wrapping an unsupported geometry returns None."""
    # LinearRing is not a GeoJSON feature geometry type and is parsed
    # into a plain dict by the geojson library.
    geometry = geojson.loads(
        '{"type": "LinearRing", "coordinates": [[0, 0], [1, 1], [0, 0]]}'
    )
    assert FeedEntry._wrap(geometry) is None  # noqa: SLF001


def test_wrap_invalid_coordinates():
    """Test wrapping geometries with invalid coordinates returns None.

    The geojson library rejects null coordinates at parse time, so the
    coordinates of the parsed objects are mutated to simulate malformed
    data coming from custom subclasses or handcrafted objects.
    """
    point = geojson.Point((0.0, 0.0))
    point.coordinates = (None, None)
    assert FeedEntry._wrap(point) is None  # noqa: SLF001
    polygon = geojson.loads('{"type": "Polygon", "coordinates": []}')
    assert FeedEntry._wrap(polygon) is None  # noqa: SLF001
    multi_polygon = geojson.loads('{"type": "MultiPolygon", "coordinates": [[]]}')
    assert FeedEntry._wrap(multi_polygon) is None  # noqa: SLF001
    collection = geojson.GeometryCollection([geojson.Point((0.0, 0.0))])
    collection.geometries[0].coordinates = (None, None)
    assert FeedEntry._wrap(collection) is None  # noqa: SLF001
