package com.allinonemod;

import com.allinonemod.sololeveling.client.keybind.KeyBindings;
import com.allinonemod.sololeveling.dungeon.DungeonGateBlock;
import com.allinonemod.sololeveling.dungeon.DungeonManager;
import com.allinonemod.sololeveling.dungeon.ServerTickHandler;
import com.allinonemod.sololeveling.event.PlayerDataEvents;
import com.allinonemod.sololeveling.network.ModPayloads;
import com.allinonemod.sololeveling.network.PacketHandlers;
import com.allinonemod.sololeveling.entity.BloodRedIgrisEntity;
import com.allinonemod.sololeveling.entity.GoblinEntity;
import com.allinonemod.sololeveling.entity.IgrisEntity;
import com.allinonemod.sololeveling.entity.KasakaVenomFangEntity;
import com.allinonemod.sololeveling.entity.LycanEntity;
import com.allinonemod.sololeveling.entity.RankedMobEntity;
import com.allinonemod.sololeveling.entity.ShadowCorpseEntity;
import com.allinonemod.sololeveling.item.BackpackScreenHandler;
import com.allinonemod.sololeveling.item.DungeonKeyItem;
import com.allinonemod.sololeveling.item.ManaPotionItem;
import com.allinonemod.sololeveling.item.SystemBackpackItem;
import com.allinonemod.sololeveling.rank.Rank;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.api.EnvType;
import net.fabricmc.fabric.api.loader.FabricLoader;
import net.fabricmc.fabric.api.entity.event.v1.ServerEntityCombatEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.player.UseItemCallback;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.minecraft.block.Block;
import net.minecraft.entity.EntityClassification;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.EquipmentSlot;
import net.minecraft.entity.SpawnReason;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.effect.StatusEffectInstance;
import net.minecraft.entity.effect.StatusEffects;
import net.minecraft.entity.mob.WitherSkeletonEntity;
import net.minecraft.item.BlockItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.item.SwordItem;
import net.minecraft.item.ToolMaterials;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

public class AllInOneMod implements ModInitializer {
    public static final String MOD_ID = "allinonemod";
    public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

    // --- Solo Leveling items ---
    public static Item KASAKA_FANG;
    public static Item SPRINT_TRACKER_RING;
    public static Item TRAINING_MAT;
    public static Item SYSTEM_TABLET;

    // --- Solo Leveling entities ---
    public static EntityType<IgrisEntity> IGRIS;
    public static EntityType<GoblinEntity> GOBLIN;
    public static EntityType<LycanEntity> LYCAN;
    public static EntityType<KasakaVenomFangEntity> KASAKA_VENOM_FANG;
    public static EntityType<BloodRedIgrisEntity> BLOOD_RED_IGRIS;
    public static EntityType<ShadowCorpseEntity> SHADOW_CORPSE;

    // --- Solo Leveling dungeon gates ---
    public static Block E_GATE;
    public static Block D_GATE;
    public static Block C_GATE;
    public static Block B_GATE;
    public static Block A_GATE;
    public static Block S_GATE;

    // --- Solo Leveling progression items ---
    public static Item DUNGEON_KEY_E;
    public static Item DUNGEON_KEY_D;
    public static Item DUNGEON_KEY_C;
    public static Item DUNGEON_KEY_B;
    public static Item DUNGEON_KEY_A;
    public static Item DUNGEON_KEY_S;
    public static Item MANA_POTION;
    public static Item SYSTEM_BACKPACK;

    // --- Modern Minecraft items ---
    public static Item COPPER_JETPACK;
    public static Item IRON_JETPACK;
    public static Item GOLD_JETPACK;
    public static Item NETHERITE_JETPACK;
    public static Item STAR_JETPACK;
    public static Item COPPER_NV_CAP;
    public static Item IRON_NV_CAP;
    public static Item GOLD_NV_CAP;
    public static Item NETHERITE_NV_CAP;
    public static Item IRONMAN_LEGGINGS;
    public static Item IRONMAN_BOOTS;
    public static Item BOAT_PADDLE;

