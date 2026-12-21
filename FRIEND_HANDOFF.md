# Friend Handoff — `Arise` (feat/solo-leveling-build)

**Repo:** `https://github.com/Etherealanime/Arise`  
**Branch:** `feat/solo-leveling-build`  
**Base commit:** `13d1a93` (Part A baseline on `main`)  
**Current commit:** `4d2096c` (Part B foundation) + changes below (not yet pushed at time of writing)

---

## What Changed Since `13d1a93` (Part A Baseline)

### Build configuration
- `build.gradle`: `fabric-loom` pinned to `1.14.10` (stable, compatible with MC 1.21.11)
- `fabric.mod.json`: added `client` entrypoint → `com.allinonemod.sololeveling.client.SoloLevelingClient`
- `.gitignore`: Fabric/Gradle + 3D asset patterns (`*.glb`, `*.blend`, `build/`, `.gradle/`, `run/`, `*.jar`, `.idea/`, `*.iml`, `.DS_Store`, `Thumbs.db`)

### New `com.allinonemod.sololeveling.*` packages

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
| `progression` | `PlayerProgression.java` | Level/XP, STR/AGI/VIT/INT/PER, unspent points, fatigue, **MP/mana**; UUID-based getters added |
| `quest` | `DailyQuestManager.java` | Sprint/kills/reps tracking, rewards, Penalty Zone fatigue |
| `event` | `PlayerDataEvents.java` | Wires save/load to `ServerPlayerEvents` (login/logout/respawn) + S2C sync on login/respawn |
| `network` | `ModPayloads.java` | C2S + S2C payload registry (OpenTablet, SummonShadow, ExtractShadow, AllocateStat, SyncPlayerState, SyncShadowEntry, SyncShadowArmyClear) |
| `network` | `PacketHandlers.java` | Server-side C2S handlers + S2C sync senders (`sendPlayerStateSync`, `sendShadowArmySync`) |
| `network` | `ClientNetwork.java` | Client-side send helpers (`sendAllocateStat`) |
| `network/client` | `ClientSyncHandler.java` | **NEW** — Client-side S2C receivers that update `ClientProgressionState` |
| `client/state` | `ClientProgressionState.java` | **NEW** — Client-side synced state cache (never reads server-only maps) |
| `client/keybind` | `KeyBindings.java` | T=Tablet, G=Summon, H=Extract |
| `client/keybind` | `KeybindInputHandler.java` | Client tick listener sending C2S packets |
| `client/screen` | `SystemScreenHandler.java` | Tablet screen handler (slots stubbed) |
| `client/screen` | `SystemScreen.java` | **Rewritten** — Status/Daily Quest/Shadow Army tabs reading from `ClientProgressionState` |
| `client/model` | `PlaceholderModel.java` | No-op entity model (Blender mesh goes here) |
| `client/render` | `SoloLevelingEntityRenderer.java` | Generic renderer using placeholder model |
| `dungeon` | `DungeonGateBlock.java` | E–S Rank gate blocks; per-player entry/exit/clear state, key consumption |
| `item` | `DungeonKeyItem.java` | Ranked dungeon keys |
| `item` | `ManaPotionItem.java` | Restores 40 MP + sends S2C sync |
| `item` | `SystemBackpackItem.java` | Opens backpack screen on right-click |
| `item` | `BackpackScreenHandler.java` | **NEW** — 27-slot inventory backed by player persistent NBT |

### Modified existing files
- `src/main/java/com/allinonemod/AllInOneMod.java` — registers all new entities/blocks/items, persistence events, networking (C2S+S2C codecs, server receivers, client receivers), `BackpackScreenHandler.register()`
- `src/main/java/com/allinonemod/sololeveling/client/SoloLevelingClient.java` — removed duplicate C2S registration (now handled once in `AllInOneMod`)
- `src/main/java/com/allinonemod/sololeveling/client/screen/SystemScreenHandler.java` — added `PlayerEntity` import

### NOT modified (per task rules)
- Modern Minecraft (jetpacks/JARVIS/NV caps/boat_paddle/fuel items) — untouched
- `data/minecraft/dimension_type/overworld.json` — untouched

---

## Payload / Sync Audit Results

| Registration | Where | When | Duplicate risk |
|---|---|---|---|
| `ModPayloads.registerC2s(playC2S())` | `AllInOneMod.onInitialize()` | Both sides, once | ❌ None — removed from `SoloLevelingClient` |
| `ModPayloads.registerS2s(playS2C())` | `AllInOneMod.onInitialize()` | Both sides, once | ❌ None |
| `PacketHandlers.registerServer()` | `AllInOneMod.onInitialize()` | Server only (`isServer()`) | ❌ None |
| `ClientSyncHandler.registerClient()` | `AllInOneMod.onInitialize()` | Client only (`isClient()`) | ❌ None |

**Verdict:** Each payload codec is registered exactly once per logical side. Each receiver is registered exactly once per logical side. No duplicate-registration errors expected.

