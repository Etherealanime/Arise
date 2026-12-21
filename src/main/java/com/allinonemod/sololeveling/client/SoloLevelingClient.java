package com.allinonemod.sololeveling.client;

import com.allinonemod.AllInOneMod;
import com.allinonemod.sololeveling.client.keybind.KeyBindings;
import com.allinonemod.sololeveling.client.render.IgrisRenderer;
import com.allinonemod.sololeveling.client.render.SoloLevelingEntityRenderer;
import com.allinonemod.sololeveling.client.screen.SystemScreenHandler;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.render.entity.EntityRenderers;

/**
 * Client-side initializer for the Solo Leveling module.
 *
 * <p>Loads keybinds/screen-handler (self-registering) and registers entity
 * renders. Client-only classes are never loaded by a dedicated server.
 */
public class SoloLevelingClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        // Force class load so self-registering keybinds / screen handler run.
        KeyBindings.OPEN_TABLET;
        SystemScreenHandler.TYPE;

        EntityRenderers.register(AllInOneMod.IGRIS, IgrisRenderer::new);
        EntityRenderers.register(AllInOneMod.GOBLIN, SoloLevelingEntityRenderer::new);
        EntityRenderers.register(AllInOneMod.LYCAN, SoloLevelingEntityRenderer::new);
        EntityRenderers.register(AllInOneMod.KASAKA_VENOM_FANG, SoloLevelingEntityRenderer::new);
        EntityRenderers.register(AllInOneMod.BLOOD_RED_IGRIS, SoloLevelingEntityRenderer::new);
        EntityRenderers.register(AllInOneMod.SHADOW_CORPSE, SoloLevelingEntityRenderer::new);
    }
}
