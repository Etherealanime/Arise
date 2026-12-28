# Optimization Notes — Arise Fabric 1.21.11 (8 GB RAM laptop target)

## Design principle

Rust owns all authoritative math; Java is a thin high-FPS shell. The goal is **zero per-frame
allocation churn** on the server/render thread and **bounded, deterministic** native calls.

---

## Java side (thin shell)

### No heavy math/JSON loops on server/render thread
- All cooldown/damage/XP/aggro/dungeon math is computed in Rust via JNI. Java only marshals
  small JSON payloads (<1 KB) and caches parsed results in state objects (`PlayerProgress`,
  `ClientState`).
- `NativeBridge` wrappers tolerate a missing/mismatched library: `isLoaded()` false,
  neutral fallbacks, `arise.jni.v1` error JSON — never throw.

### Cached handles, batched updates
- `PlayerProgress` caches level/xp/upgrades/mana/cooldowns in NBT; re-read only on change.
- `ShadowArmyService` fan-out spawns once per summon; roster updated incrementally.
- `AriseSync.sync(player)` pushes one `SyncStatePayload` per state change (join, respawn,
  skill, summon, boss death, command) — no per-tick global broadcast.
- `ClientState` holds volatile synced fields; cooldown counters tick down locally (one int
  decrement per skill per client tick) between syncs.

### HUD rendering (allocates nothing but draw strings)
- `AriseHud.render` reads cached `ClientState` fields only; no JNI, no JSON parsing.
- Panel/divider drawn once; cooldown legend as 2 text lines (6 skills, 3 per line).
- Degraded warning when `arise_core` offline.

### Entity rendering
- One `AriseHumanoidRenderer` per entity type reuses the vanilla 64×64 biped model layer
  (`arise_humanoid`); texture is a field read (`textures/entity/<path>.png`).
- No custom geometry/BBlockbench rigs; 2D pixel-art PNGs only.

### Mixins (cheap, single-injection)
- `LivingEntityMixin`: `onDeath` HEAD → `BossHooks.onLivingDeath` (idempotent via
  `ariseDeathHandled`).
- `MobEntityMixin`: `setTarget` HEAD → cancel when shadow targets a player (one instanceof).

---

## Rust side (authoritative math)

### Deterministic / bounded math
- All loops bounded: `apply_xp` levels up at most `MAX_TRACKED_LEVEL` times; dungeon room
  placement bounded by `MAX_DIMENSION`/`MAX_HEIGHT`; aggro/damage clamped to finite non-negative.
- Input sanitization: NaN/±inf → 0.0; negative → 0.0; level clamps to `1..=MAX_TRACKED_LEVEL`;
  xp/amount clamps to `0..=1e9`.
- `catch_unwind` around every JNI export — a Rust panic never crashes Java.

### Zero-copy / minimal marshaling
- Pre-allocated buffers; small JSON results; deterministic PRNG (SplitMix64) for dungeon layouts.
- `nativeEvaluateCombat` parses payload once per op; returns structured JSON (never throws).

### Memory / latency (8 GB RAM laptops)
- Native library ~1–2 MB; loaded once at mod init (or lazily on first gameplay call).
- JNI call latency: sub-millisecond for small JSON payloads on a laptop CPU.
- No per-tick JNI: combat/skill/XP calls happen only on player action; boss phase check
  runs once per second (`age % 20 == 0`) per boss.
- HUD tick is pure Java (int decrements), no allocation.
- Total mod footprint well under 50 MB RAM; safe on 8 GB laptops alongside Minecraft + Fabric.

---

## What is intentionally NOT optimized (thin shell scope)
- Narrative/cutscene engine (Bedrock-only; Arise ports data as reference only).
- Custom 3D models/animations (2D pixel art + vanilla biped layer only).
- Per-frame particle systems (HUD/spawn particles only on skill/boss events).
