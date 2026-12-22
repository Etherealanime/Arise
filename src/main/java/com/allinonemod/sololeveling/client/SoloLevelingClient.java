package com.allinonemod.sololeveling.client;

import com.allinonemod.AllInOneMod;
import com.allinonemod.sololeveling.client.keybind.KeyBindings;
import com.allinonemod.sololeveling.client.keybind.KeybindInputHandler;
import com.allinonemod.sololeveling.client.render.ClientRenderBudget;
import com.allinonemod.sololeveling.client.render.IgrisRenderer;
import com.allinonemod.sololeveling.client.render.SoloLevelingEntityRenderer;
import com.allinonemod.sololeveling.client.screen.BackpackScreen;
import com.allinonemod.sololeveling.client.screen.SystemScreenHandler;
import com.allinonemod.sololeveling.item.BackpackScreenHandler;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.screenhandler.v1.HandledScreens;
import net.minecraft.client.render.entity.EntityRenderers;

/**
 * Client-side initializer for the Solo Leveling module.
 *
 * <p>Loads keybinds/screen-handler (self-registering), registers the keybind
 * input handler, and registers entity renders.
 *
 * <p>Note: C2S and S2C payload codecs are already registered once in
 * {@link com.allinonemod.AllInOneMod#onInitialize()} (which runs on both
 * sides). S2C receivers are registered there too (client-side only via
 * {@code EnvType.isClient()}). Do NOT register payloads here again — that
 * would cause "Duplicate payload type registered" errors.
 * Client-only classes are never loaded by a dedicated server.
 */
public class SoloLevelingClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        // Force class load so self-registering keybinds / screen handler run.
        var unusedKeybinds = KeyBindings.OPEN_TABLET;
        var unusedScreenHandler = SystemScreenHandler.TYPE;

        // Register client tick listener for keybind input (T/G/H).
        KeybindInputHandler.register();

        // Reset render budget each client tick (soft cap for particle/entity rendering).
        ClientTickEvents.END_CLIENT_TICK.register(client -> ClientRenderBudget.beginFrame());

        // Register backpack GUI screen with its screen handler.
        HandledScreens.register(BackpackScreenHandler.TYPE, BackpackScreen::new);

        EntityRenderers.register(AllInOneMod.IGRIS, IgrisRenderer::new);
        EntityRenderers.register(AllInOneMod.GOBLIN, SoloLevelingEntityRenderer::new);
        EntityRenderers.register(AllInOneMod.LYCAN, SoloLevelingEntityRenderer::new);
        EntityRenderers.register(AllInOneMod.KASAKA_VENOM_FANG, SoloLevelingEntityRenderer::new);
        EntityRenderers.register(AllInOneMod.BLOOD_RED_IGRIS, SoloLevelingEntityRenderer::new);
        EntityRenderers.register(AllInOneMod.SHADOW_CORPSE, SoloLevelingEntityRenderer::new);
    }
}
