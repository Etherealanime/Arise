# Parity Map — Bedrock `SoloLeveling_BP` → Arise Fabric 1.21.11

Every Bedrock script in `SoloLeveling_BP/scripts/` (20 files) is mapped to its
Arise Fabric/Rust equivalent. Rust owns all authoritative math; Java is a thin
high-FPS shell that marshals values and renders.

**Source (read-only):** `C:\Users\Satyam Kumar\AllInOne_Bedrock\SoloLeveling_BP/scripts/`  
**Line counts (Bedrock):** main 1289, scenes 700, story_manager 346, dungeon_builder 290,
weapons 263, story_data 255, narrative_data 238, narrative_engine 136, arise_menu 171,
story_v104 156, shadow_legion 149, daily_quest 147, combat_skills 141, camera_director 112,
hunter_stats 99, seoul_skyline 71, second_dungeon 67, jeju_entry 60, perf_watchdog 52,
boss_loot 45.

---

## 1. shadow_legion.js (149 lines) — Shadow Army

| Bedrock element | Arise Fabric equivalent | Rust contract | Notes |
|-----------------|-------------------------|---------------|-------|
| `SHADOW_ENTITY` (soldier/igris/tusk/beru) | `shadow/ShadowArmyService.java` + `rust/src/shadow.rs` | `SHADOW_ENTITY` table | Java entity paths equal `sl:` suffixes; `"sl:" + path` queries Rust directly |
| `DEFAULT_SHADOW_CAP=4`, `UPGRADED_SHADOW_CAP=6` | `PlayerProgress.shadowCap()` / `nativeShadowCap` | `compute_shadow_cap` | 4 base, 6 with cap upgrade |
| `can_summon_shadow(current, hasUpgrade)` | `NativeBridge.canSummonShadow` | `can_summon_shadow` | `max(0,current) < cap` |
| `SHADOW_ALIASES` (tank, iron → soldier) | `resolve_shadow` op | `resolve_shadow_entity` | bare keys only; `sl:tank` is not an alias |
| `BOSS_TO_SHADOW` (16 entries) | `shadow_from_boss` op | `shadow_for_boss` | igris→shadow_igris, beru→shadow_beru, tusk→shadow_tusk, other 13→shadow_soldier |
| `resolveShadowEntity(input, fallback)` | `NativeBridge.evaluateCombat("resolve_shadow", ...)` | `resolve_shadow_entity` | empty→fallback (if dedicated) else soldier; unknown→null |
| `shadow_for_boss(dead_type_id)` | `ShadowArmyService.onBossDefeated` | `shadow_from_boss` | `arise:/sl:` canonicalisation |
| `summonShadow` allowlist guard | `ShadowArmyService.summon` | Rust cap + table | hostile boss IDs refused; cap enforced |
| `sl:shadowCapMax` prop | `PlayerProgress.upgrades()` | `compute_shadow_cap` | NBT-persisted |
| Owner tag `sl_owner_<playerId>` | `ShadowArmyService.ariseBind(uuid, 2400)` | — | NBT-bound shadow roster |
| `nearestOwned(world, owner, radius)` | `ShadowArmyService.nearestOwned` | — | full-height box `getEntitiesByClass` |

---

## 2. boss_loot.js (45 lines) — Boss XP & Loot

| Bedrock element | Arise Fabric equivalent | Rust contract | Notes |
|-----------------|-------------------------|---------------|-------|
| `BOSS_REWARDS[*].xp` (17 bosses) | `NativeBridge.xpForEntity(entityId)` | boss XP table | 17 entries; `sl:` and `arise:` canonicalised |
| statue_of_god 150, kasaka 200, kang_taeshik 180, igris 350 | `BossHooks.onLivingDeath` → `progress.applyXp` | `apply_xp_gain` | per-boss reward |
| baruka 400, baran 500, tusk 380, beru 600 | same | same | |
| architect 520, thomas_andre 600, itarim_avatar 750 | same | same | |
| antares_ender_dragon 1000, cerberus 250, rakan 450 | same | same | |
| sillad 450, goto_ryuji 350, hwang_dongsoo 300 | same | same | |
| Shadow minions excluded from loot | Rust returns 0 for `sl:shadow_*` | `xp_for_entity` | never awards shadow XP |

