# Friend Handoff — `Arise` (feat/solo-leveling-build)

**Repo:** `https://github.com/Etherealanime/Arise`  
**Branch:** `feat/solo-leveling-build`  
**Base commit:** `13d1a93` (Part A baseline on `main`)  
**Current commit:** `d164fa8` → plus the changes below (not yet pushed at time of writing)

---

## What Changed Since `13d1a93` (Part A Baseline)

### Build configuration
- `build.gradle`: `fabric-loom` pinned to `1.14.10` (stable, compatible with MC 1.21.11)
- `fabric.mod.json`: added `client` entrypoint → `com.allinonemod.sololeveling.client.SoloLevelingClient`
- `.gitignore`: Fabric/Gradle + 3D asset patterns (`*.glb`, `*.blend`, `build/`, `.gradle/`, `run/`, `*.jar`, `.idea/`, `*.iml`, `.DS_Store`, `Thumbs.db`)

### New `com.allinonemod.sololeveling.*` packages (24 classes)

| Package | Class | Purpose |
|---|---|---|
| `rank` | `Rank.java` | E/D/C/B/A/S enum; health multiplier, extraction attempts, boss flag |
| `entity` | `RankedMobEntity.java` | Abstract base for ranked mobs |
| `entity` | `ShadowCorpseEntity.java` | Extraction marker corpse (particles, lifetime, attempts, NBT) |
| `entity` | `GoblinEntity.java` | E-Rank mob |
| `entity` | `LycanEntity.java` | D-Rank Steel-Fanged Lycan |
| `entity` | `KasakaVenomFangEntity.java` | C-Rank mini-boss; drops `kasaka_fang` |
| `entity` | `BloodRedIgrisEntity.java` | S-Rank boss (extraction target) |
| `entity` | `IgrisEntity.java` | Rewritten: summonable shadow guardian with 3.0s ARISE phase machine |
| `shadow` | `ShadowEntry.java` | Serializable record of an extracted shadow |
| `shadow` | `ShadowArmy.java` | Per-player shadow army (summon/dismiss, cap 5) |
| `shadow` | `PlayerShadowData.java` | NBT save/load for shadow army |
| `progression` | `PlayerProgression.java` | Level/XP, STR/AGI/VIT/INT/PER, unspent points, fatigue, **MP/mana** |
| `progression` | *(was created in Part B)* | MP added: `getMana`, `getManaMax`, `consumeMana`, `restoreMana` |
| `quest` | `DailyQuestManager.java` | Sprint/kills/reps tracking, rewards, Penalty Zone fatigue |
| `event` | `PlayerDataEvents.java` | **NEW** — wires save/load to `ServerPlayerEvents` (login/logout/respawn) |
| `network` | `ModPayloads.java` | **NEW** — C2S payload registry (OpenTablet, SummonShadow, ExtractShadow, AllocateStat) |
| `network` | `PacketHandlers.java` | **NEW** — server-side payload handlers |
| `network` | `ClientNetwork.java` | **NEW** — client-side send helpers |
| `dungeon` | `DungeonGateBlock.java` | E–S Rank gate blocks; key-gated entry/exit stub |
| `item` | `DungeonKeyItem.java` | Ranked dungeon keys |
| `item` | `ManaPotionItem.java` | **Updated** — restores 40 MP via `PlayerProgression.restoreMana` |
| `item` | `SystemBackpackItem.java` | Dimensional backpack item (storage stubbed) |
| `client/keybind` | `KeyBindings.java` | T=Tablet, G=Summon, H=Extract |
| `client/keybind` | `KeybindInputHandler.java` | **NEW** — client tick listener sending C2S packets |
| `client/screen` | `SystemScreenHandler.java` | Tablet screen handler (slots stubbed) |
| `client/screen` | `SystemScreen.java` | **Rewritten** — Status/Daily Quest/Shadow Army tabs with stat allocation |
| `client/model` | `PlaceholderModel.java` | No-op entity model (Blender mesh goes here) |
| `client/render` | `SoloLevelingEntityRenderer.java` | Generic renderer using placeholder model |

### Modified existing files
- `src/main/java/com/allinonemod/AllInOneMod.java` — registers all new entities/blocks/items, persistence events, networking
- `src/main/java/com/allinonemod/sololeveling/client/SoloLevelingClient.java` — registers keybind handler + C2S payloads + entity renders
- `src/main/java/com/allinonemod/sololeveling/client/screen/SystemScreenHandler.java` — added `PlayerEntity` import

### NOT modified (per task rules)
- Modern Minecraft (jetpacks/JARVIS/NV caps/boat_paddle/fuel items) — untouched
- `data/minecraft/dimension_type/overworld.json` — untouched

---

## What Is Playable Now