    // --- Per-player state ---
    private static final Map<UUID, Integer> LEVEL = new ConcurrentHashMap<>();
    private static final Map<UUID, Integer> XP = new ConcurrentHashMap<>();
    private static final Map<UUID, Integer> REPS = new ConcurrentHashMap<>();
    private static final Map<UUID, Long> FUEL_UNTIL = new ConcurrentHashMap<>();
    private static final Map<UUID, Boolean> INFINITE_FUEL = new ConcurrentHashMap<>();
    private static final Map<UUID, Vec3d> LAST_POS = new ConcurrentHashMap<>();

    private static Item register(String name, Item.Settings settings, boolean sword) {
        Identifier id = Identifier.of(MOD_ID, name);
        RegistryKey<Item> key = RegistryKey.of(RegistryKeys.ITEM, id);
        Item item = sword
                ? new SwordItem(ToolMaterials.NETHERITE, settings.registryKey(key))
                : new Item(settings.registryKey(key));
        return Registry.register(Registries.ITEM, key, item);
    }

    /** Register a pre-built item (used for BlockItems and custom items). */
    private static Item registerItem(String name, Item item) {
        Identifier id = Identifier.of(MOD_ID, name);
        RegistryKey<Item> key = RegistryKey.of(RegistryKeys.ITEM, id);
        return Registry.register(Registries.ITEM, key, item);
    }

    private static Block registerBlock(String name, Block block) {
        Identifier id = Identifier.of(MOD_ID, name);
        RegistryKey<Block> key = RegistryKey.of(Registries.BLOCK, id);
        return Registry.register(Registries.BLOCK, key, block);
    }

    private static <T extends LivingEntity> EntityType<T> registerMob(String name,
                                                                      EntityType.EntityFactory<T> factory,
                                                                      Rank rank) {
        RegistryKey<EntityType<T>> key = RegistryKey.of(RegistryKeys.ENTITY_TYPE, Identifier.of(MOD_ID, name));
        EntityType<T> type = EntityType.Builder.create(EntityClassification.MONSTER, factory)
                .dimensions(0.6f, 1.8f).build(key);
        return Registry.register(Registries.ENTITY_TYPE, key, type);
    }

    private static EntityType<ShadowCorpseEntity> registerEntity(String name,
                                                                 EntityType.EntityFactory<ShadowCorpseEntity> factory,
                                                                 EntityClassification classification,
                                                                 float width, float height) {
        RegistryKey<EntityType<ShadowCorpseEntity>> key =
                RegistryKey.of(RegistryKeys.ENTITY_TYPE, Identifier.of(MOD_ID, name));
        EntityType<ShadowCorpseEntity> type = EntityType.Builder.create(classification, factory)
                .dimensions(width, height).build(key);
        return Registry.register(Registries.ENTITY_TYPE, key, type);
    }

