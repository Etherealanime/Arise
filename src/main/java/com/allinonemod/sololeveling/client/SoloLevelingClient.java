package com.allinonemod.sololeveling.client;

import com.allinonemod.AllInOneMod;
import com.allinonemod.sololeveling.client.render.IgrisRenderer;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.render.entity.EntityRenderers;

/**
 * Client-side initializer for the Solo Leveling module.
 *
 * <p>Registers the Igris entity renderer. Because this class is only loaded on the client,
 * dedicated servers never touch the client-only rendering classes ({@code IgrisModel},
 * {@code IgrisRenderer}, {@code IgrisRenderState}).
 */
public class SoloLevelingClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        EntityRenderers.register(AllInOneMod.IGRIS, IgrisRenderer::new);
    }
}