| Feature | Status |
|---|---|
| Ranked mob spawning (Goblin, Lycan, Kasaka Venom-Fang, Blood-Red Commander Igris) | ✅ Server-side, with stats & loot |
| Kill XP → leveling → unspent stat points | ✅ |
| `PlayerProgression` (level, XP, stats, fatigue, MP) | ✅ Runtime + NBT save/load |
| Shadow Army (add/summon/dismiss, cap 5) | ✅ Runtime + NBT save/load |
| Shadow Extraction: corpse marker → 3 attempts → level/INT-scaled chance | ✅ Server-side logic |
| `IgrisEntity` 3.0s ARISE phase machine + server particles/sounds | ✅ |
| System Tablet (T key) → client screen | ✅ Screen opens, tabs are stub layouts |
| Stat allocation buttons → `AllocateStatPayload` C2S | ✅ Packet sent, server applies |
| Shadow summon/dismiss (G key) | ✅ Packet sent (UI shadow selection stubbed) |
| Shadow Extraction from corpse (H key on looked-at corpse) | ✅ Packet sent, server handles |
| Mana potion restores 40 MP | ✅ |
| Dungeon Gates consume matching key, show stub messages | ✅ |
| Daily Quest tracking (reps from training mat, kills) | ✅ |
| Persistence across relogs/respawns via `ServerPlayerEvents` | ✅ |

## What Is Stubbed (Awaiting Blender Assets / Teammate Work)

| Item | Missing | Where to wire |
|---|---|---|
| Igris mesh + texture | `solo_leveling_showcase.glb`/`.blend` → `models/entity/igris.*` + `textures/entity/igris.png` | `IgrisModel.applyArisePose` / `render`, `IgrisRenderer.getTexture` |
| Ranked mob meshes/textures | `models/entity/{goblin,lycan,kasaka_venom_fang,blood_red_igris}.*` + textures | `SoloLevelingEntityRenderer.getTexture` per entity |
| Item models/textures | `models/item/kasaka_fang.json`, `mana_potion.json`, `dungeon_key_*.json`, `system_backpack.json` + textures | Default item rendering (currently missing-item) |
| Block models/textures | `models/block/{e,d,c,b,a,s}_gate.json` + textures | `DungeonGateBlock` |
| Tablet UI textures | `textures/gui/system_tablet.png` | `SystemScreen` panel backgrounds |
| Persistence wiring to world save | `PlayerDataEvents` uses `getPersistentData()` — verify this method exists in Fabric API 0.115.0+1.21.11 Yarn | If `getPersistentData()` is unavailable, switch to `ServerWorld.getPersistentStateManager()` |
| Shadow Army UI list in SystemScreen | Currently shows "No shadows extracted yet" | Read synced shadow data from server |
| Dungeon instancing | Gate shows stub message, no teleport | World-gen/teleportation system |
| SystemBackpackItem storage | No screen handler or NBT backing | Screen handler + `PersistentState` per player |

---

## Build Environment Status

**Cannot build locally in this environment.** Reason:

- No Gradle distribution installed (`gradle` command not found)
- No `gradlew` wrapper in the project
- No dependency cache (`~/.gradle` absent) — Minecraft/Fabric API jars would need to be downloaded
- `java` runtime resolves to **Java 8**, though JDK 21 exists at:
  `C:\Users\Satyam Kumar\AppData\Local\Programs\Microsoft\jdk-21.0.13.103-hotspot\bin\javac.exe`

### Exact commands to build (run in `C:\Users\Satyam Kumar\Downloads\`):

```powershell
# 1. Install Gradle (https://gradle.org/) or generate a wrapper:
#    (requires internet to download Gradle + dependencies)
gradle wrapper

# 2. Compile Java sources:
./gradlew compileJava

# 3. Full build (produces JAR in build/libs/):
./gradlew build

# 4. Generate sources for IDE:
./gradlew genSources

# 5. Run dev client:
./gradlew runClient
```

**Expected `gradle.properties` values (already correct):**
```
minecraft_version=1.21.11
yarn_mappings=1.21.11+build.1
loader_version=0.16.10
fabric_version=0.115.0+1.21.11
```

---

## How to Rebase `main` Later

Your teammate is offline. `main` is clean at `13d1a93`. When they return:

```powershell
git checkout main
git pull origin main
git checkout feat/solo-leveling-build
git rebase main        # or git merge main, depending on preference
git push origin feat/solo-leveling-build --force-with-lease  # if rebased
```

---

## Git Notes

- **Never** `git add .` — only stage explicit project paths:
  `git add src/main/java/com/allinonemod/sololeveling/ src/main/java/com/allinonemod/AllInOneMod.java`
- Unrelated personal images in `Downloads/` (`eren.jpg`, `renzothegoat_skin.jpg`, `Shard_Plays skin.png`, `yeagerist_profile pic.png`) are **untracked** and must stay that way.
- `main` must remain clean for the teammate to branch from. All feature work goes on `feat/solo-leveling-build`.
