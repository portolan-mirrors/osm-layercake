# OpenStreetMap Layercake

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/osm-layercake/catalog.json) · [Source repository](https://github.com/portolan-mirrors/osm-layercake) · [Report a problem](https://github.com/portolan-mirrors/osm-layercake/issues) · [Hosting page](https://source.coop/portolan-mirrors/osm-layercake)

[OpenStreetMap](https://www.openstreetmap.org/copyright) is a map of the world made by volunteers: roads and paths, buildings, shops
and hospitals, rivers, parks, administrative boundaries, place names and street addresses. Its native
format, the 80 GB planet PBF file, needs specialist tools. [Layercake](https://layercake.openstreetmap.us/), a project of
[OpenStreetMap US](https://openstreetmap.us/), cuts it into thematic layers and writes each as one
GeoParquet file of OSM tags alongside element metadata, geometry and a few derived fields, so DuckDB, GeoPandas or QGIS can read it from a URL.

This catalog describes those files where OpenStreetMap US hosts them. It copies no data. It adds STAC
metadata with the measured size, checksum, row count and column meanings of each file, a stac-geoparquet item
mirror, a density overview map with three styles per layer, and these guides. Agents: read
[AGENTS.md](AGENTS.md) first.

## Layers

| Layer | What it holds | Rows | File | Edits up to |
|---|---|---|---|---|
| [OpenStreetMap Addresses](addresses/README.md) | Address information for buildings, businesses, and other facilities | 187,177,911 | 5.0 GiB | 2026-12-03 |
| [OpenStreetMap Boundaries](boundaries/README.md) | Administrative boundaries and subdivisions | 824,175 | 1.9 GiB | 2026-12-03 |
| [OpenStreetMap Buildings](buildings/README.md) | Permanent, human-made structures with a roof | 714,900,622 | 43.2 GiB | 2026-12-03 |
| [OpenStreetMap Highways](highways/README.md) | Roads, sidewalks, trails, and any other land route that people can travel along | 305,671,237 | 27.2 GiB | 2026-12-03 |
| [OpenStreetMap Parks](parks/README.md) | Parks and protected areas, from small urban parks to large wilderness preserves | 1,514,077 | 681 MiB | 2026-12-03 |
| [OpenStreetMap Points of interest](pois/README.md) | Points of interest: businesses, tourist attractions, and other places people go | 63,095,072 | 4.4 GiB | 2026-12-03 |
| [OpenStreetMap Settlements](settlements/README.md) | Populated places: cities, towns, neighborhoods, villages, etc | 5,096,129 | 207 MiB | 2026-12-03 |
| [OpenStreetMap Waterways](waterways/README.md) | Rivers, streams, canals, ditches, fairways, and other linear watercourses | 39,705,448 | 7.6 GiB | 2026-12-03 |
| [OpenStreetMap Wetlands](wetlands/README.md) | Areas of land that are permanently or seasonally saturated with water | 5,200,610 | 2.5 GiB | 2026-12-03 |

9 files, 92.6 GiB in all at data.openstreetmap.us. The numbers are re-measured after every
upstream rebuild.

## How this catalog stays current

Layercake overwrites each file in place when it rebuilds; it keeps no archive and states no schedule. A
GitHub Actions workflow in the [source repository](https://github.com/portolan-mirrors/osm-layercake) sends a HEAD request for each file every day. When an
ETag changes, it re-measures that layer (sha256 of the full file, footer, schema, extents), rebuilds its overview
tiles, regenerates its STAC and README, publishes them here and commits them to git. A day with no rebuild
publishes nothing. So the metadata can lag a rebuild by up to a day, and a query against the URL always reads
the newest file.

## License

ODbL 1.0, © OpenStreetMap contributors. Credit "© OpenStreetMap contributors"; an adapted database you
publish must be offered under the ODbL. Each collection README has the details. The STAC metadata and the
overview tiles of this catalog are published under the same licence.

## Related

- [OpenStreetMap for North America](https://parquetry.geomermaids.com/osm/catalog/catalog.json), a Portolan catalog of OSM extracts for one continent.
- The [Layercake data browser](https://layercake.openstreetmap.us/explore/) from OpenStreetMap US.

Maintained by Portolan Mirrors (nissim@radiant.earth). Report problems in the [issue tracker](https://github.com/portolan-mirrors/osm-layercake/issues).
