# arise_core — Rust engine for Arise (Fabric 1.21.11)

The Rust cdylib `arise_core` owns all authoritative gameplay math for the Arise mod. Java
(`com.arise.mod.nativebridge.NativeBridge`) is a thin high-FPS shell that marshals values
across 13 JNI exports, every one wrapped in `std::panic::catch_unwind`.

## Crate layout

| File | Responsibility |
|------|----------------|
| `lib.rs` | crate root, re-exports, test module |
| `shadow.rs` | shadow cap, aggro table, `resolve_shadow_entity`, `shadow_for_boss`, `SHADOW_ENTITY`, `BOSS_TO_SHADOW`, `AGGRO_TABLE` |
| `xp.rs` | `xp_threshold`, `apply_xp_gain`, boss XP table (17 entries), `total_xp_for_level` |
| `dungeon.rs` | `generate_layout`, `tier_spec`, `score_dungeon_layout`, deterministic SplitMix64 dungeon gen |
| `combat.rs` | `evaluate` — `boss_phase`, `skill`, `shadow_from_boss`, `resolve_shadow`, `aggro` (`arise.combat.v1`) |
| `jni_bridge.rs` | 13 JNI exports, all `catch_unwind`-guarded |
| `validator.rs` | `arise.validator.v1` audits (manifest/lang/fabric_manifest/pack_mcmeta/lang_json/png/refs/fabric root) |
| `bin/arise_validator.rs` | `arise-validator` CLI (`fabric`, `manifest`, `lang`, `png`, `refs`, `all`) |

## Build

```powershell
cargo build --release --manifest-path rust/Cargo.toml --offline
# → rust/target/release/arise_core.dll (+ libarise_core.so/.dylib)
# → rust/target/release/arise-validator.exe

cargo test --manifest-path rust/Cargo.toml --offline
# → 51 passed, 0 failed
```

Gradle ties into this via `build.gradle` task `cargoBuild` (runs `cargo build --release`,
forwards `--offline`), and `processResources` bundles `arise_core.dll` into
`natives/windows-x86_64/` inside the mod JAR so `NativeBridge.loadBundledNative()` can
extract and load it when `System.loadLibrary` cannot find it on `java.library.path`.

## JNI surface (13 exports)

See `docs/CONTRACT.md` for the full contract spec (`arise.jni.v1`, `arise.xp.v1`,
`arise.dungeon.v1`, `arise.combat.v1`, `arise.validator.v1`).

Golden values (Bedrock-parity, tested):
- `shadowCap(0)=4`, `shadowCap(1+)=6`; `canSummonShadow=max(0,current)<cap`
- `aggro(20,8,4,0.25)=16.694`; `aggro(-50,-5,99,99)=2.0`; `aggro(20,0,100,0)=34.4`
- `shadowDamageMultiplier(4)=1.32`, `(99)=1.48`, `(-4)=1.0`
- `xpThreshold(level)=max(1,level)*150`
- `applyXpGain(1,100,250)` → level 2, xp 200, levels_gained 1, threshold 300, total_xp 350
- `boss_phase`: strict `<0.30`; dead never transitions; phase 2 idempotent
- 17 boss XP entries (statue_of_god 150 … hwang_dongsoo 300)
- 6 skills (mutilate, ruler, domain, dagger_rush, shadow_exchange, bloodlust)

## Degraded mode

When `arise_core` is missing/mismatched, every Java wrapper returns neutral fallbacks and
`arise.jni.v1` error JSON. The mod remains playable in degraded mode (no crashes); the HUD
shows `arise_core offline (degraded mode)`.

## Validator

`arise-validator.exe all <root>` audits a repo root in Arise (Fabric) or Bedrock mode:
fabric resources, PNGs (sub-1 KB), Pinterest refs (asset_map/queries/stubs), text mojibake/BOM,
mixins, fabric.mod.json, pack.mcmeta. Exit codes 0/1/2.

```
arise-validator.exe fabric .          # Arise mod root
arise-validator.exe all .             # full Arise root audit (requires HANDOFF_NOTES.md)
arise-validator.exe all "C:\...\AllInOne_Bedrock"   # Bedrock parity (read-only)
```
