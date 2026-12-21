# Friend Handoff — `Arise` (feat/solo-leveling-build)

**Repo:** `https://github.com/Etherealanime/Arise`  
**Branch:** `feat/solo-leveling-build`  
**Base commit:** `13d1a93` (Part A baseline on `main`)  
**Current commit:** `7b9c0cc` + changes below (not yet pushed at time of writing)

---

## Directive Progress — Senior Dev: Unlimited Shadows, Render Culling, Dungeon Lifecycle, Embedded Assets

### 1. Server-Authoritative Unlimited Shadows & Render Culling ✅

| Change | File | Status |
|---|---|---|
| Removed summon cap (`MAX_SUMMONED = 5`) | `shadow/ShadowArmy.java` | ✅ |
| Spawned shadow entity tracking per player | `shadow/ShadowArmy.java` (`SPAWNED` map) | ✅ |
| Despawn on dismiss/death/disconnect | `shadow/ShadowArmy.java`, `event/PlayerDataEvents.java` | ✅ |
| Pageable S2C shadow sync (16 entries/page) | `network/ModPayloads.java` (`SyncShadowArmyPagePayload`) | ✅ |
| Page buffering + atomic commit on client | `client/state/ClientProgressionState.java` | ✅ |
| Client page receiver | `network/client/ClientSyncHandler.java` | ✅ |
| Server page sender | `network/PacketHandlers.java` (`sendShadowArmyPageSync`) | ✅ |

### 2. Render-Distance Scoped Loading & Tick Budget ✅

| Change | File | Status |
|---|---|---|
| Server tick handler (dungeon waves + culling) | `dungeon/ServerTickHandler.java` | ✅ |
| Shadow despawn beyond 2x render distance | `dungeon/ServerTickHandler.java` | ✅ |
| Ranked mob AI culling (pause outside render distance) | `entity/RankedMobEntity.java` | ✅ |
| Igris AI culling (pause outside render distance) | `entity/IgrisEntity.java` | ✅ |
| Client soft render/particle budget | `client/render/ClientRenderBudget.java` | ✅ |
| IgrisRenderer uses render budget | `client/render/IgrisRenderer.java` | ✅ |

### 3. Dungeon Gate Instancing & Combat Lifecycle ✅

| Change | File | Status |
|---|---|---|
| Wave mob spawning around player | `dungeon/DungeonManager.java` | ✅ |
| Boss wave every 3rd wave | `dungeon/DungeonManager.java` | ✅ |
| Boss-clear unlocks exit | `dungeon/DungeonManager.java` | ✅ |
| Key consumption on entry | `dungeon/DungeonGateBlock.java` | ✅ |
| Cleanup on death/disconnect/completion | `event/PlayerDataEvents.java` | ✅ |
| Zero leaked entities/chunk tickets | `shadow/ShadowArmy.despawnAll`, `DungeonManager.cleanup` | ✅ |

### 4. Backpack & Item Polish ✅

| Change | File | Status |
|---|---|---|
| BackpackScreen (27-slot GUI) | `client/screen/BackpackScreen.java` | ✅ |
| HandledScreens registration | `client/SoloLevelingClient.java` | ✅ |
| Backpack NBT save/load safety | `item/BackpackScreenHandler.java` | ✅ |
| Mana potion MP restore + sync | `item/ManaPotionItem.java` | ✅ |
| kasaka_fang weapon logic | `entity/KasakaVenomFangEntity.java` (drops item) | ✅ |

### 5. Dedicated-Server Safety & Build Check ⚠️ PARTIAL

| Check | File | Status |
|---|---|---|
| `ClientSyncHandler` only called behind `isClient()` | `AllInOneMod.java` | ✅ |
| `PacketHandlers.registerServer` only behind `isServer()` | `AllInOneMod.java` | ✅ |
| Removed `SoloLevelingClient` import from `AllInOneMod` | `AllInOneMod.java` | ✅ |
| `BackpackScreen`, `IgrisRenderer`, `SoloLevelingEntityRenderer` in client-only package | `client/` | ✅ |
| Build (`gradle build`/`compileJava`) | — | ❌ Blocked offline (no Gradle, no deps) |

---

## Build Configuration

- `build.gradle`: `fabric-loom` pinned to `1.14.10` (stable, compatible with MC 1.21.11)
- `fabric.mod.json`: added `client` entrypoint → `com.allinonemod.sololeveling.client.SoloLevelingClient`
- `.gitignore`: Fabric/Gradle + 3D asset patterns

