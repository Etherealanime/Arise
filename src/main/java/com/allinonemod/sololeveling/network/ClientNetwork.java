package com.allinonemod.sololeveling.network;

import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;

/**
 * Client-side helpers for sending Solo Leveling C2S payloads to the server.
 */
public final class ClientNetwork {
    private ClientNetwork() {
    }

    public static void sendOpenTablet() {
        ClientPlayNetworking.send(new ModPayloads.OpenTabletPayload());
    }

    public static void sendSummonShadow(java.util.UUID shadowUuid) {
        ClientPlayNetworking.send(new ModPayloads.SummonShadowPayload(shadowUuid));
    }

    public static void sendExtractShadow(int x, int y, int z) {
        ClientPlayNetworking.send(new ModPayloads.ExtractShadowPayload(x, y, z));
    }

    public static void sendAllocateStat(int statIndex) {
        ClientPlayNetworking.send(new ModPayloads.AllocateStatPayload(statIndex));
    }
}
