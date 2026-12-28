# Arise — Solo Leveling — Fabric 1.21.11 (Java 21 + Rust engine)

A **Solo Leveling**-inspired Fabric `1.21.11` mod. Earn power gradually through Jinwoo's System:
train, level up, extract shadows from defeated bosses, summon your Shadow Army, and conquer
Dungeon Gates (E–S Rank). All authoritative math lives in a Rust engine (`arise_core`); Java 21
is a thin high-FPS Fabric shell.

---

## Architecture

| Layer | Responsibility |
|-------|----------------|
| **Rust** (`arise_core` cdylib) | Shadow caps, aggro tables, dungeon wave/tier math, boss HP<30% phase transitions, XP/leveling curves, skill cooldown/damage formulas, contract validation (`arise.dungeon.v1`, `arise.xp.v1`, `arise.validator.v1`, `arise.jni.v1`, `arise.combat.v1`). 13 JNI exports, every boundary wrapped in `std::panic::catch_unwind`. |
| **Java 21** (Fabric shell) | Entrypoint, registries, mixins, entity/boss hooks, HUD rendering, network sync, `NativeBridge` (13 exports). No heavy math/JSON loops on the server/render thread. |

**Branch:** `feat/arise-1.21.11-rust`  |  **Repo:** `https://github.com/Etherealanime/Arise`  |  **PR:** against `main`

---

## Features

- **Shadow Extraction & Army:** Defeat ranked bosses, extract shadows (Igris, Beru, Tusk, Soldier), summon up to cap (4 base / 6 upgraded).
- **Dungeon Gates (E–S Rank):** Rust-generated deterministic dungeon layouts; waves, boss, exit unlock.
- **System progression:** XP thresholds (`max(1,level)*150`), boss XP table (17 entries), level-up sync.
- **Combat skills:** mutilate, ruler, domain, dagger_rush, shadow_exchange, bloodlust — all formulas from Rust `arise.combat.v1`.
- **Boss phase transitions:** strict `<0.30` HP gate, dead never transitions, phase 2 idempotent.
- **HUD:** top-left status panel (Lv, XP, Shadows, MP, cooldown legend M/R/D/G/S/B); degraded warning when `arise_core` offline.
- **Native bridge:** graceful missing/mismatched library handling with clear logging; bundled `natives/<os>-<arch>/` in the JAR.

---

## Keybinds

| Key | Action |
|-----|--------|
| `R` | Use skill (mutilate) |
| `G` | Summon / dismiss shadow |
| `V` | Shadow exchange |

---

## How to Build & Play

**Requirements:** JDK 21, Gradle 9.9.4 (wrapper included), Rust toolchain (for `arise_core`).

```powershell
# Set JAVA_HOME to JDK 21 each shell:
$env:JAVA_HOME="C:\Users\Satyam Kumar\AppData\Local\Programs\Microsoft\jdk-21.0.13.103-hotspot"
$env:Path="$env:JAVA_HOME\bin;$env:Path"

# Java compile (offline):
./gradlew compileJava --offline

# Full build (bundles arise_core.dll into natives/; produces build/libs/arise-1.0.0.jar):
./gradlew build --offline

# Rust only:
cd rust
cargo build --release --offline
cargo test --offline        # 51 passed, 0 failed
```

1. Copy `build/libs/arise-1.0.0.jar` **and Fabric API `0.135.1+1.21.11`** into `.minecraft/mods/`.
2. Launch Minecraft `1.21.11` with Fabric Loader.
3. (Optional) Run the pure-JDK JNI smoke test: `.\scripts\check-java.ps1` (loaded + degraded mode).
4. (Optional) Run the validator: `.\rust\target\release\arise-validator.exe all .`

**Offline build note:** The first `gradle build --offline` before any online run can fail on
`remapJar` (some LWJGL natives jars not in the Gradle cache). Run `gradle build` online once,
then `--offline` works (tasks up-to-date). `gradle compileJava --offline` always works.

---

## Project Structure