    @Override
    public void onInitialize() {
        // ---- Persistence: load/save player progression & shadow army ----
        PlayerDataEvents.register();

        // ---- Networking: register C2S payload codecs (both sides) ----
        ModPayloads.registerC2s(net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry.playC2S());

        // ---- Networking: register S2C payload codecs (both sides) ----
        ModPayloads.registerS2s(net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry.playS2C());

        // ---- Server-only: register C2S payload receivers ----
        if (FabricLoader.getInstance().getEnvironmentType().isServer()) {
            PacketHandlers.registerServer();
        }

        // ---- Client-only: register S2C payload receivers ----
        if (FabricLoader.getInstance().getEnvironmentType().isClient()) {
            com.allinonemod.sololeveling.network.client.ClientSyncHandler.registerClient();
        }

        // Solo Leveling items
        KASAKA_FANG = register("kasaka_fang", new Item.Settings().maxCount(1).maxDamage(1450).fireproof(), true);
        SPRINT_TRACKER_RING = register("sprint_tracker_ring", new Item.Settings().maxCount(1), false);
        TRAINING_MAT = register("training_mat", new Item.Settings().maxCount(1), false);
        SYSTEM_TABLET = register("system_tablet", new Item.Settings().maxCount(1), false);

        // Solo Leveling entities
        IGRIS = registerMob("igris", IgrisEntity::new, Rank.S);
        GOBLIN = registerMob("goblin", GoblinEntity::new, Rank.E);
        LYCAN = registerMob("lycan", LycanEntity::new, Rank.D);
        KASAKA_VENOM_FANG = registerMob("kasaka_venom_fang", KasakaVenomFangEntity::new, Rank.C);
        BLOOD_RED_IGRIS = registerMob("blood_red_igris", BloodRedIgrisEntity::new, Rank.S);
        SHADOW_CORPSE = registerEntity("shadow_corpse", ShadowCorpseEntity::new,
                EntityClassification.MISC, 0.6f, 0.6f);

        FabricDefaultAttributeRegistry.register(IGRIS, (type) -> IgrisEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(GOBLIN, (type) -> GoblinEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(LYCAN, (type) -> LycanEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(KASAKA_VENOM_FANG, (type) -> KasakaVenomFangEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(BLOOD_RED_IGRIS, (type) -> BloodRedIgrisEntity.createAttributes());

        // Solo Leveling dungeon gates (+ matching block items)
        E_GATE = registerBlock("e_gate", new DungeonGateBlock(Block.Settings.create(), DungeonGateBlock.Rank.E));
        D_GATE = registerBlock("d_gate", new DungeonGateBlock(Block.Settings.create(), DungeonGateBlock.Rank.D));
        C_GATE = registerBlock("c_gate", new DungeonGateBlock(Block.Settings.create(), DungeonGateBlock.Rank.C));
        B_GATE = registerBlock("b_gate", new DungeonGateBlock(Block.Settings.create(), DungeonGateBlock.Rank.B));
        A_GATE = registerBlock("a_gate", new DungeonGateBlock(Block.Settings.create(), DungeonGateBlock.Rank.A));
        S_GATE = registerBlock("s_gate", new DungeonGateBlock(Block.Settings.create(), DungeonGateBlock.Rank.S));
        registerItem("e_gate", new BlockItem(E_GATE, new Item.Settings()));
        registerItem("d_gate", new BlockItem(D_GATE, new Item.Settings()));
        registerItem("c_gate", new BlockItem(C_GATE, new Item.Settings()));
        registerItem("b_gate", new BlockItem(B_GATE, new Item.Settings()));
        registerItem("a_gate", new BlockItem(A_GATE, new Item.Settings()));
        registerItem("s_gate", new BlockItem(S_GATE, new Item.Settings()));

        // Solo Leveling progression items
        DUNGEON_KEY_E = registerItem("dungeon_key_e", new DungeonKeyItem(new Item.Settings(), DungeonGateBlock.Rank.E));
        DUNGEON_KEY_D = registerItem("dungeon_key_d", new DungeonKeyItem(new Item.Settings(), DungeonGateBlock.Rank.D));
        DUNGEON_KEY_C = registerItem("dungeon_key_c", new DungeonKeyItem(new Item.Settings(), DungeonGateBlock.Rank.C));
        DUNGEON_KEY_B = registerItem("dungeon_key_b", new DungeonKeyItem(new Item.Settings(), DungeonGateBlock.Rank.B));
        DUNGEON_KEY_A = registerItem("dungeon_key_a", new DungeonKeyItem(new Item.Settings(), DungeonGateBlock.Rank.A));
        DUNGEON_KEY_S = registerItem("dungeon_key_s", new DungeonKeyItem(new Item.Settings(), DungeonGateBlock.Rank.S));
        MANA_POTION = registerItem("mana_potion", new ManaPotionItem(new Item.Settings()));
        SYSTEM_BACKPACK = registerItem("system_backpack", new SystemBackpackItem(new Item.Settings()));

        // Register backpack screen handler
        BackpackScreenHandler.register();

        // Modern Minecraft (Jetpacks, NV Caps, Iron Man, Boat Paddle)
        COPPER_JETPACK = register("copper_jetpack", new Item.Settings().maxCount(1).equippable(EquipmentSlot.CHEST), false);
        IRON_JETPACK = register("iron_jetpack", new Item.Settings().maxCount(1).equippable(EquipmentSlot.CHEST), false);
        GOLD_JETPACK = register("gold_jetpack", new Item.Settings().maxCount(1).equippable(EquipmentSlot.CHEST), false);
        NETHERITE_JETPACK = register("netherite_jetpack", new Item.Settings().maxCount(1).fireproof().equippable(EquipmentSlot.CHEST), false);
        STAR_JETPACK = register("star_jetpack", new Item.Settings().maxCount(1).fireproof().equippable(EquipmentSlot.CHEST), false);

        COPPER_NV_CAP = register("copper_nv_cap", new Item.Settings().maxCount(1).equippable(EquipmentSlot.HEAD), false);
        IRON_NV_CAP = register("iron_nv_cap", new Item.Settings().maxCount(1).equippable(EquipmentSlot.HEAD), false);
        GOLD_NV_CAP = register("gold_nv_cap", new Item.Settings().maxCount(1).equippable(EquipmentSlot.HEAD), false);
        NETHERITE_NV_CAP = register("netherite_nv_cap", new Item.Settings().maxCount(1).fireproof().equippable(EquipmentSlot.HEAD), false);

        IRONMAN_LEGGINGS = register("ironman_leggings", new Item.Settings().maxCount(1).fireproof().equippable(EquipmentSlot.LEGS), false);
        IRONMAN_BOOTS = register("ironman_boots", new Item.Settings().maxCount(1).fireproof().equippable(EquipmentSlot.FEET), false);
        BOAT_PADDLE = register("boat_paddle", new Item.Settings().maxCount(16), false);

        LOGGER.info("All-in-One Mod (Solo Leveling + Modern Minecraft + Peak Horizon Y=960) initialized for Fabric 1.21.11!");

        // Right-click actions
        UseItemCallback.EVENT.register((player, world, hand) -> {
            if (!world.isClient && player instanceof ServerPlayerEntity sp) {
                ItemStack stack = sp.getStackInHand(hand);
                Item item = stack.getItem();
                Item chest = sp.getEquippedStack(EquipmentSlot.CHEST).getItem();

                if (item == TRAINING_MAT) {
                    int reps = REPS.merge(sp.getUuid(), 1, Integer::sum);
                    com.allinonemod.sololeveling.quest.DailyQuestManager.addRep(sp);
                    com.allinonemod.sololeveling.progression.PlayerProgression.addXp(sp, 25);
                    sp.playSoundToPlayer(SoundEvents.ENTITY_EXPERIENCE_ORB_PICKUP, SoundCategory.PLAYERS, 0.8f, 1.2f);
                    sp.sendMessage(Text.literal("§b[SYSTEM] §aTraining Rep #" + reps + " complete! §e+25 XP"), true);
                    return ActionResult.SUCCESS;
                }
                if (item == SPRINT_TRACKER_RING) {
                    sp.addStatusEffect(new StatusEffectInstance(StatusEffects.SPEED, 200, 1, false, false, true));
                    sp.sendMessage(Text.literal("§b[SYSTEM] §eSprint Tracker active! §aSpeed II (10s)"), true);
                    return ActionResult.SUCCESS;
                }
                if (item == SYSTEM_TABLET) {
                    if (sp.isSneaking()) {
                        summonIgris(sp);
                    } else {
                        showStatus(sp);
                    }
                    return ActionResult.SUCCESS;
                }
                // Jetpack fuel items
                if (isJetpack(chest)) {
                    long now = sp.getServer().getTicks();
                    if (item == Items.NETHER_STAR) {
                        INFINITE_FUEL.put(sp.getUuid(), true);
                        stack.decrement(1);
                        sp.sendMessage(Text.literal("§d§lNether Star installed! §r§eInfinite turbo fuel enabled."), true);
                        return ActionResult.SUCCESS;
                    } else if (item == Items.BLAZE_POWDER) {
                        FUEL_UNTIL.put(sp.getUuid(), Math.max(now, FUEL_UNTIL.getOrDefault(sp.getUuid(), now)) + 600);
                        stack.decrement(1);
                        sp.sendMessage(Text.literal("§6Fuel added! §e+30s turbo boost."), true);
                        return ActionResult.SUCCESS;
                    } else if (item == Items.MAGMA_BLOCK) {
                        FUEL_UNTIL.put(sp.getUuid(), Math.max(now, FUEL_UNTIL.getOrDefault(sp.getUuid(), now)) + 1200);
                        stack.decrement(1);
                        sp.sendMessage(Text.literal("§6Fuel added! §e+60s turbo boost."), true);
                        return ActionResult.SUCCESS;
                    }
                }
            }
            return ActionResult.PASS;
        });

        // XP on mob kills
        ServerEntityCombatEvents.AFTER_KILLED_OTHER_ENTITY.register((world, entity, killed) -> {
            if (entity instanceof ServerPlayerEntity sp && killed instanceof com.allinonemod.sololeveling.entity.RankedMobEntity rm) {
                com.allinonemod.sololeveling.quest.DailyQuestManager.addKill(sp);
                com.allinonemod.sololeveling.progression.PlayerProgression.addKillXp(sp, rm.getRank().tier);
                // Boss clear detection for dungeon lifecycle
                if (killed instanceof com.allinonemod.sololeveling.entity.BloodRedIgrisEntity) {
                    com.allinonemod.sololeveling.dungeon.DungeonManager.markBossCleared(sp);
                }
            } else if (entity instanceof ServerPlayerEntity sp) {
                com.allinonemod.sololeveling.progression.PlayerProgression.addXp(sp, 15);
            }
        });

        // Main tick loop: Jetpacks (Mach HUD + Vapor Cone + Glide Landing), NV Caps, Iron Man HUD, Solo Leveling System HUD
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            long tick = server.getTicks();
            for (ServerPlayerEntity sp : server.getPlayerManager().getPlayerList()) {
                Item head = sp.getEquippedStack(EquipmentSlot.HEAD).getItem();
                Item chest = sp.getEquippedStack(EquipmentSlot.CHEST).getItem();
                Item legs = sp.getEquippedStack(EquipmentSlot.LEGS).getItem();
                Item feet = sp.getEquippedStack(EquipmentSlot.FEET).getItem();

                // Night Vision Caps
                if (isNvCap(head)) {
                    sp.addStatusEffect(new StatusEffectInstance(StatusEffects.NIGHT_VISION, 260, 0, false, false, false));
                }

                // Jetpacks & Star Reactor Mach Unit
                if (isJetpack(chest)) {
                    double boost = getJetpackSpeed(chest);
                    boolean fueled = INFINITE_FUEL.getOrDefault(sp.getUuid(), false) || FUEL_UNTIL.getOrDefault(sp.getUuid(), 0L) > tick;
                    if (fueled) boost *= 1.35;
                    if (!sp.isOnGround()) {
                        sp.addStatusEffect(new StatusEffectInstance(StatusEffects.SLOW_FALLING, 60, 0, false, false, false));
                    }
                    if (sp.isGliding() || (sp.getVelocity().y > 0.1 && !sp.isOnGround())) {
                        Vec3d look = sp.getRotationVector();
                        sp.addVelocity(look.x * boost, Math.max(0.06, look.y * boost * 0.65), look.z * boost);
                        sp.velocityModified = true;
                        ServerWorld sw = sp.getServerWorld();
                        Vec3d back = sp.getPos().subtract(look.multiply(0.9)).add(0, 0.7, 0);
                        sw.spawnParticles(ParticleTypes.SOUL_FIRE_FLAME, back.x, back.y, back.z, 2, 0.18, 0.1, 0.18, 0.01);
                        if (chest == STAR_JETPACK) {
                            sw.spawnParticles(ParticleTypes.CLOUD, back.x, back.y, back.z, 3, 0.25, 0.15, 0.25, 0.02);
                            sw.spawnParticles(ParticleTypes.END_ROD, back.x, back.y, back.z, 1, 0.15, 0.15, 0.15, 0.01);
                        }
                    }
                    if (chest == STAR_JETPACK && tick % 6 == 0) {
                        Vec3d prev = LAST_POS.put(sp.getUuid(), sp.getPos());
                        double speedMs = prev == null ? 0.0 : sp.getPos().distanceTo(prev) / 0.3;
                        int kmh = (int) Math.round(speedMs * 3.6);
                        String mach = String.format("%.2f", kmh / 1235.0);
                        String mode = kmh > 110 ? "§cOVERDRIVE" : (sp.isOnGround() ? "§aGROUND" : "§aSUPERSONIC");
                        if (!sp.isOnGround() || kmh > 4) {
                            sp.sendMessage(Text.literal("§b[MACH UNIT] §f" + kmh + " km/h §7(" + mach + " M) §7| §eALT: " + (int) sp.getY() + "m §7| " + mode), true);
                        }
                    }
                }

                // Full Iron Man Suit + JARVIS HUD (every 40 ticks)
                if (isNvCap(head) && isJetpack(chest) && legs == IRONMAN_LEGGINGS && feet == IRONMAN_BOOTS) {
                    sp.addStatusEffect(new StatusEffectInstance(StatusEffects.STRENGTH, 40, 0, false, false, false));
                    sp.addStatusEffect(new StatusEffectInstance(StatusEffects.RESISTANCE, 40, 1, false, false, false));
                    sp.addStatusEffect(new StatusEffectInstance(StatusEffects.FIRE_RESISTANCE, 40, 0, false, false, false));
                    if (tick % 40 == 0 && chest != STAR_JETPACK) {
                        sp.sendMessage(Text.literal("§b[JARVIS] §aSuit Online §7| §eHP: " + (int) Math.ceil(sp.getHealth())), true);
                    }
                }

                // Solo Leveling passive buffs & HUD (every 20 ticks when not riding Star Jet)
                if (tick % 20 == 0) {
                    int lv = com.allinonemod.sololeveling.progression.PlayerProgression.getLevel(sp);
                    if (lv >= 3) sp.addStatusEffect(new StatusEffectInstance(StatusEffects.SPEED, 60, 0, false, false, false));
                    if (lv >= 5) sp.addStatusEffect(new StatusEffectInstance(StatusEffects.STRENGTH, 60, 0, false, false, false));
                    if (lv >= 8) sp.addStatusEffect(new StatusEffectInstance(StatusEffects.RESISTANCE, 60, 1, false, false, false));
                    if (chest != STAR_JETPACK) {
                        int xp = (int) com.allinonemod.sololeveling.progression.PlayerProgression.getXp(sp);
                        int reps = REPS.getOrDefault(sp.getUuid(), 0);
                        sp.sendMessage(Text.literal("§b[SYSTEM] §6Lv." + lv + " §7| §aXP: " + xp + "/100 §7| §dReps: " + reps), true);
                    }
                }

                // Dungeon tick + render-distance culling (per player)
                com.allinonemod.sololeveling.dungeon.ServerTickHandler.onEndServerTick(server, tick);
            }
        });
    }

    private static void showStatus(ServerPlayerEntity sp) {
        int lv = com.allinonemod.sololeveling.progression.PlayerProgression.getLevel(sp);
        sp.sendMessage(Text.literal("§b=== HUNTER STATUS WINDOW ==="));
        sp.sendMessage(Text.literal("§7Level: §6" + lv + " §7| XP: §a" + com.allinonemod.sololeveling.progression.PlayerProgression.getXp(sp) + "/100 §7| Reps: §d" + REPS.getOrDefault(sp.getUuid(), 0)));
        sp.sendMessage(Text.literal("§7Stats: §cSTR §6AGI §aVIT §bINT §dPER"));
        sp.sendMessage(Text.literal("§7Unspent points: §e" + com.allinonemod.sololeveling.progression.PlayerProgression.getUnspent(sp)));
        sp.sendMessage(Text.literal("§7Tip: Sneak + Use System Tablet to §5ARISE§7 Shadow Commander Igris (earned via Shadow Extraction)."));
    }

    private static void summonIgris(ServerPlayerEntity sp) {
        ServerWorld sw = sp.getServerWorld();
        IgrisEntity igris = IGRIS.create(sw, SpawnReason.EVENT);
        if (igris != null) {
            igris.refreshPositionAndAngles(sp.getX() + 2, sp.getY(), sp.getZ(), sp.getYaw(), 0);
            igris.setCustomName(Text.literal("§5§lShadow Commander Igris"));
            igris.setCustomNameVisible(true);
            igris.startArise();
            sw.spawnEntity(igris);
            sw.spawnParticles(ParticleTypes.PORTAL, igris.getX(), igris.getY() + 1, igris.getZ(), 40, 0.6, 1.0, 0.6, 0.1);
            sp.sendMessage(Text.literal("§b[SYSTEM] §5§lARISE! §r§dShadow Commander Igris has sworn loyalty."));
        }
    }

    private static boolean isJetpack(Item item) {
        return item == COPPER_JETPACK || item == IRON_JETPACK || item == GOLD_JETPACK
                || item == NETHERITE_JETPACK || item == STAR_JETPACK;
    }

    private static boolean isNvCap(Item item) {
        return item == COPPER_NV_CAP || item == IRON_NV_CAP || item == GOLD_NV_CAP || item == NETHERITE_NV_CAP;
    }

    private static double getJetpackSpeed(Item item) {
        if (item == STAR_JETPACK) return 0.28;
        if (item == NETHERITE_JETPACK) return 0.22;
        if (item == GOLD_JETPACK) return 0.17;
        if (item == IRON_JETPACK) return 0.13;
        return 0.09;
    }
}
