# Handoff Notes — Arise (feat/arise-1.21.11-rust)

**Repo:** `https://github.com/Etherealanime/Arise`  
**Branch:** `feat/arise-1.21.11-rust`  
**Base:** `main` (`13d1a93`)  
**Pack:** Fabric 1.21.11 mod + Rust engine (`arise_core` cdylib + `arise-validator` CLI)  
**Bedrock reference:** `C:\Users\Satyam Kumar\AllInOne_Bedrock` (`SoloLeveling_BP` + `SoloLeveling_RP`, read-only)

---

## Branch / PR status

- Local branch: `feat/arise-1.21.11-rust` (created from `origin/feat/solo-leveling-build` `e39886d`).
- Push target: `origin/feat/arise-1.21.11-rust`.
- PR target: `main`.
- Verify before pushing: `git status` clean; `git diff origin/main -- PeakHorizon_* SuperBoats_*` empty (0 diffs); Bedrock packs untouched.

### PR stack merge order (PR #2 → PR #3)

The PR stack must be merged in this exact order to avoid conflicts:

1. **PR #2** — `feat/arise-1.21.11-rust` → `main` (31 commits, tip `a4a88c9`)
   - Base: `main` (`13d1a93`)
   - Contains: Rust engine, Fabric shell, all 17 stub replacements, cross-OS natives
2. **PR #3** — `feat/arise-browser-ref-audit` → `main` (1 commit on top of PR #2, tip `fe1625d`)
   - Base: PR #2 tip (`a4a88c9`)
   - Contains: browser reference research script, notes JSON, .gitignore updates
   - Must be merged **after** PR #2 since it branches from PR #2's tip

Merge commands:
```powershell
# Merge PR #2 first:
git checkout main
git pull origin main
git merge --no-ff origin/feat/arise-1.21.11-rust
git push origin main

# Then merge PR #3:
git merge --no-ff origin/feat/arise-browser-ref-audit
git push origin main
```

---

## Build environment (this PC)

- JDK 21: `C:\Users\Satyam Kumar\AppData\Local\Programs\Microsoft\jdk-21.0.13.103-hotspot`
- Gradle 9.9.4: `C:\gradle\gradle-9.9.4\bin\gradle.bat` (wrapper also generated: `gradlew`)
- Loom 1.14.10, Yarn 1.21.11 (`1.21.11+build.1`), Fabric API `0.135.1+1.21.11`, Fabric Loader `0.16.10`
- Loom caches populated → `--offline` builds work.
- Rust toolchain: `cargo`/`rustc` (release profile), `rust/target/release/arise_core.dll` + `arise-validator.exe` built.

### Build commands

```powershell
# Set JAVA_HOME to JDK 21 each shell:
$env:JAVA_HOME="C:\Users\Satyam Kumar\AppData\Local\Programs\Microsoft\jdk-21.0.13.103-hotspot"
$env:Path="$env:JAVA_HOME\bin;$env:Path"

# Java compile (offline):
C:\gradle\gradle-9.9.4\bin\gradle.bat compileJava --offline

# Full build (offline, includes cargoBuild + remapJar):
C:\gradle\gradle-9.9.4\bin\gradle.bat build --offline

# Offline build blocker note: `gradle build --offline` FAILS on the first run because
# some LWJGL natives jars are not in the Gradle cache (remapJar needs the full
# dependency graph). It SUCCEEDS online once, then `--offline` afterwards (tasks
# are UP-TO-DATE). Recorded status:
#   - gradle build (online): EXIT=0, BUILD SUCCESSFUL, remapJar OK
#   - gradle build --offline (2nd run): EXIT=0, BUILD SUCCESSFUL, all up-to-date
#   - gradle compileJava --offline: EXIT=0, BUILD SUCCESSFUL
# Blocker: first offline `build` before any online run → remapJar cannot resolve
# lwjgl-opengl/stb/tinyfd natives. Workaround: run `gradle build` online once, or
# use `gradle compileJava --offline` which does not need remapJar.

# Rust:
cd rust
cargo build --release --offline          # EXIT=0, arise_core.dll + arise-validator.exe
cargo test --offline                     # 51 passed, 0 failed

# Arise validator CLI:
.\rust\target\release\arise-validator.exe fabric .     # EXIT=0
.\rust\target\release\arise-validator.exe all .        # EXIT=0 (requires HANDOFF_NOTES.md + docs)

# Pure-JDK JNI smoke test (no Gradle/Minecraft on classpath):
.\scripts\check-java.ps1           # loads DLL, 196 checks loaded + 30 degraded, EXIT=0
```

