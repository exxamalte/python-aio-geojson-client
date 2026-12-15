"""Test for the generic geojson feed manager."""

import asyncio
from http import HTTPStatus
from unittest import mock as async_mock
from unittest.mock import AsyncMock, MagicMock

import aiohttp
import pytest

from aio_geojson_client.consts import UPDATE_OK, UPDATE_OK_NO_DATA
from aio_geojson_client.feed_manager import FeedManagerBase
from aio_geojson_client.filter_definition import GeoJsonFeedFilterDefinition
from tests import MockGeoJsonFeed
from tests.utils import load_fixture


@pytest.mark.asyncio
async def test_feed_manager(mock_aiointercept):
    """Test the feed manager."""
    home_coordinates = (-31.0, 151.0)
    mock_aiointercept.get(
        "http://test.url/testpath",
        status=HTTPStatus.OK,
        body=load_fixture("generic_feed_1.json"),
    )

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(websession, home_coordinates, "http://test.url/testpath")

        # This will just record calls and keep track of external ids.
        generated_entity_external_ids = []
        updated_entity_external_ids = []
        removed_entity_external_ids = []

        async def _generate_entity(external_id):
            """Generate new entity."""
            generated_entity_external_ids.append(external_id)

        async def _update_entity(external_id):
            """Update entity."""
            updated_entity_external_ids.append(external_id)

        async def _remove_entity(external_id):
            """Remove entity."""
            removed_entity_external_ids.append(external_id)

        feed_manager = FeedManagerBase(
            feed, _generate_entity, _update_entity, _remove_entity
        )
        assert (
            repr(feed_manager) == "<FeedManagerBase(feed=<"
            "MockGeoJsonFeed(home=(-31.0, 151.0), "
            "url=http://test.url/testpath, "
            "radius=None)>)>"
        )
        await feed_manager.update()
        entries = feed_manager.feed_entries
        assert entries is not None
        assert len(entries) == 5
        assert feed_manager.last_update is not None
        assert feed_manager.last_timestamp is None

        assert len(generated_entity_external_ids) == 5
        assert len(updated_entity_external_ids) == 0
        assert len(removed_entity_external_ids) == 0

        feed_entry = entries.get("3456")
        assert feed_entry.title == "Title 1"
        assert feed_entry.external_id == "3456"
        assert feed_entry.coordinates == (-37.2345, 149.1234)
        assert round(abs(feed_entry.distance_to_home - 714.4), 1) == 0
        assert repr(feed_entry) == "<MockFeedEntry(id=3456)>"

        feed_entry = entries.get("4567")
        assert feed_entry.title == "Title 2"
        assert feed_entry.external_id == "4567"

        feed_entry = entries.get("Title 3")
        assert feed_entry.title == "Title 3"
        assert feed_entry.external_id == "Title 3"

        external_id = hash((-37.8901, 149.7890))
        feed_entry = entries.get(external_id)
        assert feed_entry.title is None
        assert feed_entry.external_id == external_id

        feed_entry = entries.get("7890")
        assert feed_entry.title == "Title 5"
        assert feed_entry.external_id == "7890"

        # Simulate an update with several changes.
        generated_entity_external_ids.clear()
        updated_entity_external_ids.clear()
        removed_entity_external_ids.clear()

        mock_aiointercept.get(
            "http://test.url/testpath",
            status=HTTPStatus.OK,
            body=load_fixture("generic_feed_2.json"),
        )

        await feed_manager.update()
        entries = feed_manager.feed_entries
        assert entries is not None
        assert len(entries) == 3
        assert len(generated_entity_external_ids) == 1
        assert len(updated_entity_external_ids) == 2
        assert len(removed_entity_external_ids) == 3

        feed_entry = entries.get("3456")
        assert feed_entry.title == "Title 1 UPDATED"

        feed_entry = entries.get("4567")
        assert feed_entry.title == "Title 2"

        feed_entry = entries.get("8901")
        assert feed_entry.title == "Title 6"

        # Simulate an update with no data.
        generated_entity_external_ids.clear()
        updated_entity_external_ids.clear()
        removed_entity_external_ids.clear()

        with async_mock.patch(
            "aio_geojson_client.feed.GeoJsonFeed._fetch",
            new_callable=async_mock.AsyncMock,
        ) as mock_fetch:
            mock_fetch.return_value = (UPDATE_OK_NO_DATA, None)

            await feed_manager.update()
            entries = feed_manager.feed_entries

            assert len(entries) == 3
            assert len(generated_entity_external_ids) == 0
            assert len(updated_entity_external_ids) == 0
            assert len(removed_entity_external_ids) == 0

        # Simulate an update producing an error.
        generated_entity_external_ids.clear()
        updated_entity_external_ids.clear()
        removed_entity_external_ids.clear()

        mock_aiointercept.get(
            "http://test.url/testpath", status=HTTPStatus.INTERNAL_SERVER_ERROR
        )

        await feed_manager.update()
        entries = feed_manager.feed_entries

        assert len(entries) == 0
        assert len(generated_entity_external_ids) == 0
        assert len(updated_entity_external_ids) == 0
        assert len(removed_entity_external_ids) == 3

        # Simulate an update with dynamic filter.
        generated_entity_external_ids.clear()
        updated_entity_external_ids.clear()
        removed_entity_external_ids.clear()

        mock_aiointercept.get(
            "http://test.url/testpath",
            status=HTTPStatus.OK,
            body=load_fixture("generic_feed_1.json"),
        )
        await feed_manager.update_override(
            filter_overrides=GeoJsonFeedFilterDefinition(radius=750.0)
        )
        entries = feed_manager.feed_entries
        assert entries is not None
        assert len(entries) == 2
        assert feed_manager.last_update is not None
        assert feed_manager.last_timestamp is None


