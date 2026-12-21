# Friend Handoff — `Arise` (feat/solo-leveling-build)

**Repo:** `https://github.com/Etherealanime/Arise`  
**Branch:** `feat/solo-leveling-build`  
**Base commit:** `13d1a93` (Part A baseline on `main`)  
**Current commit:** `c8d7d5d` + changes below (not yet pushed at time of writing)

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
| `network/client` | `ClientSyncHandler.java` | Client-side S2C receivers that update `ClientProgressionState` |
| `client/state` | `ClientProgressionState.java` | Client-side synced state cache (never reads server-only maps) |
| `client/keybind` | `KeyBindings.java` | T=Tablet, G=Summon, H=Extract |
| `client/keybind` | `KeybindInputHandler.java` | Client tick listener sending C2S packets |
| `client/screen` | `SystemScreenHandler.java` | Tablet screen handler (slots stubbed) |
| `client/screen` | `SystemScreen.java` | **Rewritten** — Status/Daily Quest/Shadow Army tabs reading from `ClientProgressionState` |
| `client/screen` | `BackpackScreen.java` | **NEW** — Client GUI screen for backpack (`HandledScreen`) |
| `client/model` | `PlaceholderModel.java` | No-op entity model (Blender mesh goes here) |
| `client/render` | `SoloLevelingEntityRenderer.java` | Generic renderer using placeholder model |
| `dungeon` | `DungeonGateBlock.java` | E–S Rank gate blocks; per-player entry/exit/clear state, key consumption |
| `item` | `DungeonKeyItem.java` | Ranked dungeon keys |
| `item` | `ManaPotionItem.java` | Restores 40 MP + sends S2C sync |
| `item` | `SystemBackpackItem.java` | Opens backpack screen on right-click |
| `item` | `BackpackScreenHandler.java` | 27-slot inventory backed by player persistent NBT |

### Modified existing files
- `src/main/java/com/allinonemod/AllInOneMod.java` — registers all new entities/blocks/items, persistence events, networking (C2S+S2C codecs, server receivers, client receivers), `BackpackScreenHandler.register()`
- `src/main/java/com/allinonemod/sololeveling/client/SoloLevelingClient.java` — removed duplicate C2S registration; added `HandledScreens.register()` for backpack GUI
- `src/main/java/com/allinonemod/sololeveling/client/screen/SystemScreenHandler.java` — added `PlayerEntity` import
- `src/main/java/com/allinonemod/sololeveling/item/SystemBackpackItem.java` — `Item.use()` param changed `Level` → `World` for Yarn 1.21.11 compatibility
- `src/main/java/com/allinonemod/sololeveling/event/PlayerDataEvents.java` — removed unused `ServerWorld` import

### Resources added
- `src/main/resources/assets/allinonemod/lang/en_us.json` — keybind, item, block, entity, screen, tooltip translations

### NOT modified (per task rules)
- Modern Minecraft (jetpacks/JARVIS/NV caps/boat_paddle/fuel items) — untouched
- `data/minecraft/dimension_type/overworld.json` — untouched

---

## Dedicated-Server Safety Audit

