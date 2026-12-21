package com.allinonemod.sololeveling.network.client;

import com.allinonemod.sololeveling.client.state.ClientProgressionState;
import com.allinonemod.sololeveling.network.ModPayloads;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.minecraft.client.network.ClientPlayerEntity;

import java.util.ArrayList;
import java.util.List;

/**
 * Client-side S2C (server-to-client) payload receivers for state sync.
 *
 * <p>Registers exactly once during client init via {@link #registerClient()}.
 * Receivers run on the client main thread and update
 * {@link com.allinonemod.sololeveling.client.state.ClientProgressionState},
 * which {@link com.allinonemod.sololeveling.client.screen.SystemScreen} reads.
 *
 * <p>Shadow army updates arrive as pageable packets; the client buffers pages
 * and commits atomically when the final page arrives.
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

        // SyncShadowEntryPayload — add/replace a single shadow entry (incremental).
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

        // SyncShadowArmyPagePayload — pageable batch; commit on final page.
        ClientPlayNetworking.registerGlobalReceiver(ModPayloads.SyncShadowArmyPagePayload.ID,
                (payload, context) -> {
                    context.client().execute(() -> {
                        ClientPlayerEntity player = context.client().player;
                        if (player == null) {
                            return;
                        }
                        List<com.allinonemod.sololeveling.shadow.ShadowEntry> entries = new ArrayList<>();
                        for (ModPayloads.SyncShadowArmyPagePayload.ShadowEntryPayload e : payload.entries()) {
                            entries.add(e.toShadowEntry());
                        }
                        boolean complete = ClientProgressionState.receiveShadowPage(
                                player.getUuid(), payload.pageIndex(), payload.totalPages(),
                                payload.isFinal(), entries
                        );
                        if (complete) {
                            ClientProgressionState.commitShadowArmy(player.getUuid());
                        }
                    });
                });
    }
}
