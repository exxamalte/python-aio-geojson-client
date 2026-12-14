"""Test for the GeoJSON exception."""

import pytest

from aio_geojson_client.exceptions import GeoJsonException


def test_geojson_exception():
    """Test the exception is raised and caught properly."""
    with pytest.raises(GeoJsonException, match="some message"):
        raise GeoJsonException("some message")
