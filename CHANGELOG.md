# Changelog — Arise (Solo Leveling)

All notable changes to the Arise mod are documented in this file.

## [v1.0.0] — 2026-12-21

### Initial Release (Arise-Only Repo)

This is the first public release of **Arise**, a Solo Leveling–inspired Fabric mod for Minecraft 1.21.11 (Java 21). All content from "Modern Minecraft" and "Peak Horizon" has been removed; the repo contains Arise-only features.

### Features

- **Shadow Extraction:** Defeat ranked mobs/bosses (Goblin E → Lycan D → Kasaka C → Blood-Red Commander Igris S). A "Shadow Corpse" appears — Sneak + Right-click `system_tablet` (or press **H**) to attempt Shadow Extraction. Success adds the shadow to your army.
- **Shadow Army (Unlimited):** Summon/dismiss any extracted shadow (press **G**). No summon cap. Shadows persist across relogs via NBT.
- **Dungeon Gates (E–S Rank):** Craft rank keys and right-click matching gates to enter dungeons. Fight waves, defeat the boss, unlock the exit. Full wave/boss/cleanup lifecycle server-side.
- **System Tablet:** Right-click (not sneaking) to open your Status Window with Level, XP, Mana, Stats, Unspent Points, Daily Quest progress, and Shadow Army roster (key **T**).
- **Passive Buffs:** Level-gated Speed, Strength, and Resistance from the System.
- **Mana Potion:** Restore system MP (40 per potion).
- **System Backpack:** 27-slot persistent dimensional storage.

### Keybinds

| Key | Action |
|-----|--------|
| `T` | Open System Tablet |
| `G` | Summon/Dismiss Shadow |
| `H` | Extract Shadow (look at a Shadow Corpse) |

### Entities (Ranked Mobs)

| Entity | Rank | Texture | Notes |
|--------|------|---------|-------|
| Goblin | E | `goblin.png` (64×64) | Common mob |
| Steel-Fanged Lycan | D | `lycan.png` (64×64) | Mid mob |
| Kasaka the Venom-Fanged | C | `kasaka_venom_fang.png` (64×64) | Mini-boss; drops Kasaka's Venom Fang |
| Blood-Red Commander Igris | S | `blood_red_igris.png` (64×64) | Dungeon boss |
| Shadow Corpse | — | `shadow_corpse.png` (64×64) | Extraction marker |

### Items

| Item | Texture | Notes |
|------|---------|-------|
| Kasaka's Venom Fang | `kasaka_fang.png` (16×16) | Dropped by Kasaka the Venom-Fanged |
| Mana Potion | `mana_potion.png` (16×16) | Restores 40 MP |
| System Backpack | `system_backpack.png` (16×16) | 27-slot dimensional storage |
| Dungeon Keys (E–S) | `dungeon_key_*.png` (16×16) | One per gate rank |
| Sprint Tracker Ring | — | Speed II (10s) |
| Training Mat | — | Training reps / XP |
| System Tablet | — | Opens status window |

### Dungeon Gates (Blocks)

| Gate | Texture | Rank |
|------|---------|------|
| E-Rank Gate | `e_gate.png` (16×16) | E |
| D-Rank Gate | `d_gate.png` (16×16) | D |
| C-Rank Gate | `c_gate.png` (16×16) | C |
| B-Rank Gate | `b_gate.png` (16×16) | B |
| A-Rank Gate | `a_gate.png` (16×16) | A |
| S-Rank Gate | `s_gate.png` (16×16) | S |

### Technical

- **Fabric 1.21.11** (Yarn mappings `1.21.11+build.1`)
- **Fabric API `0.135.1+1.21.11`**
- **Java 21**
- **Fabric Loader `>=0.16.0`**
- Render-distance AI culling (entities pause AI outside render distance)
- Unlimited Shadow Army with paged S2C sync
- `ClientRenderBudget` soft particle/entity budget
- Dungeon gate wave/boss/cleanup lifecycle
- Server-authoritative shadow summoning/despawning
- Dedicated-server safe (client-only code isolated in `client.*`)

### Removed from Previous Versions

- Modern Minecraft content (jetpacks, NV caps, Iron Man, boat_paddle, etc.)
- Peak Horizon content (overworld.json dimension override, etc.)

### Build Artifact

- **JAR:** `build/libs/arise-1.0.0.jar`
- **Required dependency:** Fabric API `0.135.1+1.21.11` (for Minecraft 1.21.11)
