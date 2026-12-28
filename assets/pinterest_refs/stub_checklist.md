# Stub & Placeholder Checklist — SoloLeveling_RP

> **Arise port note (Fabric 1.21.11):** This reference log is carried over unchanged from the AllInOne_Bedrock Pinterest research pass (27 queries, 669 pins indexed, 64 explicit pin refs, 51 mapped/stub assets, 16 sub-1 KB PNGs). In this repository every `textures/`, `fogs/` and `particles/` path is relative to `src/main/resources/assets/arise/` (the ported Fabric resource pack). No Pinterest image bytes, contact sheets or scraped art are stored here or used as textures; pins are visual guides only and every shipped texture is original/template art. Offline validation: `arise-validator all .` and `python tools/validate_references.py`.

> **2026-12-28 asset pass:** 7 stubs replaced with original procedural textures (>=2600 bytes each):
> `broken_hunter_dagger`, `pov_toggle`, `sprint_tracker_ring`, `cha_haein`, `goto_ryuji`, `hwang_dongsoo`, `lee_joohee`.
> See [`asset_map.json`](asset_map.json) (`status: "mapped"`) for the new pin/motif records. Pinterest queries were used as motif reference only; no pin image bytes were copied or traced.

Every asset below lacks an explicit, verified Pinterest pin mapping from the 27-query research pass (2026-12-25). These are flagged as **stubs** and need manual artist replacement (or at minimum a new Pinterest lookup) before shipping as reference-backed art. Do not copy anime frames or pin images directly; build original/template art from the pin's silhouette, palette, proportions or motif only.

Machine-readable source: [`asset_map.json`](asset_map.json) (`status: "stub"`, `suggested_query`).

## Stubs needing lookup + manual replacement

| # | Asset PNG | Category | Why flagged | Exact next Pinterest query |
|---|----------|----------|-------------|----------------------------|
| 1 | `entity/antares_ender_dragon.png` | entity-texture | No dedicated Antares pin found; dragon pins returned by kamish_wrath are Kamish, not Antares. | `solo leveling antares dragon monarch` |
| 2 | `entity/architect.png` | entity-texture | No dedicated pin found in the 27 queries. | `solo leveling architect kandiaru statue` |
| 3 | `entity/cerberus.png` | entity-texture | No dedicated pin found in the 27 queries. | `solo leveling cerberus demon castle guardian` |
| 4 | `entity/itarim_avatar.png` | entity-texture | No dedicated pin found in the 27 queries. | `solo leveling itarim avatar` |
| 5 | `entity/rakan.png` | entity-texture | No dedicated pin found in the 27 queries. | `solo leveling rakan demon noble` |
| 6 | `entity/sillad.png` | entity-texture | No dedicated pin found in the 27 queries. | `solo leveling sillad ice monarch envoy` |
| 7 | `entity/song_chiyul.png` | entity-texture | No dedicated pin found in the 27 queries. | `solo leveling song chiyul` |
| 8 | `entity/thomas_andre.png` | entity-texture | No dedicated pin found in the 27 queries. | `solo leveling thomas andre goliath` |
| 9 | `entity/woo_jinchul.png` | entity-texture | No dedicated pin found in the 27 queries. | `solo leveling woo jinchul` |
| 10 | `entity/yoo_jinho.png` | entity-texture | No dedicated pin found in the 27 queries. | `solo leveling yoo jinho` |

## Replaced in this pass (original procedural art)

| Asset | Dimensions | Bytes | Category | Pinterest motif query (reference only) |
|-------|------------|-------|----------|----------------------------------------|
| `items/broken_hunter_dagger.png` | 128x128 | 25427 | item-icon | `solo leveling broken hunter dagger` |
| `items/pov_toggle.png` | 128x128 | 24194 | item-icon | `solo leveling system interface blue button icon` |
| `items/sprint_tracker_ring.png` | 128x128 | 25932 | item-icon | `solo leveling sprint tracker ring` |
| `entity/cha_haein.png` | 64x64 | 6935 | entity-texture | `solo leveling cha hae-in` |
| `entity/goto_ryuji.png` | 64x64 | 7020 | entity-texture | `solo leveling goto ryuji` |
| `entity/hwang_dongsoo.png` | 64x64 | 7006 | entity-texture | `solo leveling hwang dongsoo` |
| `entity/lee_joohee.png` | 64x64 | 6992 | entity-texture | `solo leveling lee joohee` |

## Sub-1 KB PNG report (all textures)

These files are below 1 KB. They are reported by `arise-validator all` and `arise-validator png textures`.
Sub-1 KB is informational only: compact flat-colour 64×64 entity sheets compress below 1 KB legitimately, while UI/block files are tiny flat panels. Each entry still needs a visual smoke-check in-game; stubbed entries are already listed above.

| Asset | Dimensions | Bytes | Reference status | Note |
|-------|------------|-------|------------------|------|
| `textures/entity/baruka.png` | 64x64 | 749 | mapped | compact 64x64 sheet |
| `textures/entity/kang_taeshik.png` | 64x64 | 739 | mapped | compact 64x64 sheet |
| `textures/entity/shadow_soldier.png` | 64x64 | 702 | mapped | compact 64x64 sheet |
| `textures/entity/shadow_tusk.png` | 64x64 | 723 | mapped | compact 64x64 sheet |
| `textures/entity/song_chiyul.png` | 64x64 | 738 | stub | compact 64x64 sheet; stub - needs replacement |
| `textures/entity/sung_jinah.png` | 64x64 | 989 | mapped | compact 64x64 sheet |
| `textures/entity/tusk.png` | 64x64 | 766 | mapped | compact 64x64 sheet |
| `textures/entity/woo_jinchul.png` | 64x64 | 735 | stub | compact 64x64 sheet; stub - needs replacement |
| `textures/entity/yoo_jinho.png` | 64x64 | 733 | stub | compact 64x64 sheet; stub - needs replacement |
| `textures/ui/sl_hud_divider.png` | 128x4 | 203 | mapped | flat-colour UI/block panel |
| `textures/ui/sl_hud_panel.png` | 128x64 | 757 | mapped | flat-colour UI/block panel |
| `textures/blocks/gate_barrier.png` | 32x32 | 730 | mapped | flat-colour UI/block panel |

## Mapping summary

- Assets audited: **51**
- Mapped with explicit pins: **41**
- Stubs: **10**
- Sub-1 KB PNGs: **12**

## How the next pass should use this list

1. Run the exact query (or a tighter one) in Pinterest and record the selected pin ID + URL + element taken in `asset_map.json`.
2. Keep the current PNG only as an original under-drawing; redraw silhouette/palette from the pin without tracing.
3. Flip `status` to `"mapped"`, remove the row from this table (move it into `PINTEREST_REFS.md`), and rerun `python tools/validate_references.py` (or `arise-validator all .`).
