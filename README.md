# OpenStreetMap Layercake: a Portolan catalog

A git-backed [Portolan](https://www.portolan-sdi.org/) catalog of
[Layercake](https://layercake.openstreetmap.us/), the thematic GeoParquet extracts of
[OpenStreetMap](https://www.openstreetmap.org/copyright) built by
[OpenStreetMap US](https://openstreetmap.us/). It answers
[portolan-data#108](https://github.com/portolan-sdi/portolan-data/issues/108).

- Published catalog: <https://data.source.coop/portolan-mirrors/osm-layercake/catalog.json>
- Hosting page: <https://source.coop/portolan-mirrors/osm-layercake>
- Data browser: <https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/osm-layercake/catalog.json>
- Maintainer: Portolan Mirrors, nissim@radiant.earth

## What is in it

Nine collections, one per Layercake layer: addresses, boundaries, buildings, highways, parks,
points of interest, settlements, waterways and wetlands. Each layer is one planet-wide GeoParquet
file at `https://data.openstreetmap.us/layercake/<layer>.parquet`. **The catalog links those files in
place and copies none of them.** What it hosts on Source Cooperative:

| Per collection | What it is |
|---|---|
| `collection.json`, one item, `items.parquet` | STAC metadata with the measured size, sha256 checksum, row count, schema and extents of the file, and a stac-geoparquet mirror of the item |
| `overview.pmtiles` | a derived feature-density grid (2° to 1/32° cells, zoom 0 to 8), the only tiles: Layercake publishes none, and planet-scale tiles of the features are out of scope |
| `styles/*.json` | three MapLibre styles over the overview: density, mean edit year, and the dominant class or a completeness share |
| `README.md`, `AGENTS.md`, `thumbnail.png` | the generated README, a hand-written agent guide, and a rendered thumbnail |

## How this mirror stays current

Layercake overwrites each file at the same URL when it rebuilds from a newer OSM planet file. It
keeps no archive and states no schedule. So the catalog describes a **moving snapshot**, and every
number about a file is re-measured after each rebuild instead of being written down once.

`.github/workflows/sync.yml` runs daily at 06:41 UTC on GitHub Actions, with no agent involved:

1. **Probe.** A HEAD request for each of the nine files, compared with the ETag in
   `tools/stats/<layer>.json`, and one GitHub API call for the head of `osmus/layercake`, compared
   with `tools/upstream-sql/COMMIT`. Most days nothing changed and the run ends here.
2. **Rebuild only what changed.** For each layer with a new ETag, `tools/overview.py` rebuilds the
   density tiles from the remote file (DuckDB reads only the `bbox`, `timestamp` and class columns),
   and `tools/measure.py` hashes the full file with parallel range requests that carry `If-Match`
   on the ETag, then reads the footer, schema, bbox and the `timestamp` range from the row-group
   statistics. If the ETag moves during any of this, the layer is dropped from the run and the next
   run retries it. A new upstream SQL commit refreshes `tools/upstream-sql/`, which the column
   descriptions are read from.
3. **Regenerate and gate.** `tools/make_catalog.py` rewrites every collection, item, `items.parquet`
   and README; `tools/render_thumbnail.py` re-renders the changed thumbnails with chiitiler; then
   `tests/run_all.py` must pass.
4. **Publish.** Data first (`tools/upload_data.py`: the rebuilt overviews and the item mirrors), then
   metadata (`tools/publish.py`), through the org-wide OIDC role
   `arn:aws:iam::939788573396:role/source-coop-portolan-mirrors`. No repository secret is involved.
5. **Commit** the published metadata, `tools/stats/` and `tools/upstream-sql/` from a separate job, then
   run the documented queries. A failed run opens or comments on one `sync-failure` issue.

`workflow_dispatch` takes `force_layers` and `dry_run`. Between a rebuild and the next sync the
published size and checksum describe the previous file; the collection's `layercake:etag` and
`layercake:source_updated` say which build was measured.

Each rebuilt layer is read about one and a half times from data.openstreetmap.us: the whole file
for the checksum, and a few columns for the overview. A sync that rebuilds every layer uploads under
1 GB to Source Cooperative (the overviews total about 550 MB).

## Done when: hospitals in one country

The query from portolan-data#108, run against two linked files with nothing downloaded. It counts the
`amenity=hospital` points of interest inside Kenya's national boundary:

```sql
INSTALL spatial; LOAD spatial; SET geometry_always_xy = true;
SET VARIABLE ke = (
  SELECT geometry FROM read_parquet('https://data.openstreetmap.us/layercake/boundaries.parquet')
  WHERE boundary = 'administrative' AND admin_level = '2' AND "ISO3166-1:alpha2" = 'KE');
SELECT count(*) AS hospitals
FROM read_parquet('https://data.openstreetmap.us/layercake/pois.parquet')
WHERE amenity = 'hospital'
  AND bbox.xmin <= ST_XMax(getvariable('ke')) AND bbox.xmax >= ST_XMin(getvariable('ke'))
  AND bbox.ymin <= ST_YMax(getvariable('ke')) AND bbox.ymax >= ST_YMin(getvariable('ke'))
  AND ST_Intersects(geometry, getvariable('ke'));
```

The [catalog agent guide](catalog/AGENTS.md#advanced-recipe-hospitals-in-one-country) explains it.
The count changes with every rebuild, so it is not quoted here.

## Repository layout

| Path | What |
|---|---|
| `catalog/` | The published catalog. `tools/publish.py` syncs exactly this directory. |
| `catalog/**/AGENTS.md` | Hand-written agent guides. Every SQL block and claim check runs in `tests/test_queries.py`. |
| `catalog/**` (everything else) | Generated by `tools/make_catalog.py`. Edit the generator, not the output. |
| `tools/layers.json` | Hand-written layer configuration: titles, selection rules, overview classes, palettes. |
| `tools/stats/<layer>.json` | Measurements, written by `tools/measure.py` and `tools/overview.py`. |
| `tools/upstream-sql/` | The Layercake SQL (CC0) the column descriptions are read from, and its commit. |
| `tools/quickstart/` | The quick-start query in each collection README. |

## Rebuild by hand

Prerequisites, at the versions the workflows pin:

- Python 3.12 with `duckdb==2.0.1 stac-geoparquet==0.9.1 pyarrow pyyaml pillow boto3==1.45.8
  'rashid>=0.5.2,<0.6.0' pyflakes`. A `.venv` in the checkout works once it is on `PATH`
  (`tests/test_conformance.py` runs the `rashid` command).
- [tippecanoe](https://github.com/felt/tippecanoe) 2.82.0 (commit `a888304b`), on `PATH`, for the overviews.
- Node 24 with `npm install --global stac-node-validator@2.0.0`, for `tests/test_stac_valid.py`.
- [chiitiler](https://github.com/Kanahiro/chiitiler) at commit `c584f55`, for the thumbnails:
  `git clone https://github.com/Kanahiro/chiitiler && cd chiitiler && git checkout c584f55 &&
  corepack pnpm install --frozen-lockfile`, then start it with
  `CHIITILER_PORT=13601 CHIITILER_PROCESSES=0 CHIITILER_CACHE_METHOD=none npx tsx src/main.ts`.

```bash
export PATH="$PWD/.venv/bin:$PATH"; PY=python
W=../osm-layercake-work/publish   # data_dir in catalog.publish.yaml
for l in addresses boundaries buildings highways parks pois settlements waterways wetlands; do
  $PY tools/overview.py $l https://data.openstreetmap.us/layercake/$l.parquet $W > /tmp/$l.json
  $PY tools/measure.py $l --overview /tmp/$l.json
done
$PY tools/make_catalog.py
$PY tools/render_thumbnail.py $W --port 13601
$PY tools/make_catalog.py
$PY tests/run_all.py
```

`tools/sync.py` does the same for only the layers whose ETag changed, into a fresh staging directory
that holds only what that run rebuilt. Upload from that directory, not from `data_dir`; the local link
gate finds the unchanged layers' overviews in `data_dir`:

```bash
DIR=$(mktemp -d)/publish
PUB=~/.local/share/uv/tools/portolan-cli/bin/python
# On a no-change run sync.py succeeds without creating $DIR; stop on failure.
$PY tools/sync.py --staging "$DIR" && if [ -d "$DIR" ]; then
  $PUB tools/upload_data.py --confirm --force --data-dir "$DIR" && $PUB tools/publish.py --confirm
fi
```

After a full rebuild into `data_dir`, publish by hand through data.source.coop with the `source-coop-proxy` AWS profile in
`catalog.publish.yaml`, using boto3 from the portolan-cli tool environment. Unset `AWS_ACCESS_KEY_ID`
and the other `AWS_*` keys first: environment credentials displace the profile, and the run header
says so. Upload the data with `--force`: a rebuilt overview can have the same byte length as
the old one, and a multipart object's ETag cannot tell them apart.

```bash
PY=~/.local/share/uv/tools/portolan-cli/bin/python
$PY tools/upload_data.py --confirm --force && $PY tools/publish.py --confirm
```

## License

Data: ODbL 1.0, © OpenStreetMap contributors. The overview tiles are a derived database and are
published under the ODbL too. The code in this repository: see [LICENSE](LICENSE).
