package com.allinonemod.sololeveling.event;

import com.allinonemod.AllInOneMod;
import com.allinonemod.sololeveling.dungeon.DungeonManager;
import com.allinonemod.sololeveling.network.PacketHandlers;
import com.allinonemod.sololeveling.progression.PlayerProgression;
import com.allinonemod.sololeveling.shadow.PlayerShadowData;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerPlayerEvents;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.server.network.ServerPlayerEntity;

/**
 * Wires {@link PlayerProgression} and {@link PlayerShadowData} save/load to
 * Fabric {@code ServerPlayerEvents} so levels, stats, fatigue, mana and
 * extracted shadows survive relogs and respawns.
 *
 * <p>Data is stored on the player entity's persistent data attachment
 * (registered in {@link AllInOneMod#PLAYER_DATA_ATTACHMENT}), which Fabric
 * writes to the player data file on logout and reads on login.
 *
 * <p>On login/respawn, the full progression state and shadow army are synced
 * to the client via S2C payloads so {@link
 * com.allinonemod.sololeveling.client.screen.SystemScreen} displays live values.
 *
 * <p>On logout/respawn, all summoned shadows are despawned and dungeon state
 * is cleaned up to prevent entity or chunk-ticket leaks.
 */
public class PlayerDataEvents {
    public static void register() {
        // ---- Load on login / respawn ----
        ServerPlayerEvents.LOGIN.register((player, world) -> {
            NbtCompound tag = player.getAttached(AllInOneMod.PLAYER_DATA_ATTACHMENT);
            PlayerProgression.load(player, tag);
            PlayerShadowData.load(player, tag);
            PlayerProgression.resetFatigue(player);
            // Sync full state to client after load
            PacketHandlers.sendPlayerStateSync(player);
            PacketHandlers.sendShadowArmyPageSync(player);
        });

        // ---- Copy data on respawn (new player entity replaces old) ----
        ServerPlayerEvents.AFTER_RESPAWN.register((oldPlayer, newPlayer) -> {
            // Cleanup old player's shadows and dungeon state
            PacketHandlers.cleanupShadows(oldPlayer);
            DungeonManager.cleanup(oldPlayer);

            NbtCompound tag = oldPlayer.getAttached(AllInOneMod.PLAYER_DATA_ATTACHMENT);
            PlayerProgression.load(newPlayer, tag);
            PlayerShadowData.load(newPlayer, tag);
            // Sync full state to client after respawn
            PacketHandlers.sendPlayerStateSync(newPlayer);
            PacketHandlers.sendShadowArmyPageSync(newPlayer);
        });

        // ---- Save on logout ----
        ServerPlayerEvents.LOGOUT.register((player) -> {
            NbtCompound tag = player.getAttached(AllInOneMod.PLAYER_DATA_ATTACHMENT);
            PlayerProgression.save(player, tag);
            PlayerShadowData.save(player, tag);
            // Cleanup shadows and dungeon state on disconnect
            PacketHandlers.cleanupShadows(player);
            DungeonManager.cleanup(player);
        });
    }
}
