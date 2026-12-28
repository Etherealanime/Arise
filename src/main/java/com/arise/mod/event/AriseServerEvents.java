package com.arise.mod.event;

import com.arise.mod.network.AriseSync;
import net.fabricmc.fabric.api.entity.event.v1.ServerPlayerEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;

/**
 * Fabric server lifecycle hooks that push one HUD snapshot on join and after
 * respawn. There is intentionally no per-tick global loop: progression state
 * only changes through commands, skills, summons or boss deaths, and each of
 * those syncs once.
 */
public final class AriseServerEvents {
    private AriseServerEvents() {
    }

    public static void register() {
        ServerPlayConnectionEvents.JOIN.register((handler, sender, server) ->
                server.execute(() -> AriseSync.sync(handler.player)));
        ServerPlayerEvents.AFTER_RESPAWN.register((oldPlayer, newPlayer, alive) -> AriseSync.sync(newPlayer));
    }
}
