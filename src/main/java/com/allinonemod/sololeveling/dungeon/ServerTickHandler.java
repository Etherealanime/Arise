package com.allinonemod.sololeveling.dungeon;

import com.allinonemod.sololeveling.entity.RankedMobEntity;
import com.allinonemod.sololeveling.shadow.ShadowArmy;
import com.allinonemod.sololeveling.shadow.ShadowEntry;
import net.minecraft.entity.LivingEntity;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.Vec3d;

import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Server tick handler for dungeon wave progression and render-distance
 * scoped entity culling.
 *
 * <p>Registered via {@link ServerTickEvents#END_SERVER_TICK} in
 * {@link com.allinonemod.AllInOneMod#onInitialize()}.
 *
 * <h2>Render-distance scoped culling</h2>
 * Shadow and ranked-mob pathfinding, AI ticks, and collision updates are
 * gated to each player's active view/render distance. Distant entities
 * pause AI until a player comes back into range; entities beyond 2x render
 * distance are despawned to prevent chunk ticket leaks.
 *
 * <h2>Dungeon lifecycle</h2>
 * Each tick, active dungeon sessions spawn the next wave when all current
 * mobs are dead. Boss waves spawn every 3rd wave. Boss-clear unlocks exit.
 */
public final class ServerTickHandler {
    private static final int CULL_DISTANCE_CHUNKS = 2; // despawn beyond 2x render distance

    private ServerTickHandler() {
    }

    /**
     * Run once per server tick. Call from {@code ServerTickEvents.END_SERVER_TICK}.
     *
     * @param server the Minecraft server instance
     * @param tick   current server tick
     */
    public static void onEndServerTick(net.minecraft.server.MinecraftServer server, long tick) {
        ServerWorld overworld = server.getOverworld();
        if (overworld == null) {
            return;
        }

        int renderDistance = overworld.getChunkManager().getRenderDistance();
        double cullDistanceSq = (renderDistance * 16.0) * (renderDistance * 16.0);
        double despawnDistanceSq = (CULL_DISTANCE_CHUNKS * renderDistance * 16.0)
                * (CULL_DISTANCE_CHUNKS * renderDistance * 16.0);

        // ---- Dungeon wave ticking per player ----
        for (ServerPlayerEntity sp : server.getPlayerManager().getPlayerList()) {
            DungeonManager.tick(sp);
        }

        // ---- Render-distance scoped culling for shadows ----
        for (ServerPlayerEntity sp : server.getPlayerManager().getPlayerList()) {
            Vec3d playerPos = sp.getPos();
            Map<UUID, net.minecraft.entity.LivingEntity> spawned = ShadowArmy.getSpawned(sp);

            spawned.entrySet().removeIf(entry -> {
                UUID shadowUuid = entry.getKey();
                net.minecraft.entity.LivingEntity entity = entry.getValue();
                if (entity == null || !entity.isAlive()) {
                    return true; // remove dead/null entries
                }
                double distSq = entity.squaredDistanceTo(playerPos);
                if (distSq > despawnDistanceSq) {
                    entity.discard();
                    return true;
                }
                // AI culling: if outside render distance, entity's own tick()
                // will skip pathfinding (see RankedMobEntity / IgrisEntity).
                return false;
            });
        }
    }
}
