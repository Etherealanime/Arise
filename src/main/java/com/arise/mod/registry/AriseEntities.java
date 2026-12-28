package com.arise.mod.registry;

import com.arise.mod.AriseMod;
import com.arise.mod.entity.AriseBossEntity;
import com.arise.mod.entity.AriseMobEntity;
import com.arise.mod.entity.ShadowSoldierEntity;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnGroup;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.util.Identifier;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Arise entity registry. Boss and shadow paths double as Bedrock parity ids
 * ({@code sl:<path>}), so Rust tables can be queried with
 * {@code "sl:" + path} without a translation layer.
 */
public final class AriseEntities {
    /** Boss path -> entity type. Keys are the Bedrock {@code sl:} suffixes. */
    public static final Map<String, EntityType<AriseBossEntity>> BOSS_TYPES = new LinkedHashMap<>();
    /** Shadow path -> entity type ({@code shadow_soldier}, {@code shadow_igris}, ...). */
    public static final Map<String, EntityType<ShadowSoldierEntity>> SHADOW_TYPES = new LinkedHashMap<>();
    /** Regular mob path -> entity type. */
    public static final Map<String, EntityType<AriseMobEntity>> MOB_TYPES = new LinkedHashMap<>();

    private AriseEntities() {
    }

    public static void register() {
        // 16 bosses mirrored from the Bedrock BOSS_TO_SHADOW table.
        registerBoss("igris", 220.0, 9.0, 0.27, 6.0, 0.6f, 1.9f);
        registerBoss("beru", 260.0, 10.0, 0.30, 6.0, 0.6f, 1.9f);
        registerBoss("tusk", 200.0, 8.0, 0.25, 4.0, 0.9f, 1.6f);
        registerBoss("kasaka", 140.0, 6.0, 0.28, 2.0, 0.7f, 1.7f);
        registerBoss("baruka", 160.0, 6.0, 0.28, 4.0, 0.6f, 1.9f);
        registerBoss("statue_of_god", 180.0, 8.0, 0.22, 8.0, 0.8f, 2.1f);
        registerBoss("architect", 200.0, 8.0, 0.24, 6.0, 0.7f, 2.0f);
        registerBoss("baran", 320.0, 12.0, 0.28, 8.0, 0.7f, 2.1f);
        registerBoss("sillad", 350.0, 12.0, 0.28, 8.0, 0.7f, 2.0f);
        registerBoss("rakan", 240.0, 9.0, 0.27, 6.0, 0.7f, 2.0f);
        registerBoss("cerberus", 220.0, 9.0, 0.30, 6.0, 1.0f, 1.5f);
        registerBoss("kang_taeshik", 150.0, 6.0, 0.28, 4.0, 0.6f, 1.9f);
        registerBoss("goto_ryuji", 170.0, 7.0, 0.27, 4.0, 0.6f, 1.9f);
        registerBoss("thomas_andre", 230.0, 9.0, 0.26, 8.0, 0.7f, 2.0f);
        registerBoss("itarim_avatar", 380.0, 13.0, 0.28, 10.0, 0.8f, 2.2f);
        registerBoss("antares_ender_dragon", 450.0, 15.0, 0.26, 10.0, 1.5f, 2.6f);

        // 4 shadow archetypes from the Bedrock textbook SHADOW_ENTITY table.
        registerShadow("shadow_soldier", 30.0, 4.0, 0.30, 4.0);
        registerShadow("shadow_igris", 60.0, 8.0, 0.30, 4.0);
        registerShadow("shadow_tusk", 50.0, 7.0, 0.28, 6.0);
        registerShadow("shadow_beru", 70.0, 9.0, 0.30, 4.0);

        // Regular Arise mobs.
        registerMob("goblin", 20.0, 3.0, 0.26, 1.0);
        registerMob("lycan", 30.0, 4.0, 0.28, 2.0);
        registerMob("kasaka_venom_fang", 35.0, 5.0, 0.28, 2.0);
        registerMob("blood_red_igris", 90.0, 8.0, 0.28, 4.0);
    }

    private static void registerBoss(String name, double health, double attack, double speed, double armor,
                                     float width, float height) {
        EntityType<AriseBossEntity> type = register(name, AriseBossEntity::new, width, height, 10);
        FabricDefaultAttributeRegistry.register(type,
                AriseMobEntity.createAriseAttributes(health, attack, speed, armor));
        BOSS_TYPES.put(name, type);
    }

    private static void registerShadow(String name, double health, double attack, double speed, double armor) {
        EntityType<ShadowSoldierEntity> type = register(name, ShadowSoldierEntity::new, 0.6f, 1.9f, 8);
        FabricDefaultAttributeRegistry.register(type,
                AriseMobEntity.createAriseAttributes(health, attack, speed, armor));
        SHADOW_TYPES.put(name, type);
    }

    private static void registerMob(String name, double health, double attack, double speed, double armor) {
        EntityType<AriseMobEntity> type = register(name, AriseMobEntity::new, 0.6f, 1.9f, 8);
        FabricDefaultAttributeRegistry.register(type,
                AriseMobEntity.createAriseAttributes(health, attack, speed, armor));
        MOB_TYPES.put(name, type);
    }

    private static <T extends Entity> EntityType<T> register(String name, EntityType.EntityFactory<T> factory,
                                                              float width, float height, int trackingRange) {
        RegistryKey<EntityType<?>> key = RegistryKey.of(RegistryKeys.ENTITY_TYPE,
                Identifier.of(AriseMod.MOD_ID, name));
        EntityType<T> type = EntityType.Builder.create(factory, SpawnGroup.MONSTER)
                .dimensions(width, height)
                .maxTrackingRange(trackingRange)
                .build(key);
        return Registry.register(Registries.ENTITY_TYPE, key, type);
    }

    /** Resolve a canonical shadow id ({@code sl:shadow_igris}) to its entity type, or {@code null}. */
    public static EntityType<ShadowSoldierEntity> shadowType(String canonicalShadowId) {
        if (canonicalShadowId == null) {
            return null;
        }
        String path = canonicalShadowId;
        int colon = path.indexOf(':');
        if (colon >= 0) {
            path = path.substring(colon + 1);
        }
        return SHADOW_TYPES.get(path);
    }

    /** Resolve a canonical boss id ({@code sl:igris}) to its entity type, or {@code null}. */
    public static EntityType<AriseBossEntity> bossType(String canonicalBossId) {
        if (canonicalBossId == null) {
            return null;
        }
        String path = canonicalBossId;
        int colon = path.indexOf(':');
        if (colon >= 0) {
            path = path.substring(colon + 1);
        }
        return BOSS_TYPES.get(path);
    }

    public static Map<String, EntityType<AriseBossEntity>> bossTypes() {
        return Collections.unmodifiableMap(BOSS_TYPES);
    }

    public static Map<String, EntityType<ShadowSoldierEntity>> shadowTypes() {
        return Collections.unmodifiableMap(SHADOW_TYPES);
    }

    public static Map<String, EntityType<AriseMobEntity>> mobTypes() {
        return Collections.unmodifiableMap(MOB_TYPES);
    }
}