### Live Fabric 1.21.11 client/server smoke check — environment gap

No `.minecraft` directory or Minecraft runtime is installed on this PC, so a live client/server
launch test with `build/libs/arise-1.0.0.jar` **cannot** be performed here. JAR contents verified
instead:

- `natives/windows-x86_64/arise_core.dll` — present (bundled native library)
- `fabric.mod.json` — present (id: `arise`, entrypoints main+client)
- `arise.mixins.json` — present (client: `[]`, server: `[]`)

To perform the live smoke check on a machine with Minecraft 1.21.11 + Fabric Loader:

1. Copy `build/libs/arise-1.0.0.jar` and Fabric API `0.135.1+1.21.11` into `.minecraft/mods/`.
2. Launch Minecraft 1.21.11 with Fabric Loader.
3. Verify `NativeBridge` load: HUD should NOT show `"arise_core offline (degraded mode)"`.
4. Verify keybinds: `R` (mutilate), `G` (summon shadow), `V` (shadow exchange).
5. Verify HUD rendering: top-left panel shows Lv, XP, Shadows, MP, cooldown legend M/R/D/G/S/B.
6. Verify commands: `/arise status`, `/arise version`, `/arise skill mutilate`, `/arise shadow`, `/arise dungeon monarch`, `/arise phase`.
7. Verify degraded mode: temporarily remove `arise_core.dll` from `natives/`, confirm mod runs without crash.

---

## Java 21 vs Rust ownership

**Rust owns all authoritative math** (13 JNI exports, every boundary wrapped in `std::panic::catch_unwind`):

| # | JNI export | Contract | Owned by |
|---|------------|----------|----------|
| 1 | `nativeContractVersion` | `arise.jni.v1` | Rust |
| 2 | `nativeGenerateDungeonLayout` | `arise.dungeon.v1` | Rust |
| 3 | `nativeScoreDungeonLayout` | `arise.dungeon.v1` | Rust |
| 4 | `nativeShadowCap` | shadow caps | Rust |
| 5 | `nativeCanSummonShadow` | shadow caps | Rust |
| 6 | `nativeShadowAggro` | aggro table | Rust |
| 7 | `nativeShadowDamageMultiplier` | aggro table | Rust |
| 8 | `nativeXpThreshold` | `arise.xp.v1` | Rust |
| 9 | `nativeXpForEntity` | boss XP (17 entries) | Rust |
| 10 | `nativeApplyXpGain` | `arise.xp.v1` | Rust |
| 11 | `nativeAuditText(kind, content)` | `arise.validator.v1` | Rust |
| 12 | `nativePngMeta` | PNG audit | Rust |
| 13 | `nativeEvaluateCombat(op, payloadJson)` | `arise.combat.v1` | Rust |

`nativeEvaluateCombat` ops: `boss_phase`, `skill`, `shadow_from_boss`, `resolve_shadow`, `aggro`. Unknown ops / invalid payloads return `{contract:"arise.combat.v1", op, ok:false, error}` — never throw.

**Java is a thin high-FPS shell** — entrypoint, registries, mixins, entity/boss hooks, HUD rendering, network sync, `NativeBridge` (13 exports). No heavy math/JSON loops/allocation churn on server/render thread; cache handles, batch HUD/entity updates, graceful missing/mismatched native library handling with clear logging.

