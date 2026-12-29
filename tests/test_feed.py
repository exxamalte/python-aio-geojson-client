"""Test for the generic geojson feed."""

import asyncio
from datetime import UTC, datetime
from http import HTTPStatus
import json
from unittest.mock import MagicMock

import aiohttp
from aiohttp import ClientOSError
import pytest

from aio_geojson_client.consts import UPDATE_ERROR, UPDATE_OK, UPDATE_OK_NO_DATA
from aio_geojson_client.filter_definition import GeoJsonFeedFilterDefinition
from aio_geojson_client.geometries.line import Line
from aio_geojson_client.geometries.point import Point
from aio_geojson_client.geometries.polygon import Polygon
from tests import MockGeoJsonFeed
from tests.utils import load_fixture

LAST_TIMESTAMP = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


@pytest.mark.asyncio
async def test_update_ok(mock_aiointercept):
    """Test updating feed is ok."""
    home_coordinates = (-31.0, 151.0)
    mock_aiointercept.get(
        "http://test.url/testpath",
        status=HTTPStatus.OK,
        body=load_fixture("generic_feed_1.json"),
    )

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(websession, home_coordinates, "http://test.url/testpath")
        assert (
            repr(feed) == "<MockGeoJsonFeed(home=(-31.0, 151.0), "
            "url=http://test.url/testpath, radius=None)>"
        )
        status, entries = await feed.update()
        assert status == UPDATE_OK
        assert entries is not None
        assert len(entries) == 5

        feed_entry = entries[0]
        assert feed_entry is not None
        assert feed_entry.title == "Title 1"
        assert feed_entry.external_id == "3456"
        assert feed_entry.coordinates == (-37.2345, 149.1234)
        assert round(abs(feed_entry.distance_to_home - 714.4), 1) == 0
        assert repr(feed_entry) == "<MockFeedEntry(id=3456)>"

        feed_entry = entries[1]
        assert feed_entry is not None
        assert feed_entry.title == "Title 2"
        assert feed_entry.external_id == "4567"

        feed_entry = entries[2]
        assert feed_entry is not None
        assert feed_entry.title == "Title 3"
        assert feed_entry.external_id == "Title 3"

        feed_entry = entries[3]
        assert feed_entry is not None
        assert feed_entry.title is None
        assert feed_entry.external_id == hash(feed_entry.coordinates)

        feed_entry = entries[4]
        assert feed_entry is not None
        assert feed_entry.title == "Title 5"
        assert feed_entry.external_id == "7890"


@pytest.mark.asyncio
async def test_update_ok_with_filtering(mock_aiointercept):
    """Test updating feed is ok."""
    home_coordinates = (-37.0, 150.0)
    mock_aiointercept.get(
        "http://test.url/testpath",
        status=HTTPStatus.OK,
        body=load_fixture("generic_feed_1.json"),
    )

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(
            websession, home_coordinates, "http://test.url/testpath", filter_radius=90.0
        )
        status, entries = await feed.update()
        assert status == UPDATE_OK
        assert entries is not None
        assert len(entries) == 4
        assert round(abs(entries[0].distance_to_home - 82.0), 1) == 0
        assert round(abs(entries[1].distance_to_home - 77.0), 1) == 0
        assert round(abs(entries[2].distance_to_home - 84.6), 1) == 0


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("home_coordinates", "expected_titles"),
    [((51.5, -0.02), ["Area", "Line"]), ((51.5, 10.0), [])],
)
async def test_update_filters_geometries_across_prime_meridian(
    mock_aiointercept, home_coordinates, expected_titles
):
    """Filter Greenwich-crossing geometries by their actual distance."""
    url = "http://test.url/testpath"
    geometries = [
        {
            "type": "Polygon",
            "coordinates": [
                [
                    (-0.1, 51.45),
                    (0.1, 51.45),
                    (0.1, 51.55),
                    (-0.1, 51.55),
                    (-0.1, 51.45),
                ]
            ],
        },
        {"type": "LineString", "coordinates": [(-0.1, 51.5), (0.1, 51.5)]},
    ]
    mock_aiointercept.get(
        url,
        status=HTTPStatus.OK,
        body=json.dumps(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "properties": {"title": title},
                        "geometry": geometry,
                    }
                    for title, geometry in zip(
                        ("Area", "Line"), geometries, strict=True
                    )
                ],
            }
        ),
    )

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(websession, home_coordinates, url, filter_radius=1.0)
        status, entries = await feed.update()

    assert status == UPDATE_OK
    assert entries is not None
    assert [entry.title for entry in entries] == expected_titles
    assert all(entry.distance_to_home == pytest.approx(0.0) for entry in entries)


