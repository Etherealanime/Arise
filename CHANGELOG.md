# Changelog — Arise (Solo Leveling)

All notable changes to the Arise mod are documented in this file.

## [v1.0.0] — 2026-12-26

### Rust-primary engine (`arise_core`) + Fabric 1.21.11 shell

This release rebuilds Arise as a **Rust-primary** mod for Minecraft `1.21.11` (Java 21).
All authoritative gameplay math lives in the `arise_core` cdylib (13 JNI exports, every
boundary wrapped in `std::panic::catch_unwind`); Java 21 is a thin high-FPS Fabric shell.

### Contracts (`arise.*`)
- `arise.jni.v1` — native status / degraded mode
- `arise.dungeon.v1` — deterministic dungeon layout (seed, tier E–S), score 0–100
- `arise.xp.v1` — XP thresholds (`max(1,level)*150`), boss XP table (17 entries), apply gain
- `arise.combat.v1` — `boss_phase`, `skill`, `shadow_from_boss`, `resolve_shadow`, `aggro`
- `arise.validator.v1` — off-game audits (manifest/lang/fabric_manifest/pack_mcmeta/lang_json/png)

### Features
- **Shadow Extraction & Army:** extract Igris/Beru/Tusk/Soldier from defeated bosses; cap 4 base / 6 upgraded.
- **Dungeon Gates (E–S Rank):** Rust-generated deterministic layouts; waves, boss, exit unlock.
- **System progression:** level/xp/upgrades/mana NBT-backed; Rust-driven thresholds and apply gain.
- **Combat skills:** mutilate, ruler, domain, dagger_rush, shadow_exchange, bloodlust (Bedrock parity + Arise expansions).
- **Boss phase transitions:** strict `<0.30` HP; dead never transitions; phase 2 idempotent.
- **HUD:** top-left panel (Lv, XP, Shadows, MP, cooldown legend M/R/D/G/S/B); degraded warning.
- **Native bridge:** graceful missing/mismatched library handling; bundled `natives/<os>-<arch>/`.

### Technical
- **Fabric 1.21.11** (Yarn `1.21.11+build.1`), **Fabric API `0.135.1+1.21.11`**, **Java 21**, Fabric Loader `>=0.16.10`
- Loom 1.14.10, Gradle 9.9.4
- `mod_id: arise`, package `com.arise.mod`, native lib `arise_core`, CLI `arise-validator`
- `pack.mcmeta`: `min_format 75`, `max_format 94` (1.21.11)
- `arise.mixins.json`: `client: []` (LivingEntityMixin, MobEntityMixin only)
- 23 item definitions, 6 gate blocks, 83 lang keys, 27 sound events
- `cargo test --offline`: 51 passed, 0 failed
- `arise-validator.exe all .`: EXIT=0

### Removed
- Stale `allinonemod` / `sololeveling` / Java 17 / 1.20.2 references (mod id, package, paths)
- Modern Minecraft and Peak Horizon content

### Build artifact
- **JAR:** `build/libs/arise-1.0.0.jar` (bundles `natives/windows-x86_64/arise_core.dll`)
- **Required dependency:** Fabric API `0.135.1+1.21.11` (Minecraft 1.21.11)