```
src/main/java/com/arise/mod/
├── AriseMod.java                    # Mod initializer, registries, commands, events
├── nativebridge/
│   ├── NativeBridge.java            # 13 JNI exports + graceful degraded mode
│   └── NativeJson.java              # pure-JDK JSON reader
├── boss/
│   ├── AriseBoss.java               # boss interface
│   ├── AriseBossEntity.java         # boss mob, phase gate tick (<30% HP)
│   ├── BossHooks.java               # onLivingDeath → XP + shadow extraction
│   └── BossPhaseService.java        # Rust boss_phase + effects + broadcast
├── entity/
│   ├── AriseMobEntity.java          # base mob
│   ├── ShadowSoldierEntity.java     # shadow soldier (never targets players)
│   └── ...
├── block/DungeonGateBlock.java      # E–S gate blocks
├── registry/
│   ├── AriseAttachments.java
│   ├── AriseBlocks.java
│   ├── AriseItems.java              # + registerCreativeEntries (combat/ingredients/functional)
│   └── AriseEntities.java           # boss/shadow/mob types
├── progress/PlayerProgress.java     # NBT-backed level/xp/cooldowns; Rust-driven
├── network/
│   ├── ArisePayloads.java           # ActionPayload (C2S), SyncStatePayload (S2C)
│   ├── AriseSync.java               # one snapshot per state change
│   └── AriseNetworking.java         # payload registry + dispatch
├── shadow/ShadowArmyService.java    # summon, cap, roster, onBossDefeated, nearestOwned
├── combat/SkillService.java         # Rust skill op; targets/damage/effects/XP
├── command/AriseCommands.java       # /arise status|xp|skill|shadow|dungeon|phase|version
├── event/AriseServerEvents.java     # join/respawn sync
├── client/
│   ├── AriseClient.java             # renderers, keybinds, HUD, SyncState receiver
│   ├── hud/ClientState.java         # synced state cache
│   ├── hud/AriseHud.java            # top-left panel
│   └── render/AriseHumanoidRenderer.java
└── mixin/
    ├── LivingEntityMixin.java       # onDeath → BossHooks
    └── MobEntityMixin.java          # shadow never targets players
src/main/resources/
├── fabric.mod.json                  # id: arise, Java 21, Fabric API 0.135.1+1.21.11
├── pack.mcmeta                      # min_format 75, max_format 94 (1.21.11)
├── arise.mixins.json                # client: [] (LivingEntity, MobEntity mixins)
├── assets/arise/
│   ├── items/*.json                 # 23 item definitions (minecraft:model)
│   ├── models/item/<name>.json      # layer0 arise:items/<name>
│   ├── models/block/<gate>.json     # cube_all texture arise:blocks/<gate>
│   ├── blockstates/<gate>.json      # 6 gate states
│   ├── textures/{items,entity,ui,blocks}
│   ├── entity, models/entity, animations, animation_controllers
│   ├── particles, fogs, ui
│   ├── sounds/{sl,solo}/** (27 ogg events)
│   ├── sounds.json, lang/en_us.json (83 keys), icon.png, poly_budget.json
├── data/arise/
│   ├── loot_table/{blocks/<gate>,entity/{goblin,lycan,kasaka_venom_fang,blood_red_igris}}
│   └── recipe/{mana_potion,system_backpack}
└── data/minecraft/tags/block/{mineable/pickaxe,needs_diamond_tool}
rust/
├── Cargo.toml, src/{lib,shadow,xp,dungeon,combat,jni_bridge,validator}.rs, bin/arise_validator.rs
tools/
└── jni_smoke/NativeBridgeSmokeTest.java   # 13 exports, golden values, degraded mode
scripts/
└── check-java.ps1                   # JDK 21 stub compile + JNI smoke test
docs/
├── PARITY_MAP.md   # all 20 Bedrock scripts → Arise
├── CONTRACT.md     # arise.* contract spec
└── OPTIMIZATION.md # 8 GB RAM laptop notes
assets/pinterest_refs/   # asset_map.json, queries.json, stubs, README, ART_REPLACEMENT_PLAN
PINTEREST_REFS.md
HANDOFF_NOTES.md         # Bedrock-only verification commands (no F3, /data get, /tellraw, ...)
```

---

## Pinterest-only asset rule

References/moodboards live in `assets/pinterest_refs/` backed by `PINTEREST_REFS.md`,
`asset_map.json`, `queries.json` (27 queries, 669 pins indexed, 64 pin refs, 51 assets:
34 mapped / 17 stubs, 16 sub-1 KB PNGs). **Never** use raw Pinterest/scraped/anime images;
original/template/procedural assets only. 17 stubs and 16 sub-1 KB PNGs have exact
dimensions (16/32/64/128) and replacement priorities. All mod textures ≥2600 bytes;
zero new sub-1 KB PNGs introduced by the port.

**Untouched (0 diffs):** `PeakHorizon_*` / `SuperBoats_*` / Bedrock `SoloLeveling_BP` /
`SoloLeveling_RP` — never modified; `main.js` keeps `import "./narrative_engine.js"`;
no `main.json`.

---

## Verification

| Task | Command | Expected |
|------|---------|----------|
| Rust tests | `cargo test --offline` | 51 passed, 0 failed |
| Rust release | `cargo build --release --offline` | `arise_core.dll` + `arise-validator.exe` |
| Java compile | `./gradlew compileJava --offline` | BUILD SUCCESSFUL |
| Gradle build | `./gradlew build --offline` | BUILD SUCCESSFUL (after one online run) |
| Validator fabric | `arise-validator.exe fabric .` | EXIT=0 |
| Validator all | `arise-validator.exe all .` | EXIT=0 |
| JNI smoke | `.\scripts\check-java.ps1` | EXIT=0 (loaded + degraded) |
| Bedrock parity | `arise-validator.exe all "<AllInOne_Bedrock>"` | EXIT=0, scripts=20 |

Bedrock-only verification commands (no `F3`, `/data get`, `/tellraw`,
`/functions loot_tables:list`) are in `HANDOFF_NOTES.md`.

---

## Branch / PR

- Coordinate with Shivam/Pancham via feature branches/PRs; no cross-PC writes.
- Push `feat/arise-1.21.11-rust`, open PR against `main`.
- Confirm clean `git status` and 0 diffs in `PeakHorizon_*`/`SuperBoats_*` before merging.