@pytest.mark.asyncio
async def test_update_ok_with_filter_override(mock_aiointercept):
    """Test updating feed is ok."""
    home_coordinates = (-37.0, 150.0)
    mock_aiointercept.get(
        "http://test.url/testpath",
        status=HTTPStatus.OK,
        body=load_fixture("generic_feed_1.json"),
    )

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(
            websession, home_coordinates, "http://test.url/testpath", filter_radius=60.0
        )
        status, entries = await feed.update_override(
            filter_overrides=GeoJsonFeedFilterDefinition(radius=90.0)
        )
        assert status == UPDATE_OK
        assert entries is not None
        assert len(entries) == 4
        assert round(abs(entries[0].distance_to_home - 82.0), 1) == 0
        assert round(abs(entries[1].distance_to_home - 77.0), 1) == 0
        assert round(abs(entries[2].distance_to_home - 84.6), 1) == 0


@pytest.mark.asyncio
async def test_update_geometries(mock_aiointercept):
    """Test updating feed is ok."""
    home_coordinates = (-31.0, 151.0)
    mock_aiointercept.get(
        "http://test.url/testpath",
        status=HTTPStatus.OK,
        body=load_fixture("generic_feed_3.json"),
    )

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(websession, home_coordinates, "http://test.url/testpath")
        assert (
            repr(feed) == "<MockGeoJsonFeed(home=(-31.0, 151.0), "
            "url=http://test.url/testpath, radius=None)>"
        )
        status, entries = await feed.update()
        assert status == UPDATE_OK
        assert entries is not None
        assert len(entries) == 3

        feed_entry = entries[0]
        assert feed_entry is not None
        assert feed_entry.title == "Title 1"
        assert feed_entry.external_id == "1234"
        assert isinstance(feed_entry.geometries[0], Point)
        assert feed_entry.coordinates == (-35.5, 150.5)
        assert round(abs(feed_entry.distance_to_home - 502.5), 1) == 0
        assert repr(feed_entry) == "<MockFeedEntry(id=1234)>"

        feed_entry = entries[1]
        assert feed_entry is not None
        assert feed_entry.title == "Title 2"
        assert feed_entry.external_id == "2345"
        assert isinstance(feed_entry.geometries[0], Polygon)
        assert feed_entry.coordinates == (-27.5, 152.5)

        feed_entry = entries[2]
        assert feed_entry is not None
        assert feed_entry.title == "Title 3"
        assert feed_entry.external_id == "3456"
        assert isinstance(feed_entry.geometries[0], Point)
        assert isinstance(feed_entry.geometries[1], Polygon)
        assert feed_entry.coordinates == (-35.5, 150.5)


@pytest.mark.asyncio
async def test_update_with_client_exception():
    """Test updating feed results in error."""
    home_coordinates = (-31.0, 151.0)

    async with aiohttp.ClientSession():
        mock_websession = MagicMock()
        mock_websession.request.side_effect = ClientOSError
        feed = MockGeoJsonFeed(
            mock_websession, home_coordinates, "http://test.url/badpath"
        )
        status, entries = await feed.update()
        assert status == UPDATE_ERROR
        assert feed.last_timestamp is None