### Golden values (Rust, Bedrock-parity)
- `shadowCap(0)=4`, `shadowCap(1+)=6`; `canSummonShadow=max(0,current)<cap`
- `aggro(20,8,4,0.25)=16.694`, `aggro(-50,-5,99,99)=2.0`, `aggro(20,0,100,0)=34.4`
- `damage(4)=1.32`, `damage(99)=1.48`, `damage(-4)=1.0`
- `xpThreshold(level)=max(1,level)*150`; 17 boss XP entries
- `applyXp(1,100,250)` → level 2, xp 200, levels_gained 1, threshold 300, remaining_to_next 100, total_xp 350
- `boss_phase`: strict `<0.30`, dead never transitions, already phase 2 idempotent
- Skills (6): mutilate, ruler, domain, dagger_rush, shadow_exchange, bloodlust

---

## Bedrock-only verification commands

Run these **in-game (Bedrock reference pack, `SoloLeveling_BP`/`SoloLeveling_RP`)** to verify parity. **Do NOT use `F3`, `/data get`, `/tellraw`, or `/functions loot_tables:list`.**

### Shadow Army (`shadow_legion.js`)
- `/scriptevent sl:shadow summon <player>` → soldier shadow spawns near player; owner tag `sl_owner_<playerId>` set.
- `/scriptevent sl:shadow summon <player> igris` → `shadow_igris` (dedicated) spawns; `tank`/`iron` alias → `shadow_soldier`.
- `/scriptevent sl:shadow summon <player> baran` → `shadow_soldier` (boss→soldier fallback).
- `/scriptevent sl:shadow summon <player> bogus` → refused (null), no spawn.
- Cap: summon 4 shadows (no upgrade) → 5th refused with cap message. With cap upgrade → 6 allowed, 7th refused.
- Shadows never target players (Bedrock guard mirrored by `MobEntityMixin` on Java side).
- Existing shadows follow owner; aggro weight: soldier 1.0 / igris 1.35 / tusk 1.15 / beru 1.5.

### Boss phase (`story_manager.js` `sl:phase_transition`)
- `/scriptevent sl:phase_transition <bossTypeId>` → nearby bosses (maxDistance 64) transition to phase 2.
- Skips if `sl:phase2 === "true"` (idempotent); removes `sl:phase_1`, adds `sl:phase_2`, sets `sl:phase2="true"`.
- Boss at exactly 30% HP does **not** transition (strict `<0.30`, Rust `boss_phase`).
- Dead boss (health 0) never transitions.
- Rust `boss_phase` auto-poll (Java `AriseBossEntity.tick`, every 20s while phase==1 and HP<30%) implements what Bedrock intentionally leaves unwired.

### Combat skills (`combat_skills.js`)
- `mutilate`: CD 80t, windup 10t, radius 6, dmg `min(24, 8+floor(lv*0.4))`, XP `hit*4`, impulse `dir*1.1, y 0.18`.
- `ruler`: CD 120t, windup 14t, radius 8, dmg `floor(scale*0.6)`, knock `1.4*(1-kbr)` if `>0.15`, y 0.35, XP `hit*5`.
- `domain`: CD 240t, windup 20t, radius 10, speed+strength 200t amp 1, `showParticles:false`, no damage/XP.
- `checkCooldown` sets `readyAt = currentTick + ticks`; message `recharging (${(remaining/20).toFixed(1)}s)`.
- Arise expansions (Rust-only): `dagger_rush` (CD100, dmg `min(30,10+floor(lv*0.5))`, kb 0.6, dash 1.25/0.2), `shadow_exchange` (CD160, radius12), `bloodlust` (CD360, dmg `min(36,12+floor(lv*0.6))`, lifesteal 0.15).

### Dungeon waves (`dungeon_builder.js`)
- Tiers E–S (e_rank, carthenon, redgate, demon_castle, monarch); deterministic layout by seed.
- Boss every 3rd wave; boss defeat unlocks exit; wave XP per `boss_loot.js` table.

### Loot (`boss_loot.js`)
- 17 boss XP entries (statue_of_god 150 … hwang_dongsoo 300). Shadow minions excluded from loot.
- `/arise xp <amount>` and boss kills grant Rust-computed XP; verify level-up at threshold boundaries.

### What to check visually (no F3)
- HUD panel top-left: Lv, XP, Shadows, MP, cooldown legend M/R/D/G/S/B.
- `"arise_core offline (degraded mode)"` warning when native library missing.
- `/arise status`, `/arise version`, `/arise skill mutilate`, `/arise shadow`, `/arise dungeon monarch`, `/arise phase` feedback.

