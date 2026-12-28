# Pinterest reference pack — SoloLeveling

> **Arise port note (Fabric 1.21.11):** This reference log is carried over unchanged from the AllInOne_Bedrock Pinterest research pass (27 queries, 669 pins indexed, 64 explicit pin refs, 51 mapped/stub assets, 16 sub-1 KB PNGs). In this repository every `textures/`, `fogs/` and `particles/` path is relative to `src/main/resources/assets/arise/` (the ported Fabric resource pack). No Pinterest image bytes, contact sheets or scraped art are stored here or used as textures; pins are visual guides only and every shipped texture is original/template art. Offline validation: `arise-validator all .` and `python tools/validate_references.py`.

Off-game research artefacts for the Pinterest-first visual audit of `SoloLeveling_RP`.

- `asset_map.json` — one entry per visual asset (items, entities, UI, block, fogs, particles) with status (`mapped` / `stub`), explicit pin IDs/URLs, element taken, or exact next query for stubs.
- `queries.json` — the 27 Pinterest queries that were run, pin counts, and selected pin IDs/URLs.
- `stub_checklist.md` — human checklist of every unmapped/stub asset needing manual artist replacement plus the sub-1 KB PNG report.
- `../../PINTEREST_REFS.md` — narrative Reference Log (method, rules, query table, per-asset pin map).

No Pinterest/anime image bytes are stored here; only metadata and links. Pin images are visual references, never source art.
