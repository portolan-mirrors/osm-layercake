# Grade pass 1: D

Graded on the local tree at fd7e54d with `--registry-submission`, after the sync tooling existed. Two contradicted claims (row-group count, POI legend text) cap honesty at D.

| Area | Grade | Main reason |
|---|---|---|
| Machine contract | A | rashid 0 errors, 0 warnings; all columns described |
| Honesty and drift | D | READMEs said 1 row group per file; POI legend described classes pooled as other |
| Documentation | A | All README and AGENTS.md topics present at both levels |
| Access | B | 25 of 26 blocks ran; regional sums mislabelled (bbox-minima filter) |
| Visuals | B | Good thumbnails and styles; thumbnail text wrong for boundaries, frame not 3:2 |
| Organization | A | One collection per layer |
| Maintenance | B | One broken wiki link (Key:recognized_by) |
| Concision | B | Generated READMEs share a template (0.882) |

A requirements: met (registry waived). A+: not awarded.

## Findings and fixes
F1-F7 in `report.json`: row groups (read num_row_groups), POI classes (add craft, healthcare; historic exclusion), "one to one" wording, thumbnail text and 3:2 frame, unlinked recognized_by, bbox-filter wording, template similarity (accepted).

## Not checked
items.parquet and overview.pmtiles are staged outside git (18 of 19 "broken" links); tests/test_links.py resolves them in data_dir.