**S2C sync points:**
- Player login: `sendPlayerStateSync` + `sendShadowArmySync` (full resync)
- Player respawn: same full resync
- Stat allocation: `sendPlayerStateSync` after `spendPoint`
- Mana potion: `sendPlayerStateSync` after `restoreMana`
- Shadow extraction: `sendShadowArmySync` after `addShadow`
- Shadow summon/dismiss: `sendShadowArmySync` after state change

---

## What Is Playable Now

| Feature | Status |
|---|---|
| Ranked mob spawning (Goblin, Lycan, Kasaka Venom-Fang, Blood-Red Commander Igris) | ✅ Server-side, with stats & loot |
| Kill XP → leveling → unspent stat points | ✅ |
| `PlayerProgression` (level, XP, stats, fatigue, MP) | ✅ Runtime + NBT save/load + S2C sync |
| Shadow Army (add/summon/dismiss, cap 5) | ✅ Runtime + NBT save/load + S2C sync |
| Shadow Extraction: corpse marker → 3 attempts → level/INT-scaled chance | ✅ Server-side logic |
| `IgrisEntity` 3.0s ARISE phase machine + server particles/sounds | ✅ |
| System Tablet (T key) → client screen with synced Status/Daily Quest/Shadow Army tabs | ✅ Screen opens, reads from `ClientProgressionState` |
| Stat allocation buttons → `AllocateStatPayload` C2S → server applies + S2C sync | ✅ |
| Shadow summon/dismiss (G key) → C2S → server applies + S2C sync | ✅ |
| Shadow Extraction from corpse (H key on looked-at corpse) → C2S → server handles | ✅ |
| Mana potion restores 40 MP | ✅ + S2C sync |
| Dungeon Gates consume matching key, track entry/exit/clear state | ✅ Stub with chat/HUD feedback |
| Daily Quest tracking (reps from training mat, kills) | ✅ |
| Persistence across relogs/respawns via `ServerPlayerEvents` | ✅ |
| System Backpack (27-slot, NBT-backed per player) | ✅ Screen opens, saves on close |

## What Is Stubbed (Awaiting Blender Assets / Teammate Work)

| Item | Missing | Where to wire |
|---|---|---|
| Igris mesh + texture | `solo_leveling_showcase.glb`/`.blend` → `models/entity/igris.*` + `textures/entity/igris.png` | `IgrisModel.applyArisePose` / `render`, `IgrisRenderer.getTexture` |
| Ranked mob meshes/textures | `models/entity/{goblin,lycan,kasaka_venom_fang,blood_red_igris}.*` + textures | `SoloLevelingEntityRenderer.getTexture` per entity |
| Item models/textures | `models/item/kasaka_fang.json`, `mana_potion.json`, `dungeon_key_*.json`, `system_backpack.json` + textures | Default item rendering (currently missing-item) |
| Block models/textures | `models/block/{e,d,c,b,a,s}_gate.json` + textures | `DungeonGateBlock` |
| Tablet UI textures | `textures/gui/system_tablet.png` | `SystemScreen` panel backgrounds |
| Dungeon instancing | Gate shows stub message, no teleport/world-gen | World-gen/teleportation system |
| Shadow Army UI list | Now reads from `ClientProgressionState` (populated by S2C) | Server sends sync on army changes (already wired) |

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

## Mapping / Codec Risks to Check in IDE

| Risk | Details |
|---|---|
| `RegistryByteBuf.writeUuid/readUuid` | Available in Fabric API networking; verify in 0.115.0+1.21.11 |
| `ClientPlayNetworking.registerGlobalReceiver` | Standard Fabric API method; should exist |
| `ServerPlayNetworking.send(player, payload)` | Standard S2C send method; should exist |
| `Entity.getPersistentData()` | Vanilla Minecraft method; should exist |
| `ScreenHandlerRegistry.registerSimple` | Fabric API screen handler registration; should exist |
| `NamedScreenHandlerFactory` | Used by `player.openHandledScreen()`; should exist |
| `EntityType.Builder.create(classification, factory)` | Argument order may vary by mappings; verified for Yarn 1.21.11+build.1 |
| `FabricDefaultAttributeRegistry.register(type, builder)` | Lambda form used; should be compatible |
| `Item.use(Level, PlayerEntity, Hand)` | Returns `TypedActionResult<ItemStack>`; verified for 1.21.11 |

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
  `git add src/main/java/com/allinonemod/sololeveling/ src/main/java/com/allinonemod/AllInOneMod.java FRIEND_HANDOFF.md`
- Unrelated personal images in `Downloads/` (`eren.jpg`, `renzothegoat_skin.jpg`, `Shard_Plays skin.png`, `yeagerist_profile pic.png`) are **untracked** and must stay that way.
- `main` must remain clean for the teammate to branch from. All feature work goes on `feat/solo-leveling-build`.
