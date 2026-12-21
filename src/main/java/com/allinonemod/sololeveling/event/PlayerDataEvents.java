package com.allinonemod.sololeveling.event;

import com.allinonemod.sololeveling.network.PacketHandlers;
import com.allinonemod.sololeveling.progression.PlayerProgression;
import com.allinonemod.sololeveling.shadow.PlayerShadowData;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerPlayerEvents;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;

/**
 * Wires {@link PlayerProgression} and {@link PlayerShadowData} save/load to
 * Fabric {@code ServerPlayerEvents} so levels, stats, fatigue, mana and
 * extracted shadows survive relogs and respawns.
 *
 * <p>Data is stored on the player entity's persistent NBT
 * ({@code net.minecraft.entity.Entity#getPersistentData}), which Fabric writes
 * to the player data file on logout and reads on login.
 *
 * <p>On login/respawn, the full progression state and shadow army are synced
 * to the client via S2C payloads so {@link
 * com.allinonemod.sololeveling.client.screen.SystemScreen} displays live values.
 */
public class PlayerDataEvents {
    public static void register() {
        // ---- Load on login / respawn ----
        ServerPlayerEvents.LOGIN.register((player, world) -> {
            NbtCompound tag = player.getPersistentData();
            PlayerProgression.load(player, tag);
            PlayerShadowData.load(player, tag);
            PlayerProgression.resetFatigue(player);
            // Sync full state to client after load
            PacketHandlers.sendPlayerStateSync(player);
            PacketHandlers.sendShadowArmySync(player);
        });

        // ---- Copy data on respawn (new player entity replaces old) ----
        ServerPlayerEvents.AFTER_RESPAWN.register((oldPlayer, newPlayer) -> {
            NbtCompound tag = oldPlayer.getPersistentData();
            PlayerProgression.load(newPlayer, tag);
            PlayerShadowData.load(newPlayer, tag);
            // Sync full state to client after respawn
            PacketHandlers.sendPlayerStateSync(newPlayer);
            PacketHandlers.sendShadowArmySync(newPlayer);
        });

        // ---- Save on logout ----
        ServerPlayerEvents.LOGOUT.register((player) -> {
            NbtCompound tag = player.getPersistentData();
            PlayerProgression.save(player, tag);
            PlayerShadowData.save(player, tag);
        });
    }
}