Golden: `xpForEntity("sl:igris")=350`, `xpForEntity("arise:igris")=350`,
`xpForEntity("sl:not_a_boss")=0`, `xpForEntity("sl:shadow_soldier")=0`.

---

## 3. story_manager.js (346 lines) — Story / `sl:phase_transition`

| Bedrock element | Arise Fabric equivalent | Rust contract | Notes |
|-----------------|-------------------------|---------------|-------|
| `/scriptevent sl:phase_transition <bossTypeId>` | `/arise phase [boss]` → `BossPhaseService.triggerNearby` | `boss_phase` | Java command wraps Rust `boss_phase` |
| Nearby bosses maxDistance 64 | `BossPhaseService.triggerNearby` 64-block search | `boss_phase_math` | filter canonical `sl:<name>` |
| Skips if `sl:phase2 === "true"` | `already_phase2` idempotent | `boss_phase` | phase 2 never transitions again |
| Removes `sl:phase_1`, adds `sl:phase_2` | `ariseSetPhase(2)` + effects | `boss_phase` | DRAGON_BREATH→SOUL particles, beacon deactivate growl |
| Sets `sl:phase2="true"` | `arisePhase=2` field | — | persisted on entity |
| Auto-poll `health/maxHealth < 0.30` **not wired** in Bedrock | `AriseBossEntity.tick` (age%20==0, HP<30%→Rust) | `boss_phase` | Arise implements what Bedrock leaves unwired |
| `sl:phase2` string flag | `phase2?` / `sl:phase2?` payload fields | `bool_or_string_flag` | both accepted |

`boss_phase` rules (Rust-authoritative): strict `<0.30` (exactly 30.0% does **not** transition);
dead boss (health 0) never transitions; already phase 2 is idempotent (`already_phase2=true`,
`should_transition=false`, `new_phase=2`); 4 transition actions
(DRAGON_BREATH + SOUL_FIRE_FLAME + ENTITY_ENDER_DRAGON_GROWL + BLOCK_BEACON_DEACTIVATE).

---

## 4. combat_skills.js (141 lines) — Combat Skills

Bedrock core (mutilate/ruler/domain) + Arise expansions (dagger_rush/shadow_exchange/bloodlust).
Every number comes from Rust `arise.combat.v1` op `skill`; Java only gathers targets and applies
results.

| Skill | Bedrock CD | Bedrock windup | Bedrock radius | Damage formula | XP/hit | Knockback | Dash | Notes |
|-------|-----------|----------------|----------------|----------------|--------|-----------|------|-------|
| mutilate | 80t | 10t | 6 | `min(24, 8+floor(lv*0.4))` | 4 | 0 | 1.1/0.18 | Bedrock parity |
| ruler | 120t | 14t | 8 | `floor(scale*0.6)` | 5 | 1.4*(1-kbr) if >0.15, y 0.35 | — | Bedrock parity |
| domain | 240t | 20t | 10 | — | 0 | — | — | speed+strength 200t amp1, `showParticles:false` |
| dagger_rush | 100t | 8t | 5 | `min(30, 10+floor(lv*0.5))` | 4 | 0.6, y 0.15 | 1.25/0.2 | **Arise expansion** |
| shadow_exchange | 160t | — | 12 | — | 0 | — | — | **Arise expansion** (teleport to nearest owned shadow) |
| bloodlust | 360t | 15t | 9 | `min(36, 12+floor(lv*0.6))` | 6 | — | — | **Arise expansion** (lifesteal 0.15) |

- `checkCooldown`: `readyAt = currentTick + ticks`; message `recharging (${(remaining/20).toFixed(1)}s)`.
- Aliases (Java `SkillService.canonicalSkill`): `ruler's authority`→ruler, `domain of the monarch`→domain,
  `shadow swap`→shadow_exchange, `dagger-rush`→dagger_rush.
- `skill` op result fields: skill, display_name, bedrock_parity, level, ready, cooldown_ticks,
  cooldown_remaining_ticks, cooldown_seconds, windup_ticks, radius, targets, damage_per_target,
  total_damage, xp_per_hit, xp_gain, knockback{base,resistance,strength,threshold,applies,vertical},
  dash{forward,up}, effects[{id,duration_ticks,amplifier,show_particles}], buff_duration_ticks,
  buff_amplifier, lifesteal, telegraph_color, tags.
- Unknown op / invalid payload → `{contract:"arise.combat.v1", op, ok:false, error}` (never throw).

---

