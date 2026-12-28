# Contract Spec — `arise_core` JNI exports (arise.combat.v1, arise.xp.v1, arise.dungeon.v1, arise.validator.v1, arise.jni.v1)

The Rust cdylib `arise_core` exposes exactly **13 JNI exports**. Every boundary is wrapped in
`std::panic::catch_unwind` on the Rust side; Java wrappers never throw and degrade gracefully.

**Source:** `rust/src/jni_bridge.rs` (exports) + `rust/src/{shadow,xp,dungeon,combat,validator}.rs` (math).  
**Tests:** `cargo test --offline` → 51 passed, 0 failed.

---

## Export index

| # | Export | Signature (JNI) | Contract | Owned by |
|---|--------|-----------------|----------|----------|
| 1 | `nativeContractVersion` | `()String` | `arise.jni.v1` | Rust |
| 2 | `nativeGenerateDungeonLayout` | `(long,String,int,int,int)String` | `arise.dungeon.v1` | Rust |
| 3 | `nativeScoreDungeonLayout` | `(String)int` | `arise.dungeon.v1` | Rust |
| 4 | `nativeShadowCap` | `(int)int` | shadow caps | Rust |
| 5 | `nativeCanSummonShadow` | `(int,int)boolean` | shadow caps | Rust |
| 6 | `nativeShadowAggro` | `(double,double,int,double)double` | aggro table | Rust |
| 7 | `nativeShadowDamageMultiplier` | `(int)double` | aggro table | Rust |
| 8 | `nativeXpThreshold` | `(int)int` | `arise.xp.v1` | Rust |
| 9 | `nativeXpForEntity` | `(String)int` | boss XP (17 entries) | Rust |
| 10 | `nativeApplyXpGain` | `(int,int,int)String` | `arise.xp.v1` | Rust |
| 11 | `nativeAuditText` | `(String kind,String content)String` | `arise.validator.v1` | Rust |
| 12 | `nativePngMeta` | `(byte[])String` | PNG audit | Rust |
| 13 | `nativeEvaluateCombat` | `(String op,String payloadJson)String` | `arise.combat.v1` | Rust |

Java side: `com.arise.mod.nativebridge.NativeBridge` (13 `native` methods + typed wrappers),
`NativeJson` (pure-JDK reader), `NativeBridgeSmokeTest` (196 loaded + 30 degraded checks).

---

## Contract `arise.jni.v1` — native status

Returned by every export when the library is unavailable or a call fails:

```json
{"contract":"arise.jni.v1","kind":"<kind>","ok":false,"error":"<message>"}
```

Degraded-mode fallbacks (never claim capability):
- `shadowCap` → 0; `canSummonShadow` → false; `shadowAggro` → 0.0; `shadowDamageMultiplier` → 1.0
- `xpThreshold` → 0; `xpForEntity` → 0; `scoreDungeonLayout` → -1
- JSON exports → `arise.jni.v1` error object with `"error"` containing "degraded mode"

---

## Contract `arise.dungeon.v1` — dungeon layout

### `nativeGenerateDungeonLayout(seed, tier, width, depth, height)`

```json
{
  "contract": "arise.dungeon.v1",
  "seed": 42,
  "tier": "monarch",
  "rank": "S",
  "quality": 73,
  "bounds": [w, h, d],
  "rooms": [{"x","y","z","width","height","depth","kind"}],
  "waves": [{"wave","enemies","boss","xp"}],
  "tier_math": {"total_enemies", "total_wave_xp", "rank", "tier"},
  "error": null
}
```

Tiers: `e_rank`(E), `carthenon`(C), `redgate`(B), `demon_castle`(A), `monarch`(S).
- Deterministic by seed (SplitMix64).
- Unknown tier → `{contract:"arise.dungeon.v1","error":"unknown dungeon tier '...'"}`.
- Dimensions clamped to `min_..MAX_DIMENSION/MAX_HEIGHT`.

### `nativeScoreDungeonLayout(layoutJson)`

Returns connectivity/room-heuristic score 0–100; `-1` on malformed/unknown input.

---

## Contract `arise.xp.v1` — XP / leveling

### `nativeXpThreshold(level)`

`max(1, level) * 150`. Level 0 clamps to 1.

### `nativeXpForEntity(entityId)`

Boss XP from `boss_loot.js` (17 entries). `sl:` and `arise:` canonicalised.
Unknown entity / shadow minion → 0.

### `nativeApplyXpGain(level, xp, amount)`

```json
{
  "contract": "arise.xp.v1",
  "level": 2,
  "xp": 200,
  "amount_applied": 250,
  "levels_gained": 1,
  "threshold": 300,
  "remaining_to_next": 100,
  "total_xp": 350
}
```

Golden: `applyXpGain(1,100,250)` → level 2, xp 200, levels_gained 1, threshold 300,
remaining_to_next 100, total_xp 350. `total_xp_for_level(2)=150`, `(3)=450`.
Sanitizes negative/absurd inputs (clamps; never panics/overflows).

---

## Contract `arise.combat.v1` — combat evaluation

`nativeEvaluateCombat(op, payloadJson)`. Unknown ops / invalid payloads return:

```json
{"contract":"arise.combat.v1","op":"<op>","ok":false,"error":"<message>"}
```

Success adds `contract`, `op`, `ok:true`.

### Op `boss_phase`

Payload: `{boss, health, max_health, phase?, phase2?/sl:phase2?}`