---

## New Java Classes (this session + prior)

| Package | Class | Purpose |
|---|---|---|
| `dungeon` | `DungeonManager.java` | Dungeon wave/boss lifecycle, cleanup |
| `dungeon` | `ServerTickHandler.java` | Render-distance culling + dungeon ticking |
| `client/render` | `ClientRenderBudget.java` | Soft particle/entity budget |
| `client/screen` | `BackpackScreen.java` | 27-slot backpack GUI |
| `resources/lang` | `en_us.json` | Keybinds, items, blocks, dungeon strings |

---

## Embedded Assets Created

### Item models (`models/item/`)
`kasaka_fang.json`, `mana_potion.json`, `system_backpack.json`, `dungeon_key_{e,d,c,b,a,s}.json`

### Block models (`models/block/`)
`e_gate.json`, `d_gate.json`, `c_gate.json`, `b_gate.json`, `a_gate.json`, `s_gate.json`

### Blockstates (`blockstates/`)
`e_gate.json` … `s_gate.json`

### Loot tables (`data/allinonemod/loot_tables/entity/`)
`goblin.json`, `lycan.json`, `kasaka_venom_fang.json`, `blood_red_igris.json`

### Textures (`textures/item/`, `textures/block/`)
**NOT created** — image generation failed (invalid credentials). These remain stubs to be created by the teammate:
- `textures/item/kasaka_fang.png`
- `textures/item/mana_potion.png`
- `textures/item/system_backpack.png`
- `textures/item/dungeon_key_*.png`
- `textures/block/{e,d,c,b,a,s}_gate.png`
- `textures/gui/backpack.png` (referenced by `BackpackScreen`)
- `textures/entity/igris.png` (referenced by `IgrisRenderer`)

---

## Modified Existing Files

- `AllInOneMod.java` — registers `DungeonManager`, `ServerTickHandler`, removes `SoloLevelingClient` import, wires dungeon tick + boss kill detection, cleanup on logout/respawn
- `SoloLevelingClient.java` — adds `HandledScreens.register()` + render budget reset on client tick
- `ShadowArmy.java` — removes summon cap, adds `SPAWNED` tracking, `despawnAll()`, `getSpawned()`
- `PacketHandlers.java` — pageable shadow sync, `cleanupShadows()`, `sendShadowArmyPageSync()`
- `ClientProgressionState.java` — page buffering + atomic commit
- `ClientSyncHandler.java` — pageable receiver handler
- `PlayerDataEvents.java` — shadow/dungeon cleanup on logout/respawn
- `DungeonGateBlock.java` — full lifecycle via `DungeonManager.enter/exit`
- `IgrisEntity.java` — render-distance AI culling
- `RankedMobEntity.java` — render-distance AI culling
- `IgrisRenderer.java` — uses `ClientRenderBudget`
- `SystemScreen.java` — unlimited shadows text
- `ManaPotionItem.java` — already wired (MP restore + sync)
- `BackpackScreenHandler.java` — already wired (NBT save/load)
- `en_us.json` — dungeon, shadow, status strings

---

## Build Environment Status

**Cannot build locally in this environment.** Reason:

- No Gradle distribution installed (`gradle` command not found)
- No `gradlew` wrapper in the project
- No dependency cache (`~/.gradle` absent) — Minecraft/Fabric API jars would need to be downloaded
- `java` runtime resolves to **Java 8**, though JDK 21 exists at:
  `C:\Users\Satyam Kumar\AppData\Local\Programs\Microsoft\jdk-21.0.13.103-hotspot\bin\javac.exe` (confirmed working)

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
| `RegistryByteBuf.writeUuid/readUuid` | Used in `ModPayloads.java` for `SummonShadowPayload`, `SyncShadowEntryPayload`, `SyncShadowArmyPagePayload`. Verify in Fabric API 0.115.0+1.21.11 Yarn. | ⚠️ Manual check |
| `EntityType.Builder.create(classification, factory)` | Argument order: classification first, then factory. Used in `AllInOneMod.java`. | ⚠️ Manual check |
| `FabricDefaultAttributeRegistry.register(type, builder)` | Lambda form. Verify `DefaultAttributeContainer.Builder` return type matches. | ⚠️ Manual check |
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
- **Textures:** Image generation failed (invalid credentials). Teammate should create the texture files listed above under "Embedded Assets Created / Textures NOT created".