## 5. dungeon_builder.js (290 lines) — Dungeon Gates & Waves

| Bedrock element | Arise Fabric equivalent | Rust contract | Notes |
|-----------------|-------------------------|---------------|-------|
| Rank keys E–S | `items/dungeon_key_{e,d,c,b,a,s}.json` + block gates | — | 6 gate blocks, 6 key items |
| Gate right-click → enter dungeon | `DungeonGateBlock` + `data/arise/loot_table/blocks/<gate>.json` | — | key consumed on entry |
| Waves (tier-specified) | `nativeGenerateDungeonLayout(seed, tier, w, d, h)` | `arise.dungeon.v1` | deterministic by seed |
| Boss every 3rd wave | dungeon boss entity (`AriseBossEntity`) | boss XP table | boss defeat → XP + shadow extraction |
| Boss-clear unlocks exit | gate loot table + progress sync | — | S2C `SyncStatePayload` |
| `tier_spec` (min_width/depth/height, rank) | `nativeScoreDungeonLayout` | `arise.dungeon.v1` | quality/score 0–100 |

Tiers: e_rank(E), carthenon(C), redgate(B), demon_castle(A), monarch(S).
Golden: layout deterministic (`generateDungeonLayout(42,"monarch",0,0,0)` identical on repeat);
unknown tier → error JSON `unknown dungeon tier`; malformed JSON → score -1.

---

## 6. story_data.js / narrative_data.js / scenes.js / narrative_engine.js / story_v104.js — Narrative

These drive Bedrock cutscenes, dialogue, and camera. Arise **does not port the narrative engine**
to Fabric (client shell is high-FPS, thin). The Bedrock `main.js` keeps
`import "./narrative_engine.js";` unchanged. Narrative assets (fogs, particles, animations,
animation_controllers) are ported to `assets/arise/{animations,animation_controllers,particles,fogs}`
as reference/resource-pack data only — no Java logic drives them.

---

## 7. weapons.js (263 lines) — Weapons

| Bedrock element | Arise Fabric equivalent | Notes |
|-----------------|-------------------------|-------|
| Kasaka's Venom Fang, Knight Killer, Baruka's Dagger, Demon King's Daggers/Longsword, Kamish's Wrath, Igris' Greatsword, Broken Hunter Dagger | `items/*.json` (23 item definitions) + `models/item/<name>.json` | model type `minecraft:model`, layer0 `arise:items/<name>` |
| Orb of Avarice, Elixir of Life, Mana Potion, System Backpack, POV Toggle, Sprint Tracker Ring, Training Mat, System Tablet, Instant Dungeon Key | same | creative tabs: combat / ingredients / functional_blocks |

---

## 8. daily_quest.js (147 lines) — Daily Quests

Ported as data only (`data/arise/` recipes/loot). No Java quest manager in the thin shell;
quest progress is client-side HUD state if needed later. Not part of the 13 JNI exports.

---

## 9. hunter_stats.js (99 lines), seoul_skyline.js (71), second_dungeon.js (67), jeju_entry.js (60), camera_director.js (112), perf_watchdog.js (52), arise_menu.js (171)

Ported as reference/resource data where applicable (animations, fogs, particles, UI). No
server-side Java logic; these are Bedrock UI/camera concerns outside the Fabric thin-shell
scope. `perf_watchdog` concerns map to Arise's optimization notes (`docs/OPTIMIZATION.md`).

---

## 10. main.js (1289 lines) — Bedrock entrypoint (UNCHANGED)

- Keeps `import "./narrative_engine.js";` (required).
- No `main.json` in `SoloLeveling_BP/scripts/`.
- Single-owner scriptevents; no modifications to `PeakHorizon_*`/`SuperBoats_*`.

---

## Entity ID policy

- Bedrock `sl:` strings are canonical parity ids in Rust tables/outputs.
- `arise:` inputs canonicalised to `sl:` via `canonical_entity_id`.
- Java entity registry paths equal the `sl:` suffixes (`igris`, `shadow_igris`, etc.)
  so `"sl:" + path` queries Rust directly.

---

## Verification

Run `arise-validator.exe all "C:\Users\Satyam Kumar\AllInOne_Bedrock"` → scripts=20, exit 0.
Bedrock-only verification commands (no F3, `/data get`, `/tellraw`, `/functions loot_tables:list`)
are in `HANDOFF_NOTES.md`.
