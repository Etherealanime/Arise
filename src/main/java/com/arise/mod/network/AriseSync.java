package com.arise.mod.network;

import com.arise.mod.nativebridge.NativeBridge;
import com.arise.mod.progress.PlayerProgress;
import com.arise.mod.shadow.ShadowArmyService;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;

/**
 * Pushes a compact HUD snapshot to one player. Called on join, after XP /
 * skill / summon / boss-extraction changes and by {@code /arise status}; it is
 * never called from a per-tick loop.
 */
public final class AriseSync {
    private AriseSync() {
    }

    public static void sync(ServerPlayerEntity player) {
        if (player == null || !ServerPlayNetworking.canSend(player, ArisePayloads.SyncStatePayload.ID)) {
            return;
        }
        PlayerProgress progress = PlayerProgress.of(player);
        ServerWorld world = player.getEntityWorld();
        int now = world.getServer().getTicks();
        int shadows = ShadowArmyService.countOwned(world, player.getUuid());
        int shadowCap = progress.shadowCap();
        StringBuilder cooldowns = new StringBuilder(24);
        for (int i = 0; i < PlayerProgress.SKILL_KEYS.length; i++) {
            if (i > 0) {
                cooldowns.append(',');
            }
            cooldowns.append(progress.cooldownRemaining(PlayerProgress.SKILL_KEYS[i], now));
        }
        ArisePayloads.SyncStatePayload payload = new ArisePayloads.SyncStatePayload(
                progress.level(),
                progress.xp(),
                progress.threshold(),
                progress.upgrades(),
                shadows,
                shadowCap,
                progress.mana(),
                progress.maxMana(),
                NativeBridge.isLoaded(),
                NativeBridge.loadMessage(),
                cooldowns.toString());
        ServerPlayNetworking.send(player, payload);
    }
}
