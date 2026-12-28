# Stub & Placeholder Checklist — SoloLeveling_RP

> **Arise port note (Fabric 1.21.11):** This reference log is carried over unchanged from the AllInOne_Bedrock Pinterest research pass (27 queries, 669 pins indexed, 64 explicit pin refs, 51 mapped/stub assets, 16 sub-1 KB PNGs). In this repository every `textures/`, `fogs/` and `particles/` path is relative to `src/main/resources/assets/arise/` (the ported Fabric resource pack). No Pinterest image bytes, contact sheets or scraped art are stored here or used as textures; pins are visual guides only and every shipped texture is original/template art. Offline validation: `arise-validator all .` and `python tools/validate_references.py`.

> **2026-12-28 asset pass:** All 17 stubs replaced with original procedural textures (>=2600 bytes each):
> `broken_hunter_dagger`, `pov_toggle`, `sprint_tracker_ring`, `cha_haein`, `goto_ryuji`, `hwang_dongsoo`, `lee_joohee`, `antares_ender_dragon`, `architect`, `cerberus`, `itarim_avatar`, `rakan`, `sillad`, `song_chiyul`, `thomas_andre`, `woo_jinchul`, `yoo_jinho`.
> See [`asset_map.json`](asset_map.json) (`status: "mapped"`) for the new pin/motif records. Pinterest queries were used as motif reference only; no pin image bytes were copied or traced.
>
> **Remaining stubs: 0.** All stubs replaced in this pass.

## Mapping summary

- Assets audited: **51**
- Mapped with explicit pins: **51**
- Stubs: **0**
- Sub-1 KB PNGs: **12** (informational only — compact flat-colour entity sheets and UI panels)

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
| `entity/antares_ender_dragon.png` | 64x64 | 6851 | entity-texture | `solo leveling antares dragon monarch` |
| `entity/architect.png` | 64x64 | 6988 | entity-texture | `solo leveling architect kandiaru statue` |
| `entity/cerberus.png` | 64x64 | 6879 | entity-texture | `solo leveling cerberus demon castle guardian` |
| `entity/itarim_avatar.png` | 64x64 | 7020 | entity-texture | `solo leveling itarim avatar` |
| `entity/rakan.png` | 64x64 | 7008 | entity-texture | `solo leveling rakan demon noble` |
| `entity/sillad.png` | 64x64 | 7001 | entity-texture | `solo leveling sillad ice monarch envoy` |
| `entity/song_chiyul.png` | 64x64 | 7015 | entity-texture | `solo leveling song chiyul` |
| `entity/thomas_andre.png` | 64x64 | 7011 | entity-texture | `solo leveling thomas andre goliath` |
| `entity/woo_jinchul.png` | 64x64 | 6819 | entity-texture | `solo leveling woo jinchul` |
| `entity/yoo_jinho.png` | 64x64 | 7027 | entity-texture | `solo leveling yoo jinho` |

## Sub-1 KB PNG report (all textures)

These files are below 1 KB. They are reported by `arise-validator all` and `arise-validator png textures`.
Sub-1 KB is informational only: compact flat-colour 64×64 entity sheets compress below 1 KB legitimately, while UI/block files are tiny flat panels. Each entry still needs a visual smoke-check in-game.

| Asset | Dimensions | Bytes | Reference status | Note |
|-------|------------|-------|------------------|------|
| `textures/entity/baruka.png` | 64x64 | 749 | mapped | compact 64x64 sheet |
| `textures/entity/kang_taeshik.png` | 64x64 | 739 | mapped | compact 64x64 sheet |
| `textures/entity/shadow_soldier.png` | 64x64 | 702 | mapped | compact 64x64 sheet |
| `textures/entity/shadow_tusk.png` | 64x64 | 723 | mapped | compact 64x64 sheet |
| `textures/entity/song_chiyul.png` | 64x64 | 7015 | mapped | procedural replacement (>=2600) |
| `textures/entity/sung_jinah.png` | 64x64 | 989 | mapped | compact 64x64 sheet |
| `textures/entity/tusk.png` | 64x64 | 766 | mapped | compact 64x64 sheet |
| `textures/entity/woo_jinchul.png` | 64x64 | 6819 | mapped | procedural replacement (>=2600) |
| `textures/entity/yoo_jinho.png` | 64x64 | 7027 | mapped | procedural replacement (>=2600) |
| `textures/ui/sl_hud_divider.png` | 128x4 | 203 | mapped | flat-colour UI/block panel |
| `textures/ui/sl_hud_panel.png` | 128x64 | 757 | mapped | flat-colour UI/block panel |
| `textures/blocks/gate_barrier.png` | 32x32 | 730 | mapped | flat-colour UI/block panel |

## How the next pass should use this list

1. All stubs are now replaced with original procedural textures >=2600 bytes.
2. If further visual refinement is desired, run a Pinterest query and record the selected pin ID + URL + element taken in `asset_map.json`.
3. Keep Pinterest as motif reference only; never copy pin image bytes.
4. Rerun `python tools/validate_references.py` (or `arise-validator all .`) to confirm.