@pytest.mark.asyncio
async def test_feed_manager_with_status_callback(mock_aiointercept):
    """Test the feed manager."""
    home_coordinates = (-31.0, 151.0)
    mock_aiointercept.get(
        "http://test.url/testpath",
        status=HTTPStatus.OK,
        body=load_fixture("generic_feed_1.json"),
    )

    async with aiohttp.ClientSession() as websession:
        feed = MockGeoJsonFeed(websession, home_coordinates, "http://test.url/testpath")

        # This will just record calls and keep track of external ids.
        generated_entity_external_ids = []
        updated_entity_external_ids = []
        removed_entity_external_ids = []
        status_update = []

        async def _generate_entity(external_id):
            """Generate new entity."""
            generated_entity_external_ids.append(external_id)

        async def _update_entity(external_id):
            """Update entity."""
            updated_entity_external_ids.append(external_id)

        async def _remove_entity(external_id):
            """Remove entity."""
            removed_entity_external_ids.append(external_id)

        async def _status(status_details):
            """Capture status update details."""
            status_update.append(status_details)

        feed_manager = FeedManagerBase(
            feed, _generate_entity, _update_entity, _remove_entity, _status
        )
        assert (
            repr(feed_manager) == "<FeedManagerBase(feed=<"
            "MockGeoJsonFeed(home=(-31.0, 151.0), "
            "url=http://test.url/testpath, "
            "radius=None)>)>"
        )
        await feed_manager.update()
        entries = feed_manager.feed_entries
        assert entries is not None
        assert len(entries) == 5
        assert feed_manager.last_update is not None
        assert feed_manager.last_timestamp is None

        assert len(generated_entity_external_ids) == 5
        assert len(updated_entity_external_ids) == 0
        assert len(removed_entity_external_ids) == 0

        assert status_update[0].status == "OK"
        assert status_update[0].last_update is not None
        last_update_successful = status_update[0].last_update_successful
        assert status_update[0].last_update == last_update_successful
        assert status_update[0].last_timestamp is None
        assert status_update[0].total == 5
        assert status_update[0].created == 5
        assert status_update[0].updated == 0
        assert status_update[0].removed == 0
        assert (
            repr(status_update[0]) == f"<StatusUpdate("
            f"OK@{status_update[0].last_update})>"
        )

        # Simulate an update with no data.
        generated_entity_external_ids.clear()
        updated_entity_external_ids.clear()
        removed_entity_external_ids.clear()
        status_update.clear()

        mock_aiointercept.get(
            "http://test.url/testpath", status=HTTPStatus.INTERNAL_SERVER_ERROR
        )

        await feed_manager.update()
        entries = feed_manager.feed_entries

        assert len(entries) == 0
        assert len(generated_entity_external_ids) == 0
        assert len(updated_entity_external_ids) == 0
        assert len(removed_entity_external_ids) == 5

        assert status_update[0].status == "ERROR"
        assert status_update[0].last_update is not None
        assert status_update[0].last_update_successful is not None
        assert status_update[0].last_update_successful == last_update_successful
        assert status_update[0].total == 0


