package com.allinonemod.sololeveling.shadow;

import com.allinonemod.sololeveling.entity.IgrisEntity;
import com.allinonemod.AllInOneMod;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.SpawnReason;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * The player's Shadow Army. Stores extracted shadows per player and provides
 * summon/dismiss/level-up operations.
 *
 * <p><b>No summon cap:</b> players may summon their entire extracted roster
 * concurrently. Server-authoritative tracking persists UUID, rank, level,
 * and summoned state across relogs/death via {@link PlayerDataEvents}.
 *
 * <p>Spawned shadow entities are tracked per player so dismiss/despawn and
 * cleanup-on-death can operate server-side without client involvement.
 */
public class ShadowArmy {
    private static final Logger LOGGER = LoggerFactory.getLogger("allinonemod");

    private static final Map<UUID, List<ShadowEntry>> ARMIES = new java.util.concurrent.ConcurrentHashMap<>();

    /** Spawned shadow entities: player UUID -> shadow UUID -> LivingEntity.
     *  Used for server-side despawn on dismiss/death/disconnect. */
    private static final Map<UUID, Map<UUID, LivingEntity>> SPAWNED = new java.util.concurrent.ConcurrentHashMap<>();

    public static List<ShadowEntry> getArmy(ServerPlayerEntity player) {
        return ARMIES.computeIfAbsent(player.getUuid(), k -> new ArrayList<>());
    }

    public static void addShadow(ServerPlayerEntity player, ShadowEntry entry) {
        getArmy(player).add(entry);
        LOGGER.info("[SYSTEM] {} extracted shadow {}", player.getName().getString(), entry.entityType());
    }

    /** Summon a shadow into the world at the player's position. No cap enforced. */
    public static boolean summon(ServerPlayerEntity player, UUID shadowUuid) {
        List<ShadowEntry> army = getArmy(player);
        Map<UUID, LivingEntity> spawned = SPAWNED.computeIfAbsent(player.getUuid(), k -> new HashMap<>());

        // Already summoned? Return true (idempotent).
        if (spawned.containsKey(shadowUuid)) {
            return true;
        }

        for (ShadowEntry e : army) {
            if (e.uuid().equals(shadowUuid) && !e.summoned()) {
                ShadowEntry upgraded = new ShadowEntry(
                        e.uuid(), e.entityType(), e.rank(), e.level(), e.xp(),
                        e.maxHealth(), e.attackDamage(), true);
                army.set(army.indexOf(e), upgraded);
                LivingEntity entity = spawnShadow(player, upgraded);
                if (entity != null) {
                    spawned.put(shadowUuid, entity);
                }
                return entity != null;
            }
        }
        return false;
    }

    /** Dismiss a summoned shadow and despawn its living entity. */
    public static void dismiss(ServerPlayerEntity player, UUID shadowUuid) {
        List<ShadowEntry> army = getArmy(player);
        Map<UUID, LivingEntity> spawned = SPAWNED.get(player.getUuid());

        for (int i = 0; i < army.size(); i++) {
            ShadowEntry e = army.get(i);
            if (e.uuid().equals(shadowUuid) && e.summoned()) {
                ShadowEntry upgraded = new ShadowEntry(
                        e.uuid(), e.entityType(), e.rank(), e.level(), e.xp(),
                        e.maxHealth(), e.attackDamage(), false);
                army.set(i, upgraded);

                if (spawned != null) {
                    LivingEntity entity = spawned.remove(shadowUuid);
                    if (entity != null && entity.isAlive()) {
                        entity.discard();
                    }
                }
                return;
            }
        }
    }

    /** Despawn all summoned shadows for a player (death/disconnect cleanup). */
    public static void despawnAll(ServerPlayerEntity player) {
        Map<UUID, LivingEntity> spawned = SPAWNED.remove(player.getUuid());
        if (spawned != null) {
            for (LivingEntity entity : spawned.values()) {
                if (entity.isAlive()) {
                    entity.discard();
                }
            }
        }

        // Mark all entries as not summoned.
        List<ShadowEntry> army = getArmy(player);
        for (int i = 0; i < army.size(); i++) {
            ShadowEntry e = army.get(i);
            if (e.summoned()) {
                ShadowEntry upgraded = new ShadowEntry(
                        e.uuid(), e.entityType(), e.rank(), e.level(), e.xp(),
                        e.maxHealth(), e.attackDamage(), false);
                army.set(i, upgraded);
            }
        }
    }

    /** Get spawned shadow entities for a player (used for render-distance culling). */
    public static Map<UUID, LivingEntity> getSpawned(ServerPlayerEntity player) {
        return SPAWNED.computeIfAbsent(player.getUuid(), k -> new java.util.HashMap<>());
    }

    private static LivingEntity spawnShadow(ServerPlayerEntity player, ShadowEntry entry) {
        ServerWorld sw = player.getServerWorld();
        if ("allinonemod:igris".equals(entry.entityType())) {
            IgrisEntity shadow = AllInOneMod.IGRIS.create(sw, SpawnReason.EVENT);
            if (shadow != null) {
                shadow.refreshPositionAndAngles(player.getX() + 2, player.getY(), player.getZ(), player.getYaw(), 0);
                shadow.setCustomName(entry.rank() + " Shadow · Lv." + entry.level());
                shadow.setCustomNameVisible(true);
                var hp = shadow.getAttributeInstance(net.minecraft.entity.attribute.EntityAttributes.GENERIC_MAX_HEALTH);
                if (hp != null) hp.setBaseValue(entry.maxHealth());
                shadow.setHealth(entry.maxHealth());
                sw.spawnEntity(shadow);
                return shadow;
            }
        }
        // TODO: spawn other shadow types as they are added.
        return null;
    }
}
