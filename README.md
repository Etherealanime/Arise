# Arise — Solo Leveling — Fabric 1.21.11 (Java 21)

A **Solo Leveling**-inspired Fabric `1.21.11` mod. Earn power gradually through Jinwoo's System: train, level up, extract shadows from defeated bosses, summon your Shadow Army, and conquer Dungeon Gates (E–S Rank).

---

## Features

- **Shadow Extraction:** Defeat ranked mobs/bosses (Goblin E → Lycan D → Kasaka C → Blood-Red Commander Igris S). A "Shadow Corpse" appears — Sneak + Right-click `system_tablet` (or press **H**) to attempt Shadow Extraction. Success adds the shadow to your army.
- **Shadow Army (Unlimited):** Summon/dismiss any extracted shadow (press **G**). No summon cap. Shadows persist across relogs.
- **Dungeon Gates (E–S Rank):** Craft rank keys and right-click matching gates to enter dungeons. Fight waves, defeat the boss, unlock the exit.
- **System Tablet:** Right-click (not sneaking) to open your Status Window with Level, XP, Mana, Stats, Unspent Points, Daily Quest progress, and Shadow Army roster.
- **Passive Buffs:** Level-gated Speed, Strength, and Resistance from the System.
- **Mana Potion:** Restore system MP (40 per potion).
- **System Backpack:** 27-slot persistent dimensional storage.

---

## Keybinds

| Key | Action |
|-----|--------|
| `T` | Open System Tablet |
| `G` | Summon/Dismiss Shadow |
| `H` | Extract Shadow (look at a Shadow Corpse) |

---

## How to Build & Play

1. Install **Java 21 (JDK)** and **Gradle** (or open this folder in IntelliJ IDEA).
2. Run inside this folder:
   ```powershell
   gradle wrapper    # if gradlew is not present
   ./gradlew build
   ```
3. Copy `build/libs/arise-1.0.0.jar` AND **Fabric API (`0.135.1+1.21.11`)** into `.minecraft/mods/`.
4. Launch Minecraft **`1.21.11`** with **Fabric Loader**!

---

## Project Structure

```
src/main/java/com/allinonemod/
├── AllInOneMod.java              # Mod initializer, registrations
└── sololeveling/
    ├── dungeon/
    │   ├── DungeonGateBlock.java   # E–S Rank gate blocks, key consumption
    │   ├── DungeonManager.java     # Wave spawning, boss lifecycle, cleanup
    │   └── ServerTickHandler.java  # Render-distance culling, dungeon ticking
    ├── entity/
    │   ├── BloodRedIgrisEntity.java  # S-Rank boss template
    │   ├── GoblinEntity.java         # E-Rank mob
    │   ├── IgrisEntity.java          # Summonable shadow guardian (ARISE! pipeline)
    │   ├── KasakaVenomFangEntity.java # C-Rank mini-boss
    │   ├── LycanEntity.java          # D-Rank mob
    │   ├── RankedMobEntity.java      # Abstract base for ranked mobs
    │   └── ShadowCorpseEntity.java   # Extraction marker corpse
    ├── item/
    │   ├── BackpackScreenHandler.java  # 27-slot screen handler
    │   ├── DungeonKeyItem.java       # Ranked dungeon keys
    │   ├── ManaPotionItem.java       # MP restoration item
    │   └── SystemBackpackItem.java   # 27-slot backpack item
    ├── network/
    │   ├── ClientNetwork.java      # Client C2S send helpers
    │   ├── ModPayloads.java        # C2S + S2C payload registry
    │   ├── PacketHandlers.java     # Server-side C2S handlers + S2C sync
    │   └── client/
    │       └── ClientSyncHandler.java  # Client-side S2C receivers
    ├── progression/
    │   └── PlayerProgression.java  # Level, XP, stats, fatigue, mana
    ├── quest/
    │   └── DailyQuestManager.java  # Daily quest tracking
    ├── rank/
    │   └── Rank.java               # E/D/C/B/A/S rank enum
    ├── shadow/
    │   ├── ShadowArmy.java         # Unlimited shadow army management
    │   ├── ShadowEntry.java        # Single shadow entry record
    │   └── PlayerShadowData.java   # Shadow NBT persistence
    └── client/
        ├── keybind/
        │   ├── KeyBindings.java      # T/G/H keybind definitions
        │   └── KeybindInputHandler.java # Client tick listener
        ├── render/
        │   ├── ClientRenderBudget.java   # Soft particle/entity budget
        │   ├── IgrisRenderer.java      # Igris entity renderer
        │   ├── SoloLevelingEntityRenderer.java # Ranked mob renderer
        │   └── PlaceholderModel.java   # No-op placeholder model
        ├── screen/
        │   ├── BackpackScreen.java     # 27-slot backpack GUI
        │   ├── SystemScreen.java       # Status/Daily Quest/Shadow Army tabs
        │   └── SystemScreenHandler.java # Tablet screen handler
        ├── state/
        │   └── ClientProgressionState.java  # Client-side synced state cache
        ├── IgrisRenderState.java   # Igris client render state
        └── SoloLevelingClient.java # Client mod initializer
    └── event/
        └── PlayerDataEvents.java   # ServerPlayerEvents (login/logout/respawn)
```

---

## Embedded Assets

All textures, models, blockstates, loot tables, recipes, tags, and localization are embedded in the mod JAR:

- **Textures:** 9 item, 6 block, 6 entity, 1 GUI (256×256 backpack)
- **Models:** 9 item, 6 block
- **Blockstates:** 6 dungeon gate states
- **Loot Tables:** 4 mob, 6 block
- **Recipes:** mana_potion, system_backpack
- **Tags:** needs_diamond_tool, mineable/pickaxe
- **Lang:** en_us.json

---

## Notes

- **Build environment:** This project requires Gradle and an internet connection to download Fabric API/Minecraft dependency jars. If Gradle is not installed, run `gradle wrapper` first.
- **Textures:** All item, block, entity, and GUI textures are embedded in the mod JAR. No external resource packs required.
- **Dedicated server compatible:** All client-only code (rendering, GUIs, keybinds) is isolated in `com.allinonemod.sololeveling.client.*` and never loads on a dedicated server.
- **3D Assets:** No `.blend`, `.geo.json`, `.animation.json`, or Blockbench rigs are used. All visuals are 2D pixel-art PNGs.
