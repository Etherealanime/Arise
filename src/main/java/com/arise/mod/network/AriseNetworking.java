package com.arise.mod.network;

import com.arise.mod.combat.SkillService;
import com.arise.mod.shadow.ShadowArmyService;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.server.network.ServerPlayerEntity;

/** Payload registration and server-side action dispatch. */
public final class AriseNetworking {
    private AriseNetworking() {
    }

    /** Register C2S/S2C payload types (both sides call this during init). */
    public static void registerPayloadTypes() {
        PayloadTypeRegistry.playC2S().register(ArisePayloads.ActionPayload.ID, ArisePayloads.ActionPayload.CODEC);
        PayloadTypeRegistry.playS2C().register(ArisePayloads.SyncStatePayload.ID, ArisePayloads.SyncStatePayload.CODEC);
    }

    /** Server receiver: runs the requested action on the server thread. */
    public static void registerServerHandlers() {
        ServerPlayNetworking.registerGlobalReceiver(ArisePayloads.ActionPayload.ID, (payload, context) -> {
            ServerPlayerEntity player = context.player();
            String action = payload.action() == null ? "" : payload.action();
            String arg = payload.arg() == null ? "" : payload.arg();
            context.server().execute(() -> dispatch(player, action, arg));
        });
    }

    private static void dispatch(ServerPlayerEntity player, String action, String arg) {
        switch (action) {
            case "skill" -> SkillService.useSkill(player, arg);
            case "summon" -> ShadowArmyService.summon(player, arg);
            case "sync" -> AriseSync.sync(player);
            default -> {
                // Unknown actions are ignored (forward compatible).
            }
        }
    }
}