@pytest.mark.asyncio
async def test_update_with_request_exception(mock_aiointercept):
    """Test updating feed results in error."""
    home_coordinates = (-31.0, 151.0)
    mock_aiointercept.get("http://test.url/testpath", status=HTTPStatus.NOT_FOUND)

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(websession, home_coordinates, "http://test.url/badpath")
        status, entries = await feed.update()
        assert status == UPDATE_ERROR
        assert feed.last_timestamp is None


@pytest.mark.asyncio
async def test_update_with_json_decode_error(mock_aiointercept):
    """Test updating feed raises exception."""
    home_coordinates = (-31.0, 151.0)
    mock_aiointercept.get(
        "http://test.url/badjson", status=HTTPStatus.OK, body="NOT JSON"
    )

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(websession, home_coordinates, "http://test.url/badjson")
        status, entries = await feed.update()
        assert status == UPDATE_ERROR
        assert entries is None


@pytest.mark.asyncio
async def test_update_with_timeout_error():
    """Test updating feed results in timeout error."""
    home_coordinates = (-31.0, 151.0)

    async with aiohttp.ClientSession():
        mock_websession = MagicMock()
        mock_websession.request.side_effect = asyncio.TimeoutError
        feed = MockGeoJsonFeed(
            mock_websession, home_coordinates, "http://test.url/goodpath"
        )
        status, entries = await feed.update()
        assert status == UPDATE_ERROR
        assert feed.last_timestamp is None


@pytest.mark.asyncio
async def test_update_ok_feed_feature(mock_aiointercept):
    """Test updating feed is ok."""
    home_coordinates = (-31.0, 151.0)
    mock_aiointercept.get(
        "http://test.url/testpath",
        status=HTTPStatus.OK,
        body=load_fixture("generic_feed_4.json"),
    )

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(websession, home_coordinates, "http://test.url/testpath")
        assert (
            repr(feed) == "<MockGeoJsonFeed(home=(-31.0, 151.0), "
            "url=http://test.url/testpath, radius=None)>"
        )
        status, entries = await feed.update()
        assert status == UPDATE_OK
        assert entries is not None
        assert len(entries) == 1

        feed_entry = entries[0]
        assert feed_entry is not None
        assert feed_entry.title == "Title 1"
        assert feed_entry.external_id == "3456"
        assert feed_entry.coordinates == (-37.2345, 149.1234)
        assert round(abs(feed_entry.distance_to_home - 714.4), 1) == 0
        assert repr(feed_entry) == "<MockFeedEntry(id=3456)>"


@pytest.mark.asyncio
async def test_update_skips_malformed_features(mock_aiointercept, caplog):
    """Test malformed features are skipped and the other entries are kept."""
    home_coordinates = (-31.0, 151.0)
    good_feature = {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [151.0, -31.0]},
        "properties": {"id": "good"},
    }
    body = {
        "type": "FeatureCollection",
        "features": [
            good_feature,
            # Polygon ring with numbers instead of coordinate pairs.
            {
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [[1, 2, 3]]},
                "properties": {"id": "bad-geometry"},
            },
            {"type": "Point", "coordinates": [151.0, -31.0]},
        ],
    }
    mock_aiointercept.get(
        "http://test.url/testpath", status=HTTPStatus.OK, body=json.dumps(body)
    )

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(websession, home_coordinates, "http://test.url/testpath")
        status, entries = await feed.update()
        assert status == UPDATE_OK
        assert [entry.external_id for entry in entries] == ["good"]

    assert caplog.text.count("Skipping malformed feature") == 1
    assert "Skipping malformed geometry" in caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "body",
    [
        '{"type": "FeatureCollection", "features": null}',
        '{"type": "FeatureCollection", "features": [null]}',
    ],
)
async def test_update_unparseable_feature_collection(mock_aiointercept, caplog, body):
    """Test a feature collection that geojson can't parse is an error."""
    home_coordinates = (-31.0, 151.0)
    mock_aiointercept.get("http://test.url/testpath", status=HTTPStatus.OK, body=body)

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(websession, home_coordinates, "http://test.url/testpath")
        status, entries = await feed.update()
        assert status == UPDATE_ERROR
        assert entries is None

    assert "Unable to parse JSON" in caplog.text