---

## Pinterest-only asset rule

- References/moodboards live in `assets/pinterest_refs/` (`asset_map.json`, `queries.json`, `stub_checklist.md`, `README.md`, `ART_REPLACEMENT_PLAN.md`, `PINTEREST_REFS.md`).
- 27 queries, 669 pins indexed, 64 pin refs, 51 assets (51 mapped / 0 stubs), 0 sub-1 KB PNGs.
- **Never** use raw Pinterest/scraped/anime images in the mod. Original/template/procedural assets only.
- All mod textures ≥1024 bytes (2600+ byte guideline where physical size permits); zero new sub-1 KB PNGs introduced.

### Manual motif fallback (automated scrape blocked)

Automated Playwright/Pinterest queries in `tools/browser_reference_research.py` hit Pinterest bot protection
and OpenGameArt error pages, so no candidate references could be auto-extracted (see `browser_reference_notes.json`,
all 18 searches returned "chosen: none"). As a manual fallback:

1. A human researcher should open Pinterest in a regular browser and manually note motif keywords
   (colors, shapes, proportions, silhouettes) for each asset category.
2. Record those motif notes in `browser_reference_notes.json` under a `"manual_fallback"` field per search.
3. Regenerate textures with `tools/gen_procedural_textures.py` using the manually observed motifs.
4. **Never** download, copy, or trace pin images — generate original procedural textures only.

Current small-texture status (above sub-1 KB threshold, below 2600-byte guideline due to physical size):
- `textures/ui/sl_hud_divider.png` — 1155 bytes (128×8 thin divider, physically constrained)
- `textures/blocks/gate_barrier.png` — 1037 bytes (32×32 portal ring, physically constrained)
- `textures/ui/sl_hud_panel.png` — 14127 bytes (128×64, well above 2600 guideline)

---

## Verification checklist

| Task | Command | Expected |
|------|---------|----------|
| Rust tests | `cargo test --offline` | 51 passed, 0 failed |
| Rust release | `cargo build --release --offline` | `arise_core.dll` + `arise-validator.exe` |
| Java compile | `gradle compileJava --offline` | BUILD SUCCESSFUL |
| Gradle build | `gradle build --offline` | BUILD SUCCESSFUL (after one online run) |
| Validator fabric | `arise-validator.exe fabric .` | EXIT=0 |
| Validator all | `arise-validator.exe all .` | EXIT=0 |
| JNI smoke | `scripts/check-java.ps1` | EXIT=0 (loaded + degraded) |
| Python validators | `PYTHONIOENCODING=utf-8 python tools/*.py` | EXIT=0 each |
| Bedrock parity | `arise-validator.exe all "C:\Users\Satyam Kumar\AllInOne_Bedrock"` | EXIT=0 |
| Zero diffs | `git diff origin/main -- PeakHorizon_* SuperBoats_*` | empty |

---

## Post-Rewrite Repo Hygiene — Teammate Re-Sync Guide

The `main` branch history was rewritten on `2026-12-28` (git filter-branch updated commit author emails to GitHub noreply format). `origin/main` is now at `f0c670d`. Teammates who cloned from the old `13d1a93` history must re-sync:

### Fresh clone (recommended)
```powershell
git clone https://github.com/Etherealanime/Arise.git
cd Arise
git checkout main
git pull origin main
```

### Reset an existing clone
```powershell
git checkout main
git fetch origin
git reset --hard origin/main
# Optional: clean stale remote-tracking branches
git remote prune origin
```

### Branch naming rules for friends
- NFT work: `feat/arise-nft-*` (e.g., `feat/arise-nft-metadata`)
- Antigravity work: `feat/arise-antigravity-*` (e.g., `feat/arise-antigravity-boots`)
- All feature branches must be created **off `main`** (`f0c670d`), not off old feature branches.
- No direct pushes to `main`; all work goes through PRs.

---

## Contact

Coordinate with Shivam/Pancham/Satyam and friends via feature branches/PRs. No cross-PC writes; all work on `main` via feature branches.
