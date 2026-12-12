# GDHistory 1.0–1.02 import status

Test date: 2026-12-12. GitHub Actions run: https://github.com/OtterGamingGH/VitaGDPS-1p0-LEVELDATA/actions/runs/48992580173

## Result
- Attempted **24** records identified in a September 9, 2013 GDHistory save.
- GDHistory level metadata API responded; all subsequent .gmd export requests returned HTTP 403 Forbidden.
- **0 .gmd files downloaded; 0 GD1 geometry conversions; 0 levels added**.
- The existing three public VitaGDPS entries were not changed.
- GitHub Actions succeeded as an **import tool smoke run**; do not interpret a green run as evidence of imported levels.

## What is prepared
- `tools/import_gdhistory.py` selects dated level revisions, decodes GDHistory's RobTop .gmd XML, decompresses k4, and rejects object/property types not accepted by VitaGDPS's 1.0 loader. It preserves original creator and original GD ID in metadata while setting uploader to MrArchiver.
- Experimental import on `archive/gdhistory-1p0` only. Do not merge an unreviewed archive into `main`.

## Blocker and next safe steps
- The downloadable .gmd endpoint `https://history.geometrydash.eu/level/{id}/{record_id}/download/` returned 403 from the GitHub-hosted runner. This may be an anti-automation access restriction; do **not** attempt to bypass access controls.
- If permission/access is resolved, re-run the import. Alternatively obtain level exports through normal authorized downloads and validate locally, then add only successfully parsed/validated files.
- Keep earliest available revision; no automatic object deletion or rewriting.
- Before a merge, run Vita emulator/hardware checks, compare objects and behavior against original screenshots, and confirm the search/download catalog.
