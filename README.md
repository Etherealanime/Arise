# Arise — Solo Leveling — Fabric 1.21.11 (Java 21)

A **Solo Leveling**-inspired Fabric `1.21.11` mod. Earn power gradually through Jinwoo's System: train, level up, extract shadows from defeated bosses, summon your Shadow Army, and conquer Dungeon Gates (E–S Rank).

## Features

- **Shadow Extraction:** Defeat ranked mobs/bosses (Goblin E → Lycan D → Kasaka C → Blood-Red Commander Igris S). A "Shadow Corpse" appears — Sneak + Right-click `system_tablet` (or press **H**) to attempt Shadow Extraction. Success adds the shadow to your army.
- **Shadow Army (Unlimited):** Summon/dismiss any extracted shadow (press **G**). No summon cap. Shadows persist across relogs.
- **Dungeon Gates (E–S Rank):** Craft rank keys and right-click matching gates to enter dungeons. Fight waves, defeat the boss, unlock the exit.
- **System Tablet:** Right-click (not sneaking) to open your Status Window with Level, XP, Mana, Stats, Unspent Points, Daily Quest progress, and Shadow Army roster.
- **Passive Buffs:** Level-gated Speed, Strength, and Resistance from the System.
- **Mana Potion:** Restore system MP (40 per potion).
- **System Backpack:** 27-slot persistent dimensional storage.

## Keybinds

| Key | Action |
|-----|--------|
| `T` | Open System Tablet |
| `G` | Summon/Dismiss Shadow |
| `H` | Extract Shadow (look at a Shadow Corpse) |

## How to Build & Play

1. Install **Java 21 (JDK)** and **Gradle** (or open this folder in IntelliJ IDEA).
2. Run inside this folder:
   ```bash
   gradle build
   ```
3. Copy `build/libs/arise-1.0.0.jar` AND **Fabric API (`1.21.11`)** into `.minecraft/mods/`.
4. Launch Minecraft **`1.21.11`** with **Fabric Loader**!

## Notes

- **Build environment:** This project requires Gradle and an internet connection to download Fabric API/Minecraft dependency jars. If Gradle is not installed, run `gradle wrapper` first.
- **Textures:** All item, block, entity, and GUI textures are embedded in the mod JAR. No external resource packs required.
- **Dedicated server compatible:** All client-only code (rendering, GUIs, keybinds) is isolated in `com.allinonemod.sololeveling.client.*` and never loads on a dedicated server.