Result fields: `boss, health, max_health, hp_ratio, threshold, is_alive, below_threshold,
phase2_flag, already_phase2, current_phase, new_phase, should_transition, actions`.

Rules:
- Strict `<0.30` — exactly 30.0% does **not** transition.
- Dead boss (health ≤ 0) never transitions (`is_alive=false`, `should_transition=false`).
- Already phase 2 → idempotent (`already_phase2=true`, `should_transition=false`, `new_phase=2`).
- `arise:` boss ids canonicalised to `sl:`.
- 4 transition actions (DRAGON_BREATH + SOUL_FIRE_FLAME + ENTITY_ENDER_DRAGON_GROWL +
  BLOCK_BEACON_DEACTIVATE).

Golden: health 31/100 → `should_transition=false`; health 30/100 → `below_threshold=false`,
`should_transition=false`; health 29.9/100 → `should_transition=true`, `new_phase=2`;
health 0 → never transitions; phase 2 → idempotent.

### Op `skill`

Payload: `{skill, level?, cooldown_remaining_ticks?, targets?, knockback_resistance?}`

Result fields: `skill, display_name, bedrock_parity, level, ready, cooldown_ticks,
cooldown_remaining_ticks, cooldown_seconds, windup_ticks, radius, targets, damage_per_target,
total_damage, xp_per_hit, xp_gain, knockback{base,resistance,strength,threshold,applies,vertical},
dash{forward,up}, effects[{id,duration_ticks,amplifier,show_particles}], buff_duration_ticks,
buff_amplifier, lifesteal, telegraph_color, tags`.

Skills (6): mutilate, ruler, domain, dagger_rush, shadow_exchange, bloodlust.
Aliases via `resolve_skill_key`: `ruler's authority`→ruler, `domain of the monarch`→domain,
`shadow swap`→shadow_exchange.

Golden (lv10, 0 remaining, 2 targets):
- mutilate: CD 80, windup 10, radius 6, dmg 12/target, total 24, XP 8, dash 1.1/0.18, bedrock_parity true
- ruler: CD 120, windup 14, radius 8, dmg 7, XP 5, knockback strength 1.4, vertical 0.35, bedrock_parity true
- domain: CD 240, windup 20, radius 10, dmg 0, XP 0, buff 200t amp 1, effects speed+strength, show_particles false
- dagger_rush: CD 100, windup 8, radius 5, dmg 15, XP 4, knockback 0.6/0.15, dash 1.25/0.2, bedrock_parity false
- shadow_exchange: CD 160, radius 12, utility, dmg 0
- bloodlust: CD 360, windup 15, radius 9, dmg 18/target, total 36, XP 12, lifesteal 0.15

On cooldown: `ready=false`, `total_damage=0`, `xp_gain=0`, `cooldown_seconds=remaining/20`.

### Op `shadow_from_boss`

Payload: `{entity}`. Result: `{entity (canonical), shadow, mapped}`.

16-entry `BOSS_TO_SHADOW`: igris→shadow_igris, beru→shadow_beru, tusk→shadow_tusk,
other 13 bosses→shadow_soldier. `arise:`/`sl:` canonicalised. Unknown → `shadow_soldier`,
`mapped=false`.

### Op `resolve_shadow`

Payload: `{input?, fallback?}`. Result: `{input, shadow, valid}`.

- Empty input → fallback if dedicated shadow, else `sl:shadow_soldier`; `valid=false`.
- Bare aliases `tank`/`iron` → `sl:shadow_soldier`.
- `sl:tank` (namespaced) is **not** a Bedrock alias → null, `valid=false`.
- Unknown input → null, `valid=false`.

### Op `aggro`

Payload: `{role?, base_aggro?, distance?, shadow_count?, commander_bonus?}`.
Result: `{role, weight, shadow_entity, aggro, aggro_raw}`.

AGGRO_TABLE: soldier 1.0 / igris 1.35 / tusk 1.15 / beru 1.50.
Golden: `aggro(20,8,4,0.25)=16.694`; `aggro(-50,-5,99,99)=2.0`; `aggro(20,0,100,0)=34.4`.
`aggro` op matches `shadowAggro` formula.

---

## Contract `arise.validator.v1` — off-game audits

`nativeAuditText(kind, content)`. Kinds: `manifest`, `lang`, `fabric_manifest`, `pack_mcmeta`,
`lang_json`, `json`. Returns `{contract:"arise.validator.v1", kind, ok, errors, warnings, details}`.

- BOM rejected (bedrock manifest/lang).
- `fabric_manifest`: id must be `arise`, schemaVersion 1, version present.
- `pack_mcmeta`: 1.21.11 formats `min_format:75, max_format:94` (legacy shape accepted).
- `lang_json`: keys like `pack.name`, `pack.description`, `item.arise.*`; clean UTF-8.
- `png` audit via `nativePngMeta`: signature `OggS`/PNG, dimensions, sub-1 KB flag.

---

## Zero-copy / minimal marshaling

- JSON payloads are small (<1 KB); parsed once per call, results cached by callers.
- Java caches parsed skill/dungeon/xp results in state objects; no per-frame JSON loops.
- Pre-allocated buffers on Rust side; deterministic/bounded math (no unbounded loops, clamped inputs).
- Memory/latency notes for 8 GB RAM laptops: see `docs/OPTIMIZATION.md`.