@pytest.mark.asyncio
async def test_unsupported_object(mock_aiointercept, caplog):
    """Test updating feed is ok."""
    home_coordinates = (-31.0, 151.0)
    mock_aiointercept.get(
        "http://test.url/testpath",
        status=HTTPStatus.OK,
        body=load_fixture("generic_feed_5.json"),
    )

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(websession, home_coordinates, "http://test.url/testpath")
        assert (
            repr(feed) == "<MockGeoJsonFeed(home=(-31.0, 151.0), "
            "url=http://test.url/testpath, radius=None)>"
        )
        status, entries = await feed.update()
        assert status == UPDATE_ERROR
        assert entries is None

        assert (
            "Unsupported GeoJSON object found: <class 'geojson.geometry.Point'>"
            in caplog.text
        )


@pytest.mark.asyncio
async def test_update_all_geometry_types(mock_aiointercept):
    """Test updating feed with all supported GeoJSON geometry types."""
    home_coordinates = (-31.0, 151.0)
    mock_aiointercept.get(
        "http://test.url/testpath",
        status=HTTPStatus.OK,
        body=load_fixture("generic_feed_6.json"),
    )

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(websession, home_coordinates, "http://test.url/testpath")
        status, entries = await feed.update()
        assert status == UPDATE_OK
        assert entries is not None
        assert len(entries) == 6

        # MultiPoint becomes a list of points.
        feed_entry = entries[0]
        assert feed_entry.external_id == "6101"
        assert len(feed_entry.geometries) == 2
        assert all(isinstance(geometry, Point) for geometry in feed_entry.geometries)
        assert feed_entry.coordinates == (-35.5, 150.5)

        # MultiPolygon becomes a list of polygons (outer rings only).
        feed_entry = entries[1]
        assert feed_entry.external_id == "6102"
        assert len(feed_entry.geometries) == 2
        assert all(isinstance(geometry, Polygon) for geometry in feed_entry.geometries)
        # Home is 1 degree of latitude south of the southern edge.
        assert feed_entry.distance_to_home == pytest.approx(111.2, abs=0.1)

        # LineString becomes a line.
        feed_entry = entries[2]
        assert feed_entry.external_id == "6103"
        assert len(feed_entry.geometries) == 1
        assert isinstance(feed_entry.geometries[0], Line)
        # Home is closest to the perpendicular point in the middle of the
        # line, which is nearer than both end points.
        assert feed_entry.distance_to_home == pytest.approx(73.1, abs=0.1)

        # MultiLineString becomes a list of lines.
        feed_entry = entries[3]
        assert feed_entry.external_id == "6104"
        assert len(feed_entry.geometries) == 2
        assert all(isinstance(geometry, Line) for geometry in feed_entry.geometries)

        # Polygon with an unclosed ring is treated as closed.
        feed_entry = entries[4]
        assert feed_entry.external_id == "6105"
        assert len(feed_entry.geometries) == 1
        polygon = feed_entry.geometries[0]
        assert len(polygon.points) == 4
        assert len(polygon.edges) == 4

        # Polygon with a hole is treated as if it didn't have a hole.
        feed_entry = entries[5]
        assert feed_entry.external_id == "6106"
        assert len(feed_entry.geometries) == 1
        assert len(feed_entry.geometries[0].points) == 5

        # Geometries are cached across property accesses.
        assert feed_entry.geometries is feed_entry.geometries


