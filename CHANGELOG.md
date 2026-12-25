# Changes

## 2026.12.0 (25/12/2026)
* **Breaking:** a successful response that isn't a GeoJSON `Feature` or `FeatureCollection` (for example `null`, `[]`, `{}`, `42` or a bare geometry) is now reported as `UPDATE_ERROR` instead of `UPDATE_OK` with no entries. The library only supports GeoJSON feeds.
* Fixed the centroid of closed polygon rings being biased towards the first vertex, because the repeated closing point was counted twice. The `coordinates` reported for polygon entries change accordingly, though distances are unaffected.
* README updated: status codes, supported geometries and how coordinates and distances are calculated, and feed manager behaviour for entries without an ID and for overlapping updates.
* Improved type hints of the internal feed fetch method (`headers`, `params` and the returned GeoJSON object) and of `_extract_from_feed`, which also accepts a single `Feature`.
* Added mypy to the pre-commit hooks, so type errors in the library are caught before committing.
* Publishing to PyPI now runs the full CI workflow (lint and tests on all supported Python versions) first, and only publishes if it passes. The release tag must also match the version in `pyproject.toml`.
* Malformed features no longer abort the whole update. A feature with malformed geometry, or an item that isn't a GeoJSON feature, is skipped with a warning and the other entries are kept. A feed document that `geojson` can't parse (for example a `null` entry in `features`) is reported as `UPDATE_ERROR`, as is any other unparseable document.
* Feed entries without an external id are now skipped with a warning by the feed manager, instead of being passed to the entity callbacks as `None`.
* Fixed overlapping feed manager updates creating the same entities twice. Updates are now serialised, so concurrent calls to `update` or `update_override` wait for each other.
* Fixed the last timestamp of a feed not being cleared when a successful update returned no data. The README now documents when `last_timestamp` is `None`.
* Feeds responding with HTTP 304 (Not Modified) are now handled as a successful update without new data (`UPDATE_OK_NO_DATA`) instead of resulting in an error.
* Full static type checking: the library now passes mypy without errors; mypy configuration was added and a mypy check was integrated into the CI lint job.
* Improved and corrected type annotations throughout the library (geometry classes, feed manager attributes, distance helper, abstract method signatures) - annotation-only changes without runtime behaviour changes.
* Removed deprecated `loop` parameter from aiohttp client session usage in the tests.
* Enabled pytest strict asyncio mode and a global test timeout in the pytest configuration.
* Added a minimum coverage requirement (95%) to the coverage configuration; current coverage is 99%.
* Fixed `Polygon` objects not being hashable (`__hash__` raised a `TypeError`).
* Fixed feed manager crashing when a feed reports a successful update without any entries.
* Added support for the GeoJSON geometry types `MultiPoint`, `MultiLineString` and `MultiPolygon`; they are no longer silently dropped by the entry filtering.
* Added a new `Line` geometry class (in `aio_geojson_client.geometries`) used to represent GeoJSON `LineString` geometries, including distance and coordinate calculations for lines.
* Polygon rings that are not explicitly closed are now treated as closed, fixing containment checks and distance calculations for such polygons.
* Fixed perpendicular point calculation for polygon/line edges with a negative slope, which previously resulted in overestimated distances.
* A filter radius of 0 is now respected as a valid radius instead of disabling the radius filter.
* URLs in log messages are sanitized: query strings (which often contain API keys) and basic auth credentials are no longer logged.
* Added `py.typed` marker so downstream libraries can use the type hints of this library.
* Improved type hints (explicit optional parameters, filter definition radius).
* Feed objects `Feature` and `FeatureCollection` are now recognized via `isinstance`, so subclasses of these are supported.
* Publishing to PyPI is now done via a GitHub Actions workflow using trusted publishing; a local `.pypirc` with credentials is no longer required.
* Added linting (ruff check and format) to the CI workflow.
* Various additional unit tests; coverage improved to 99%.

## 2026.6.0 (28/06/2026)
* Added Python 3.13 support.
* Added Python 3.14 support.
* Removed Python 3.9 support.
* Removed Python 3.10 support.
* Bump haversine to 2.9.0
* Bump geojson to 3.3.0
* Bump ruff to 0.15.20
* Code quality improvements.
* Changing to date-based versioning

## 0.21 (06/10/2024)
* Bump geojson to 3.1.0
* Bump haversine to 2.8.1
* Removed Python 3.8 support.
* Code quality improvements.

## 0.20 (11/01/2024)
* Code quality improvements.

## 0.19 (09/01/2024)
* Improved JSON parsing error handling, especially when not using Python's built-in JSON parsing library.
* Added Python 3.12 support.
* Removed Python 3.7 support.
* Bumped library versions: black, flake8, isort.
* Migrated to pytest.

## 0.18 (23/01/2023)
* Added Python 3.11 support (thanks @fabaff).
* Removed deprecated asynctest dependency (thanks @fabaff).

## 0.17 (13/03/2022)
* Added support for single feature feeds (previously only feature collections were supported).
* Better handling of unsupported feeds.

## 0.16 (17/02/2022)
* No functional changes.
* Added Python 3.10 support.
* Removed Python 3.6 support.
* Bumped library versions: black, flake8, isort.
* General code improvements.

## 0.15 (15/06/2021)
* Set aiohttp to a release 3.7.4 or later (thanks @fabaff).
* Add license tag (thanks @fabaff).
* Migrated to github actions.

## 0.14 (25/04/2021)
* Allow overriding filters on update (with backwards compatibility).
* Exclude tests subpackages from distribution (thanks @scop).
* Code housekeeping (black formatting, isort, flake8).
* Python 3.9 support.

## 0.13 (18/02/2020)
* Fixes extraction of polygons from a feed (polygon without hole only).

## 0.12 (14/02/2020)
* Added type hints.
* Improved internal handling of GeoJSON geometry data.
* Retain backwards compatibility with v0.11 for downstream libraries.

## 0.11 (05/11/2019)
* Python 3.8 compatibility.

## 0.10 (24/09/2019)
* Handle timeout error when fetching data from feed.
* Improve log message when error occurs while fetching data.

## 0.9 (19/09/2019)
* Fix feed manager external ID handling.

## 0.8 (18/09/2019)
* Makes feed manager base class more modular for overriding classes.

## 0.7 (14/08/2019)
* Add ability to override client session timeout in sub-classes of feed.

## 0.6 (13/08/2019)
* Reset last timestamp when update fails.
* Improves code and test coverage.
* Add request timeout of 10 seconds.

## 0.5 (12/08/2019)
* Added total number of managed entries to status callback info.

## 0.4 (10/08/2019)
* Added time of last successful update from feed and last update in general.
* Added status callback to let subscriber know about feed update details.

## 0.3 (29/07/2019)
* Improved handling errors while establishing client connection.

## 0.2 (26/07/2019)
* Changed feed manager callbacks to async.
* Removed unused dependency `pytz`.

## 0.1 (21/07/2019)
* Initial release as base for GeoJSON feeds.
* Calculating distance to home coordinates.
* Support for filtering by distance.
* Filter out entries without any geo location data.
* Simple Feed Manager.
