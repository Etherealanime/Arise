# All-in-One Mod — Fabric 1.21.11 (Java 21)

Combines **all 3 projects into one single Fabric `1.21.11` mod**:

1. **Solo Leveling:** `kasaka_fang`, `training_mat`, `sprint_tracker_ring`, `system_tablet` (Status Window + Sneak to **ARISE! Shadow Commander Igris**), `[SYSTEM]` Leveling HUD & passive buffs, **Shadow Extraction** (defeat ranked bosses to extract shadows into your army), **Dungeon Gates** (E–S Rank), **Mana Potions**, **System Backpack** (27-slot persistent storage).
2. **Modern Minecraft:** Tiered Jetpacks (`copper` → `iron` → `gold` → `netherite` → `star` **Mach Unit** with `km/h | M | ALT | OVERDRIVE` HUD + cloud/end-rod vapor cone + smooth glide landing), Fuel items (`Blaze Powder`, `Magma Block`, `Nether Star`), Tiered Night Vision Caps, Iron Man Leggings & Boots + `[JARVIS]` HUD, and `boat_paddle`.
3. **Peak Horizon:** Embedded `data/minecraft/dimension_type/overworld.json` raising Overworld build height all the way to **`Y = 960`** (`min_y: -64, height: 1024`) — **no separate datapack required!**

## Solo Leveling — Gameplay Loop

1. **Train:** Right-click `training_mat` to gain reps and XP. Right-click `sprint_tracker_ring` for Speed II.
2. **Level Up:** Kill mobs to gain XP. Every 100 XP = 1 Level + 3 unspent stat points (STR/AGI/VIT/INT/PER).
3. **Extract Shadows:** Defeat ranked mobs/bosses (Goblin E → Lycan D → Kasaka C → Blood-Red Commander Igris S). A "Shadow Corpse" appears — Sneak + Right-click `system_tablet` (or press **H**) to attempt Shadow Extraction. Success adds the shadow to your army.
4. **Summon Shadows:** Press **G** to summon/dismiss any extracted shadow (no summon cap). Shadows persist across relogs.
5. **Dungeon Gates:** Craft rank keys and right-click matching gates to enter dungeons. Fight waves, defeat the boss, unlock the exit.
6. **System Tablet:** Right-click (not sneaking) to open your Status Window with Level, XP, Mana, Stats, Unspent Points, Daily Quest progress, and Shadow Army roster.

## How to Build & Play

1. Install **Java 21 (JDK)** and **Gradle** (or open this folder in IntelliJ IDEA).
2. Run inside this folder:
   ```bash
   gradle build
   ```
3. Copy `build/libs/all-in-one-fabric-1.21.11-1.0.0.jar` AND **Fabric API (`1.21.11`)** into `.minecraft/mods/`.
4. Launch Minecraft **`1.21.11`** with **Fabric Loader**!

## Keybinds

| Key | Action |
|-----|--------|
| `T` | Open System Tablet |
| `G` | Summon/Dismiss Shadow |
| `H` | Extract Shadow (look at a Shadow Corpse) |

## Notes

- **Build environment:** This project requires Gradle and an internet connection to download Fabric API/Minecraft dependency jars. If Gradle is not installed, run `gradle wrapper` first.
- **Textures:** All item, block, entity, and GUI textures are embedded in the mod JAR. No external resource packs required.
- **Dedicated server compatible:** All client-only code (rendering, GUIs, keybinds) is isolated in `com.allinonemod.sololeveling.client.*` and never loads on a dedicated server.