@pytest.mark.asyncio
async def test_update_with_zero_filter_radius(mock_aiointercept):
    """Test a filter radius of 0 filters everything but entries at home."""
    home_coordinates = (-37.0, 150.0)

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(
            websession, home_coordinates, "http://test.url/testpath", filter_radius=0.0
        )
        mock_aiointercept.get(
            "http://test.url/testpath",
            status=HTTPStatus.OK,
            body=load_fixture("generic_feed_1.json"),
        )
        status, entries = await feed.update()
        assert status == UPDATE_OK
        assert entries is not None
        assert len(entries) == 0

        # A radius of 0 works as an override as well.
        feed = MockGeoJsonFeed(
            websession, home_coordinates, "http://test.url/testpath", filter_radius=90.0
        )
        mock_aiointercept.get(
            "http://test.url/testpath",
            status=HTTPStatus.OK,
            body=load_fixture("generic_feed_1.json"),
        )
        status, entries = await feed.update_override(
            filter_overrides=GeoJsonFeedFilterDefinition(radius=0.0)
        )
        assert status == UPDATE_OK
        assert entries is not None
        assert len(entries) == 0

        # An override without a radius falls back to the feed's radius.
        mock_aiointercept.get(
            "http://test.url/testpath",
            status=HTTPStatus.OK,
            body=load_fixture("generic_feed_1.json"),
        )
        status, entries = await feed.update_override(
            filter_overrides=GeoJsonFeedFilterDefinition()
        )
        assert status == UPDATE_OK
        assert entries is not None
        assert len(entries) == 4


def test_url_for_logging():
    """Test that URLs are sanitized before being logged."""
    feed = MockGeoJsonFeed(
        MagicMock(),
        (-31.0, 151.0),
        "https://user:pass@test.url:8443/path/to/feed?api_key=SECRET#fragment",
    )
    assert feed._url_for_logging() == "https://test.url:8443/path/to/feed"  # noqa: SLF001


@pytest.mark.asyncio
class _TimestampMockGeoJsonFeed(MockGeoJsonFeed):
    """Mock geojson feed that reports a last timestamp for non-empty data."""

    def _extract_last_timestamp(self, feed_entries) -> datetime | None:
        return LAST_TIMESTAMP if feed_entries else None


@pytest.mark.asyncio
async def test_last_timestamp_reset_on_empty_data(mock_aiointercept):
    """Test the last timestamp is cleared when the feed returns no data."""
    home_coordinates = (-31.0, 151.0)
    mock_aiointercept.get(
        "http://test.url/testpath",
        status=HTTPStatus.OK,
        body=load_fixture("generic_feed_1.json"),
    )

    async with aiohttp.ClientSession() as websession:
        feed = _TimestampMockGeoJsonFeed(
            websession, home_coordinates, "http://test.url/testpath"
        )
        status, entries = await feed.update()
        assert status == UPDATE_OK
        assert feed.last_timestamp == LAST_TIMESTAMP

        # A 304 means nothing changed, so the last timestamp is kept.
        mock_aiointercept.get(
            "http://test.url/testpath", status=HTTPStatus.NOT_MODIFIED
        )
        status, entries = await feed.update()
        assert status == UPDATE_OK_NO_DATA
        assert feed.last_timestamp == LAST_TIMESTAMP

        # A response without a GeoJSON object is an error and clears the last timestamp.
        mock_aiointercept.get(
            "http://test.url/testpath", status=HTTPStatus.OK, body="null"
        )
        status, entries = await feed.update()
        assert status == UPDATE_ERROR
        assert entries is None
        assert feed.last_timestamp is None


@pytest.mark.asyncio
@pytest.mark.parametrize("body", ["null", "[]", "{}", '{"foo": 1}', "42"])
async def test_update_non_geojson_body(mock_aiointercept, body):
    """Test a valid JSON body that is not a GeoJSON Feature or FeatureCollection."""
    home_coordinates = (-31.0, 151.0)
    mock_aiointercept.get("http://test.url/testpath", status=HTTPStatus.OK, body=body)

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(websession, home_coordinates, "http://test.url/testpath")
        status, entries = await feed.update()
        assert status == UPDATE_ERROR
        assert entries is None


@pytest.mark.asyncio
async def test_update_not_modified(mock_aiointercept):
    """Test a feed response with HTTP 304 returns the no-data status."""
    home_coordinates = (-31.0, 151.0)
    mock_aiointercept.get("http://test.url/testpath", status=HTTPStatus.NOT_MODIFIED)

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(websession, home_coordinates, "http://test.url/testpath")
        status, entries = await feed.update()
        assert status == UPDATE_OK_NO_DATA
        assert entries is None
