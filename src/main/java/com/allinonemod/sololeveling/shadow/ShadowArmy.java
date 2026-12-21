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
 * <p>Runtime state lives in a static map (keyed by player UUID). A teammate
 * should wire {@link #save(PlayerPlayerData)} / {@link #load(PlayerPlayerData)}
 * to Fabric player-join/quit NBT events for persistence across sessions.
 */
public class ShadowArmy {
    private static final Logger LOGGER = LoggerFactory.getLogger("allinonemod");

    private static final Map<UUID, List<ShadowEntry>> ARMIES = new java.util.concurrent.ConcurrentHashMap<>();

    /** Hard cap on how many shadows a player may have summoned at once. */
    public static final int MAX_SUMMONED = 5;

    public static List<ShadowEntry> getArmy(ServerPlayerEntity player) {
        return ARMIES.computeIfAbsent(player.getUuid(), k -> new ArrayList<>());
    }

    public static void addShadow(ServerPlayerEntity player, ShadowEntry entry) {
        getArmy(player).add(entry);
        LOGGER.info("[SYSTEM] {} extracted shadow {}", player.getName().getString(), entry.entityType());
    }

    /** Summon a shadow into the world at the player's position, if under the summon cap. */
    public static boolean summon(ServerPlayerEntity player, UUID shadowUuid) {
        List<ShadowEntry> army = getArmy(player);
        long summoned = army.stream().filter(ShadowEntry::summoned).count();
        if (summoned >= MAX_SUMMONED) {
            return false;
        }
        for (ShadowEntry e : army) {
            if (e.uuid().equals(shadowUuid) && !e.summoned()) {
                ShadowEntry upgraded = new ShadowEntry(
                        e.uuid(), e.entityType(), e.rank(), e.level(), e.xp(),
                        e.maxHealth(), e.attackDamage(), true);
                army.set(army.indexOf(e), upgraded);
                spawnShadow(player, upgraded);
                return true;
            }
        }
        return false;
    }

    public static void dismiss(ServerPlayerEntity player, UUID shadowUuid) {
        List<ShadowEntry> army = getArmy(player);
        for (int i = 0; i < army.size(); i++) {
            ShadowEntry e = army.get(i);
            if (e.uuid().equals(shadowUuid) && e.summoned()) {
                ShadowEntry upgraded = new ShadowEntry(
                        e.uuid(), e.entityType(), e.rank(), e.level(), e.xp(),
                        e.maxHealth(), e.attackDamage(), false);
                army.set(i, upgraded);
                // TODO: despawn the living shadow entity if one is tracked.
                return;
            }
        }
    }

    private static void spawnShadow(ServerPlayerEntity player, ShadowEntry entry) {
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
            }
        }
        // TODO: spawn other shadow types as they are added.
    }
}
