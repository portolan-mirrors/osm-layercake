#!/usr/bin/env python3
"""Describe each Layercake column from the upstream SQL that builds it.

Layercake builds every layer with one DuckDB SQL file in
https://github.com/osmus/layercake/tree/main/sql. Each output column is one of
a few expression shapes over the OSM `tags` map, so its meaning can be read off
the SQL instead of guessed:

    tags['k']                    AS k      the raw value of OSM tag k
    split_multi(tags['k'])       AS k      tag k split on ';' (macros.sql)
    prefix_map('k:', tags)       AS ks     every k:* tag, keyed by the suffix
    prefix_map_split('k:', tags) AS ks     the same, each value split on ';'
    TRY_CAST(tags['k'] AS T)     AS k      tag k cast to T, NULL if it does not parse

The fixed columns (type, id, version, timestamp, bbox, geometry) are described
by hand below, from the same SQL. A column in the published file that no SQL
expression explains gets a description that says so, and `describe()` reports
it, so a schema change upstream is visible instead of silently mislabelled.

Duplicate aliases: DuckDB renames a repeated output name to name_1, name_2 in
the order the expressions appear. waterways.sql names three expressions `lock`
(lock, lock_name, lock_ref), and the published file has lock, lock_1, lock_2.
The parser reproduces that renaming, so lock_1 is described as lock_name.
"""
from __future__ import annotations

import re

WIKI = "https://wiki.openstreetmap.org/wiki/Key:"

_EXPR = re.compile(r"^\s*(?P<expr>.+?)\s+AS\s+(?P<alias>\"[^\"]+\"|'[^']+'|[A-Za-z_][A-Za-z0-9_:]*)\s*,?\s*$")
_TAG = re.compile(r"^tags\['(?P<k>[^']+)'\]$")
_SPLIT = re.compile(r"^split_multi\(tags\['(?P<k>[^']+)'\]\)$")
_PMAP = re.compile(r"^prefix_map\('(?P<p>[^']+)',\s*tags\)$")
_PMAPS = re.compile(r"^prefix_map_split\('(?P<p>[^']+)',\s*tags\)$")
_CAST = re.compile(r"^TRY_CAST\(tags\['(?P<k>[^']+)'\]\s+AS\s+(?P<t>\w+)\)$")


# Keys the OSM wiki has no Key: page for (checked 2026-12-24: HTTP 404).
# They are named without a link rather than linked to a missing page.
NO_WIKI_PAGE = {"recognized_by"}


def tag_link(key: str) -> str:
    if key in NO_WIKI_PAGE:
        return f"`{key}` (no OSM wiki page)"
    return f"[`{key}`]({WIKI}{key.replace(' ', '_')})"


def _fixed(layer: str) -> dict[str, str]:
    geom = ("Feature geometry, WKB, in OGC:CRS84 (longitude, latitude). Built by duckdb-osmium from the "
            "OSM element: a node is a Point, a way a LineString or a (Multi)Polygon, a multipolygon "
            "relation a (Multi)Polygon. Can be NULL when geometry construction failed (Layercake v0.4.0).")
    if layer == "addresses":
        geom = ("Point in OGC:CRS84, WKB. For an address on a building or other area, Layercake keeps "
                "`ST_PointOnSurface` of the area, not its outline. Can be NULL when geometry "
                "construction failed.")
    return {
        "type": "OSM element type the feature was built from: `node`, `way` or `relation`.",
        "id": ("OSM element id. Unique only together with `type`: way 5 and node 5 are different "
               "elements. The element is at `https://www.openstreetmap.org/<type>/<id>`."),
        "version": "Version number of the OSM element in this snapshot; it goes up by one with each edit.",
        "timestamp": "UTC time of the last edit to the OSM element in this snapshot.",
        "bbox": ("Bounding box of `geometry` as float32 xmin, ymin, xmax, ymax. Layercake writes it so "
                 "a reader can skip row groups with a bbox filter before it decodes any geometry."),
        "geometry": geom,
    }


def parse_sql(sql: str) -> list[tuple[str, str]]:
    """(alias, expression) for each output column, in order, with DuckDB's duplicate renaming."""
    out: list[tuple[str, str]] = []
    seen: dict[str, int] = {}
    in_select = False
    for line in sql.splitlines():
        stripped = line.strip()
        if stripped.startswith("--"):
            continue
        if re.match(r"^SELECT\s*$", stripped):
            in_select = True
            continue
        if not in_select:
            continue
        if stripped.startswith("FROM"):
            break
        m = _EXPR.match(line)
        if not m:
            if stripped.startswith("} AS bbox"):
                alias, expr = "bbox", "bbox"
            elif stripped.rstrip(",") in ("type", "id", "version", "timestamp", "geometry"):
                alias = expr = stripped.rstrip(",")
            else:
                continue
        else:
            alias, expr = m.group("alias").strip("\"'"), m.group("expr").strip()
        n = seen.get(alias, 0)
        seen[alias] = n + 1
        out.append((alias if n == 0 else f"{alias}_{n}", expr))
    return out


def _from_expr(expr: str) -> str | None:
    if m := _TAG.match(expr):
        return f"Value of the OSM tag {tag_link(m['k'])}, copied verbatim."
    if m := _SPLIT.match(expr):
        return (f"Value of the OSM tag {tag_link(m['k'])}, split on `;` into a list of trimmed "
                "values (OSM's multi-value separator).")
    if m := _PMAPS.match(expr):
        p = m["p"]
        return (f"Every `{p}*` tag as a map from the key suffix to the value split on `;`. For "
                f"`{p}*` name tags the suffix is usually a language code: `{p}fr` becomes key `fr`. "
                f"See {tag_link(p.rstrip(':'))}.")
    if m := _PMAP.match(expr):
        p = m["p"]
        return (f"Every `{p}*` tag as a map from the key suffix to the raw value: `{p}x` becomes "
                f"key `x`. See {tag_link(p.rstrip(':'))}.")
    if m := _CAST.match(expr):
        return (f"The OSM tag {tag_link(m['k'])} cast to {m['t']}; NULL when the value is not a "
                "plain number (for example `ca. 5000` or `5,000`).")
    return None


def describe(layer: str, sql: str, schema: list[tuple[str, str]]) -> tuple[list[dict], list[str]]:
    """table:columns entries for the published schema, and the columns no SQL explains."""
    fixed = _fixed(layer)
    exprs = dict(parse_sql(sql))
    cols, unexplained = [], []
    for name, typ in schema:
        desc = fixed.get(name)
        if desc is None and name in exprs:
            desc = _from_expr(exprs[name])
            orig = re.sub(r"_\d+$", "", name)
            if desc and orig != name:
                desc += (f" Upstream SQL also names this expression `{orig}`, so DuckDB renamed the "
                         "duplicate; see known issues.")
        if desc is None:
            unexplained.append(name)
            desc = (f"Not in the Layercake SQL this catalog last read. Layercake maps columns 1:1 to "
                    f"OSM tags, so it is most likely the tag {tag_link(name)}.")
        cols.append({"name": name, "type": typ, "description": desc})
    return cols, unexplained


def sql_tag_for_alias(sql: str, alias: str) -> str | None:
    """The OSM tag key behind an output column, for the README's column notes."""
    expr = dict(parse_sql(sql)).get(alias, "")
    for rx in (_TAG, _SPLIT, _CAST):
        if m := rx.match(expr):
            return m["k"]
    return None