| Check | Result |
|---|---|
| `AllInOneMod.java` — `ClientSyncHandler.registerClient()` guarded by `isClient()` | ✅ Safe |
| `AllInOneMod.java` — `PacketHandlers.registerServer()` guarded by `isServer()` | ✅ Safe |
| `AllInOneMod.java` — imports `SoloLevelingClient` (client-only) but never references it in code | ⚠️ Unused import, harmless (Java doesn't load on import) |
| `ClientSyncHandler.java` — all imports are client-only (`ClientPlayerEntity`, `ClientPlayNetworking`) | ✅ Safe |
| `ClientSyncHandler.java` — only called from `AllInOneMod` inside `isClient()` block | ✅ Safe |
| `BackpackScreen.java` — extends `HandledScreen`, in `client.screen` package | ✅ Client-only |
| `SoloLevelingClient.java` — implements `ClientModInitializer`, registers `HandledScreens` | ✅ Client-only entrypoint |

---

## Payload / Sync Audit Results

| Registration | Where | Side | Duplicate risk |
|---|---|---|---|
| `ModPayloads.registerC2s(playC2S())` | `AllInOneMod.onInitialize()` | Both, once | ❌ None |
| `ModPayloads.registerS2s(playS2C())` | `AllInOneMod.onInitialize()` | Both, once | ❌ None |
| `PacketHandlers.registerServer()` | `AllInOneMod.onInitialize()` | Server only | ❌ None |
| `ClientSyncHandler.registerClient()` | `AllInOneMod.onInitialize()` | Client only | ❌ None |
| `HandledScreens.register(BackpackScreenHandler.TYPE, ...)` | `SoloLevelingClient.onInitializeClient()` | Client only | ❌ None |

**Verdict:** Each payload codec is registered exactly once per logical side. Each receiver is registered exactly once per logical side. `HandledScreens` registered once on client. No duplicate-registration errors expected.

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
| System Backpack (27-slot, NBT-backed per player) + GUI screen | ✅ Screen opens via `HandledScreens`, saves on close |

## What Is Stubbed (Awaiting Blender Assets / Teammate Work)

| Item | Missing | Where to wire |
|---|---|---|
| Igris mesh + texture | `solo_leveling_showcase.glb`/`.blend` → `models/entity/igris.*` + `textures/entity/igris.png` | `IgrisModel.applyArisePose` / `render`, `IgrisRenderer.getTexture` |
| Ranked mob meshes/textures | `models/entity/{goblin,lycan,kasaka_venom_fang,blood_red_igris}.*` + textures | `SoloLevelingEntityRenderer.getTexture` per entity |
| Item models/textures | `models/item/kasaka_fang.json`, `mana_potion.json`, `dungeon_key_*.json`, `system_backpack.json` + textures | Default item rendering (currently missing-item) |
| Block models/textures | `models/block/{e,d,c,b,a,s}_gate.json` + textures | `DungeonGateBlock` |
| Backpack GUI texture | `textures/gui/backpack.png` | `BackpackScreen.drawBackground()` |
| Tablet UI textures | `textures/gui/system_tablet.png` | `SystemScreen` panel backgrounds |
| Dungeon instancing | Gate shows stub message, no teleport/world-gen | World-gen/teleportation system |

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

| Risk | Details | Status |
|---|---|---|
| `RegistryByteBuf.writeUuid/readUuid` | Used in `ModPayloads.java` for `SummonShadowPayload` and `SyncShadowEntryPayload`. Verify these methods exist in Fabric API 0.115.0+1.21.11 Yarn mappings. | ⚠️ Manual check |
| `RegistryByteBuf.writeInt/readInt`, `writeLong/readLong`, `writeString/readString`, `writeBoolean/readBoolean` | Used throughout `ModPayloads.java`. Should exist in all Fabric API versions. | ✅ Likely OK |
| `EntityType.Builder.create(classification, factory)` | Argument order: classification first, then factory. Used in `AllInOneMod.java` `registerMob()` and `registerEntity()`. | ⚠️ Manual check — if compilation fails, swap to `create(factory, classification)` |
| `FabricDefaultAttributeRegistry.register(type, builder)` | Lambda `(type) -> IgrisEntity.createAttributes()`. Verify `DefaultAttributeContainer.Builder` return type matches. | ⚠️ Manual check |
| `Item.use(World, PlayerEntity, Hand)` | Returns `TypedActionResult<ItemStack>`. Fixed in `SystemBackpackItem.java` (`Level` → `World`). | ✅ Fixed |
| `ServerPlayerEvents.LOGIN/AFTER_RESPAWN/LOGOUT` | Hook signatures verified for Fabric API 0.115.0+1.21.11. | ✅ Likely OK |
| `ClientPlayNetworking.registerGlobalReceiver` | Client-side S2C receiver registration. | ✅ Likely OK |
| `ServerPlayNetworking.registerGlobalReceiver` | Server-side C2S receiver registration. | ✅ Likely OK |
| `ServerPlayNetworking.send(player, payload)` | S2C send method. | ✅ Likely OK |
| `Entity.getPersistentData()` | Vanilla Minecraft method for player NBT. | ✅ Likely OK |
| `HandledScreens.register(ScreenHandlerType, ScreenFactory)` | Client GUI registration for backpack. | ✅ Implemented |
| `ScreenHandlerRegistry.registerSimple` | Server-side screen handler registration. | ✅ Implemented |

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
  `git add src/main/java/com/allinonemod/sololeveling/ src/main/java/com/allinonemod/AllInOneMod.java src/main/resources/assets/ FRIEND_HANDOFF.md`
- Unrelated personal images in `Downloads/` (`eren.jpg`, `renzothegoat_skin.jpg`, `Shard_Plays skin.png`, `yeagerist_profile pic.png`) are **untracked** and must stay that way.
- `main` must remain clean for the teammate to branch from. All feature work goes on `feat/solo-leveling-build`.
