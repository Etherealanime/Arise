package com.allinonemod;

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
import net.fabricmc.fabric.api.entity.event.v1.ServerEntityCombatEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.player.UseItemCallback;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.block.Block;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.SpawnGroup;
import net.minecraft.entity.SpawnReason;
import net.minecraft.entity.attribute.DefaultAttributeContainer;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.item.BlockItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Identifier;
import net.minecraft.world.World;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.Supplier;

public class AllInOneMod implements ModInitializer {
    public static final String MOD_ID = "allinonemod";
    public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

    // --- Solo Leveling items ---
    public static Item KASAKA_FANG;
    public static Item SPRINT_TRACKER_RING;
    public static Item TRAINING_MAT;
    public static Item SYSTEM_TABLET;

    // --- Data attachment for player persistent data (replaces getPersistentData()) ---
    public static AttachmentType<net.minecraft.nbt.NbtCompound> PLAYER_DATA_ATTACHMENT;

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

    // --- Per-player state ---
    private static final Map<UUID, Integer> LEVEL = new ConcurrentHashMap<>();
    private static final Map<UUID, Integer> XP = new ConcurrentHashMap<>();
    private static final Map<UUID, Integer> REPS = new ConcurrentHashMap<>();

    private static Item register(String name, Item.Settings settings, boolean sword) {
        Identifier id = Identifier.of(MOD_ID, name);
        RegistryKey<Item> key = RegistryKey.of(RegistryKeys.ITEM, id);
        Item item = new Item(settings.registryKey(key));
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
        RegistryKey<Block> key = RegistryKey.of(RegistryKeys.BLOCK, id);
        return Registry.register(Registries.BLOCK, key, block);
    }

    private static <T extends LivingEntity> EntityType<T> registerMob(String name,
                                                                       EntityType.EntityFactory<T> factory,
                                                                       Rank rank) {
        RegistryKey<EntityType<?>> key = RegistryKey.of(RegistryKeys.ENTITY_TYPE, Identifier.of(MOD_ID, name));
        EntityType<?> type = EntityType.Builder.create(factory, SpawnGroup.MONSTER)
                .dimensions(0.6f, 1.8f).build(key);
        @SuppressWarnings("unchecked")
        EntityType<T> typed = (EntityType<T>) type;
        return Registry.register(Registries.ENTITY_TYPE, key, typed);
    }

    private static EntityType<ShadowCorpseEntity> registerEntity(String name,
                                                                  EntityType.EntityFactory<ShadowCorpseEntity> factory,
                                                                  SpawnGroup classification,
                                                                  float width, float height) {
        RegistryKey<EntityType<?>> key =
                RegistryKey.of(RegistryKeys.ENTITY_TYPE, Identifier.of(MOD_ID, name));
        EntityType<?> type = EntityType.Builder.create(factory, classification)
                .dimensions(width, height).build(key);
        @SuppressWarnings("unchecked")
        EntityType<ShadowCorpseEntity> typed = (EntityType<ShadowCorpseEntity>) type;
        return Registry.register(Registries.ENTITY_TYPE, key, typed);
    }