@pytest.mark.asyncio
async def test_feed_manager_update_ok_without_entries():
    """Test the feed manager handles a successful update without entries."""
    feed = MagicMock()
    feed.update = AsyncMock(return_value=(UPDATE_OK, None))

    generated_entity_external_ids = []
    updated_entity_external_ids = []
    removed_entity_external_ids = []
    status_update = []

    async def _generate_entity(external_id):
        """Generate new entity."""
        generated_entity_external_ids.append(external_id)

    async def _update_entity(external_id):
        """Update entity."""
        updated_entity_external_ids.append(external_id)

    async def _remove_entity(external_id):
        """Remove entity."""
        removed_entity_external_ids.append(external_id)

    async def _status(status_details):
        """Capture status update details."""
        status_update.append(status_details)

    feed_manager = FeedManagerBase(
        feed, _generate_entity, _update_entity, _remove_entity, _status
    )
    await feed_manager.update()
    assert feed_manager.feed_entries == {}
    assert feed_manager.last_update is not None
    assert feed_manager.last_update_successful is not None
    assert len(generated_entity_external_ids) == 0
    assert len(updated_entity_external_ids) == 0
    assert len(removed_entity_external_ids) == 0
    assert status_update[0].status == UPDATE_OK
    assert status_update[0].total == 0


@pytest.mark.asyncio
async def test_feed_manager_concurrent_updates():
    """Test overlapping updates do not create the same entity twice."""

    class _Entry:
        external_id = "a"

    async def _update():
        await asyncio.sleep(0.01)
        return UPDATE_OK, [_Entry()]

    feed = MagicMock()
    feed.update = _update

    generated_entity_external_ids = []

    async def _generate_entity(external_id):
        """Generate new entity."""
        await asyncio.sleep(0.01)
        generated_entity_external_ids.append(external_id)

    async def _noop(external_id):
        """Do nothing."""

    feed_manager = FeedManagerBase(feed, _generate_entity, _noop, _noop)
    await asyncio.gather(feed_manager.update(), feed_manager.update())
    assert generated_entity_external_ids == ["a"]


@pytest.mark.asyncio
async def test_feed_manager_skips_entries_without_external_id(caplog):
    """Test entries without an external id are skipped with a warning."""

    class _Entry:
        def __init__(self, external_id):
            self.external_id = external_id

    feed = MagicMock()
    feed.update = AsyncMock(return_value=(UPDATE_OK, [_Entry(None), _Entry("a")]))

    generated_entity_external_ids = []
    status_update = []

    async def _generate_entity(external_id):
        """Generate new entity."""
        generated_entity_external_ids.append(external_id)

    async def _noop(external_id):
        """Do nothing."""

    async def _status(status_details):
        """Capture status update details."""
        status_update.append(status_details)

    feed_manager = FeedManagerBase(feed, _generate_entity, _noop, _noop, _status)
    await feed_manager.update()
    assert generated_entity_external_ids == ["a"]
    assert list(feed_manager.feed_entries) == ["a"]
    assert status_update[0].total == 1
    assert status_update[0].created == 1
    assert "without external id" in caplog.text


def test_filter_definition():
    """Test the filter definition."""
    filter_definition = GeoJsonFeedFilterDefinition()
    assert filter_definition.radius is None
    filter_definition.radius = 100.0
    assert filter_definition.radius == 100.0
    filter_definition.radius = None
    assert filter_definition.radius is None
