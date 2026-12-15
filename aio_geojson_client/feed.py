"""GeoJSON Feed."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping
from datetime import datetime
from http import HTTPStatus
import logging
from typing import Generic
from urllib.parse import urlsplit, urlunsplit

import aiohttp
from aiohttp import ClientSession, client_exceptions
import geojson
from geojson import Feature, FeatureCollection

from .consts import (
    DEFAULT_REQUEST_TIMEOUT,
    T_FEED_ENTRY,
    T_FILTER_DEFINITION,
    UPDATE_ERROR,
    UPDATE_OK,
    UPDATE_OK_NO_DATA,
)
from .exceptions import MALFORMED_DATA_ERRORS

_LOGGER = logging.getLogger(__name__)


class GeoJsonFeed(ABC, Generic[T_FEED_ENTRY]):
    """Geo JSON feed base class."""

    def __init__(
        self,
        websession: ClientSession,
        home_coordinates: tuple[float, float],
        url: str,
        filter_radius: float | None = None,
    ):
        """Initialise this service."""
        self._websession = websession
        self._home_coordinates = home_coordinates
        self._filter_radius = filter_radius
        self._url = url
        self._last_timestamp: datetime | None = None

    def __repr__(self):
        """Return string representation of this feed."""
        return f"<{self.__class__.__name__}(home={self._home_coordinates}, url={self._url}, radius={self._filter_radius})>"

    @abstractmethod
    def _new_entry(
        self,
        home_coordinates: tuple[float, float],
        feature: Feature,
        global_data: dict | None,
    ) -> T_FEED_ENTRY:
        """Generate a new entry."""

    def _client_session_timeout(self) -> int:
        """Define client session timeout in seconds. Override if necessary."""
        return DEFAULT_REQUEST_TIMEOUT

    def _url_for_logging(self) -> str:
        """Return the feed URL safe to be included in log messages.

        Query strings frequently contain API keys and other credentials, so
        they are stripped from the URL before logging.
        """
        try:
            parts = urlsplit(self._url)
            # Remove credentials from the network location as well.
            netloc = parts.netloc.rpartition("@")[2]
            return urlunsplit((parts.scheme, netloc, parts.path, "", ""))
        except ValueError:
            return "invalid URL"

    async def _update_internal(
        self, filter_function: Callable[[list[T_FEED_ENTRY]], list[T_FEED_ENTRY]]
    ) -> tuple[str, list[T_FEED_ENTRY] | None]:
        """Update from external source and return filtered entries."""
        status, data = await self._fetch()
        if status == UPDATE_OK:
            if not isinstance(data, (Feature, FeatureCollection)):
                _LOGGER.warning("Unsupported GeoJSON object found: %s", type(data))
                self._last_timestamp = None
                return UPDATE_ERROR, None
            entries: list = []
            global_data = self._extract_from_feed(data)
            # Extract data from feed entries.
            features = [data] if isinstance(data, Feature) else data.features
            for feature in features:
                if not isinstance(feature, Feature):
                    _LOGGER.warning("Skipping malformed feature: %s", feature)
                    continue
                try:
                    entries.append(
                        self._new_entry(self._home_coordinates, feature, global_data)
                    )
                except MALFORMED_DATA_ERRORS as ex:
                    _LOGGER.warning("Skipping malformed feature: %s", ex)
            filtered_entries = filter_function(entries)
            self._last_timestamp = self._extract_last_timestamp(filtered_entries)
            return UPDATE_OK, filtered_entries
        if status == UPDATE_OK_NO_DATA:
            # Happens for example if the server returns 304
            return UPDATE_OK_NO_DATA, None
        # Error happened while fetching the feed.
        self._last_timestamp = None
        return UPDATE_ERROR, None

    async def update(self) -> tuple[str, list[T_FEED_ENTRY] | None]:
        """Update from external source and return filtered entries."""
        return await self._update_internal(self._filter_entries)

    async def update_override(
        self, filter_overrides: T_FILTER_DEFINITION | None = None
    ) -> tuple[str, list[T_FEED_ENTRY] | None]:
        """Update from external source and return filtered entries with ability to override filter conditions."""
        return await self._update_internal(
            lambda entries: self._filter_entries_override(
                entries, filter_overrides=filter_overrides
            )
        )

    async def _fetch(
        self,
        method: str = "GET",
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, str] | None = None,
    ) -> tuple[str, Feature | FeatureCollection | None]:
        """Fetch GeoJSON data from external source."""
        try:
            timeout = aiohttp.ClientTimeout(total=self._client_session_timeout())
            async with self._websession.request(
                method, self._url, headers=headers, params=params, timeout=timeout
            ) as response:
                try:
                    if response.status == HTTPStatus.NOT_MODIFIED:
                        _LOGGER.debug(
                            "Data has not been modified since the last request to %s",
                            self._url_for_logging(),
                        )
                        return UPDATE_OK_NO_DATA, None
                    response.raise_for_status()
                    text = await response.text()
                    feature_collection = geojson.loads(text)
                    return UPDATE_OK, feature_collection
                except client_exceptions.ClientError as client_error:
                    _LOGGER.warning(
                        "Fetching data from %s failed with %s",
                        self._url_for_logging(),
                        client_error,
                    )
                    return UPDATE_ERROR, None
                except (TypeError, ValueError) as value_ex:
                    _LOGGER.warning(
                        "Unable to parse JSON from %s: %s",
                        self._url_for_logging(),
                        value_ex,
                    )
                    return UPDATE_ERROR, None
        except client_exceptions.ClientError as client_error:
            _LOGGER.warning(
                "Requesting data from %s failed with client error: %s",
                self._url_for_logging(),
                client_error,
            )
            return UPDATE_ERROR, None
        except TimeoutError:
            _LOGGER.warning(
                "Requesting data from %s failed with timeout error",
                self._url_for_logging(),
            )
            return UPDATE_ERROR, None

    def _filter_entries(self, entries: list[T_FEED_ENTRY]) -> list[T_FEED_ENTRY]:
        """Filter the provided entries (for backwards-compatibility)."""
        return self._filter_entries_override(entries, None)

    def _filter_entries_override(
        self,
        entries: list[T_FEED_ENTRY],
        filter_overrides: T_FILTER_DEFINITION | None = None,
    ) -> list[T_FEED_ENTRY]:
        """Filter the provided entries with ability to override filter definitions."""
        filtered_entries = entries
        _LOGGER.debug("Entries before filtering %s", filtered_entries)
        # Always remove entries without geometry
        filtered_entries = list(
            filter(
                lambda entry: (
                    entry.geometries is not None and len(entry.geometries) >= 1
                ),
                filtered_entries,
            )
        )
        # Filter by distance.
        filter_radius = self._filter_radius
        if filter_overrides is not None and filter_overrides.radius is not None:
            filter_radius = filter_overrides.radius
        if filter_radius is not None:
            filtered_entries = list(
                filter(
                    lambda entry: entry.distance_to_home <= filter_radius,
                    filtered_entries,
                )
            )
        _LOGGER.debug("Entries after filtering %s", filtered_entries)
        return filtered_entries

    @abstractmethod
    def _extract_from_feed(self, feed: Feature | FeatureCollection) -> dict | None:
        """Extract global metadata from feed."""
        return None

    @abstractmethod
    def _extract_last_timestamp(
        self, feed_entries: list[T_FEED_ENTRY]
    ) -> datetime | None:
        """Determine latest (newest) entry from the filtered feed."""
        return None

    @property
    def last_timestamp(self) -> datetime | None:
        """Return the last timestamp extracted from this feed."""
        return self._last_timestamp