    @Override
    public void onInitialize() {
        // ---- Register data attachment for player persistent data ----
        PLAYER_DATA_ATTACHMENT = AttachmentRegistry.createPersistent(
                Identifier.of(MOD_ID, "player_data"),
                net.minecraft.nbt.NbtCompound.CODEC
        );

        // ---- Persistence: load/save player progression & shadow army ----
        PlayerDataEvents.register();

        // ---- Networking: register C2S payload codecs (both sides) ----
        ModPayloads.registerC2s(net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry.playC2S());

        // ---- Networking: register S2S payload codecs (both sides) ----
        ModPayloads.registerS2s(net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry.playS2C());

        // ---- Server-only: register C2S payload receivers ----
        if (FabricLoader.getInstance().getEnvironmentType() == EnvType.SERVER) {
            PacketHandlers.registerServer();
        }

        // ---- Client-only: register S2C payload receivers ----
        if (FabricLoader.getInstance().getEnvironmentType() == EnvType.CLIENT) {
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
                SpawnGroup.MISC, 0.6f, 0.6f);

        FabricDefaultAttributeRegistry.register(IGRIS, IgrisEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(GOBLIN, GoblinEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(LYCAN, LycanEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(KASAKA_VENOM_FANG, KasakaVenomFangEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(BLOOD_RED_IGRIS, BloodRedIgrisEntity.createAttributes());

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

        // Creative tab registration for all items and blocks
        ItemGroupEvents.modifyItemGroup(ItemGroups.INGREDIENTS, group -> {
            group.add(KASAKA_FANG);
            group.add(SPRINT_TRACKER_RING);
            group.add(TRAINING_MAT);
            group.add(SYSTEM_TABLET);
            group.add(DUNGEON_KEY_E);
            group.add(DUNGEON_KEY_D);
            group.add(DUNGEON_KEY_C);
            group.add(DUNGEON_KEY_B);
            group.add(DUNGEON_KEY_A);
            group.add(DUNGEON_KEY_S);
            group.add(MANA_POTION);
            group.add(SYSTEM_BACKPACK);
        });
        ItemGroupEvents.modifyItemGroup(ItemGroups.BUILDING_BLOCKS, group -> {
            group.add(E_GATE);
            group.add(D_GATE);
            group.add(C_GATE);
            group.add(B_GATE);
            group.add(A_GATE);
            group.add(S_GATE);
        });

        // Register backpack screen handler
        BackpackScreenHandler.register();

        LOGGER.info("Arise (Solo Leveling) initialized for Fabric 1.21.11!");

        // Right-click actions
        UseItemCallback.EVENT.register((player, world, hand) -> {
            if (!world.isClient() && player instanceof ServerPlayerEntity sp) {
                ItemStack stack = sp.getStackInHand(hand);
                Item item = stack.getItem();

                if (item == TRAINING_MAT) {
                    int reps = REPS.merge(sp.getUuid(), 1, Integer::sum);
                    com.allinonemod.sololeveling.quest.DailyQuestManager.addRep(sp);
                    com.allinonemod.sololeveling.progression.PlayerProgression.addXp(sp, 25);
                    sp.sendMessage(Text.literal("§b[SYSTEM] §aTraining Rep #" + reps + " complete! §e+25 XP"), true);
                    return ActionResult.SUCCESS;
                }
                if (item == SPRINT_TRACKER_RING) {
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
            }
            return ActionResult.PASS;
        });

        // XP on mob kills
        ServerEntityCombatEvents.AFTER_KILLED_OTHER_ENTITY.register((world, entity, killedEntity, damageSource) -> {
            if (entity instanceof ServerPlayerEntity sp && killedEntity instanceof com.allinonemod.sololeveling.entity.RankedMobEntity rm) {
                com.allinonemod.sololeveling.quest.DailyQuestManager.addKill(sp);
                com.allinonemod.sololeveling.progression.PlayerProgression.addKillXp(sp, rm.getRank().tier);
                // Boss clear detection for dungeon lifecycle
                if (killedEntity instanceof com.allinonemod.sololeveling.entity.BloodRedIgrisEntity) {
                    com.allinonemod.sololeveling.dungeon.DungeonManager.markBossCleared(sp);
                }
            } else if (entity instanceof ServerPlayerEntity sp) {
                com.allinonemod.sololeveling.progression.PlayerProgression.addXp(sp, 15);
            }
        });

        // Main tick loop: Solo Leveling passive buffs + dungeon ticking
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            long tick = server.getTicks();
            for (ServerPlayerEntity sp : server.getPlayerManager().getPlayerList()) {
                // Solo Leveling passive buffs & HUD (every 20 ticks)
                if (tick % 20 == 0) {
                    int lv = com.allinonemod.sololeveling.progression.PlayerProgression.getLevel(sp);
                    int xp = (int) com.allinonemod.sololeveling.progression.PlayerProgression.getXp(sp);
                    int reps = REPS.getOrDefault(sp.getUuid(), 0);
                    sp.sendMessage(Text.literal("§b[SYSTEM] §6Lv." + lv + " §7| §aXP: " + xp + "/100 §7| §dReps: " + reps), true);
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
        ServerWorld sw = sp.getEntityWorld();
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
}
