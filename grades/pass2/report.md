# Grade pass 2: A

Graded on the local tree at fc98d20 with `--registry-submission`, after the pass-1 fixes and the roborev rounds. Seven areas at A raise the one B (concision) to A.

| Area | Grade | Main reason |
|---|---|---|
| Machine contract | A | rashid 0 errors, 0 warnings (9 info: no upstream STAC); all columns described |
| Honesty and drift | A | Measured numbers generated; guides quote none; claim checks hold |
| Documentation | A | All README and AGENTS.md topics at both levels |
| Access | A | 26 of 26 blocks on published URLs, two cross-layer joins |
| Visuals | A | Nine 3:2 thumbnails viewed; three described styles per layer; legends populated |
| Organization | A | One collection per layer |
| Maintenance | A | Current updated, via per layer, contact, nav links, daily sync |
| Concision | B | Generated READMEs share a template (0.886) |

A requirements: met (registry waived). A+: not awarded (no quantified accuracy exists for OSM tags).

## Pass-1 findings fixed
Row groups now read num_row_groups; POI classes include craft and healthcare; column wording; thumbnail text and 3:2 frame; recognized_by unlinked; bbox-filter wording.

## Not checked
items.parquet and overview.pmtiles are staged outside git (the 18 "broken" links); checked in data_dir by tests/test_links.py.
