package com.allinonemod.sololeveling.network.client;

import com.allinonemod.sololeveling.client.state.ClientProgressionState;
import com.allinonemod.sololeveling.network.ModPayloads;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.minecraft.client.network.ClientPlayerEntity;

/**
 * Client-side S2C (server-to-client) payload receivers for state sync.
 *
 * <p>Registers exactly once during client init via {@link #registerClient()}.
 * Receivers run on the client main thread and update
 * {@link com.allinonemod.sololeveling.client.state.ClientProgressionState},
 * which {@link com.allinonemod.sololeveling.client.screen.SystemScreen} reads.
 */
public final class ClientSyncHandler {
    private ClientSyncHandler() {
    }

    /**
     * Register all S2C payload receivers. Call once from client mod init.
     */
    public static void registerClient() {
        // SyncPlayerStatePayload — update client-side progression snapshot.
        ClientPlayNetworking.registerGlobalReceiver(ModPayloads.SyncPlayerStatePayload.ID,
                (payload, context) -> {
                    context.client().execute(() -> {
                        ClientPlayerEntity player = context.client().player;
                        if (player == null) {
                            return;
                        }
                        ClientProgressionState.setPlayerSnapshot(player.getUuid(), payload);
                    });
                });

        // SyncShadowArmyClearPayload — clear client shadow army before resync.
        ClientPlayNetworking.registerGlobalReceiver(ModPayloads.SyncShadowArmyClearPayload.ID,
                (payload, context) -> {
                    context.client().execute(() -> {
                        ClientPlayerEntity player = context.client().player;
                        if (player == null) {
                            return;
                        }
                        ClientProgressionState.clearShadowArmy(player.getUuid());
                    });
                });

        // SyncShadowEntryPayload — add/replace a single shadow entry.
        ClientPlayNetworking.registerGlobalReceiver(ModPayloads.SyncShadowEntryPayload.ID,
                (payload, context) -> {
                    context.client().execute(() -> {
                        ClientPlayerEntity player = context.client().player;
                        if (player == null) {
                            return;
                        }
                        ClientProgressionState.upsertShadowEntry(player.getUuid(), payload.toShadowEntry());
                    });
                });
    }
}
