package com.allinonemod.sololeveling.client;

import com.allinonemod.AllInOneMod;
import com.allinonemod.sololeveling.client.keybind.KeyBindings;
import com.allinonemod.sololeveling.client.keybind.KeybindInputHandler;
import com.allinonemod.sololeveling.client.render.IgrisRenderer;
import com.allinonemod.sololeveling.client.render.SoloLevelingEntityRenderer;
import com.allinonemod.sololeveling.client.screen.SystemScreenHandler;
import com.allinonemod.sololeveling.network.ModPayloads;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.minecraft.client.render.entity.EntityRenderers;

/**
 * Client-side initializer for the Solo Leveling module.
 *
 * <p>Loads keybinds/screen-handler (self-registering), registers C2S payload
 * types, registers the keybind input handler, and registers entity renders.
 * Client-only classes are never loaded by a dedicated server.
 */
public class SoloLevelingClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        // Force class load so self-registering keybinds / screen handler run.
        KeyBindings.OPEN_TABLET;
        SystemScreenHandler.TYPE;

        // Register C2S payload codecs so the client can encode outgoing packets.
        ModPayloads.registerC2s(PayloadTypeRegistry.playC2S());

        // Register client tick listener for keybind input (T/G/H).
        KeybindInputHandler.register();

        EntityRenderers.register(AllInOneMod.IGRIS, IgrisRenderer::new);
        EntityRenderers.register(AllInOneMod.GOBLIN, SoloLevelingEntityRenderer::new);
        EntityRenderers.register(AllInOneMod.LYCAN, SoloLevelingEntityRenderer::new);
        EntityRenderers.register(AllInOneMod.KASAKA_VENOM_FANG, SoloLevelingEntityRenderer::new);
        EntityRenderers.register(AllInOneMod.BLOOD_RED_IGRIS, SoloLevelingEntityRenderer::new);
        EntityRenderers.register(AllInOneMod.SHADOW_CORPSE, SoloLevelingEntityRenderer::new);
    }
}
