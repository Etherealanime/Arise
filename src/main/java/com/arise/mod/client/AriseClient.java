package com.arise.mod.client;

import com.arise.mod.AriseMod;
import com.arise.mod.client.hud.AriseHud;
import com.arise.mod.client.hud.ClientState;
import com.arise.mod.client.render.AriseHumanoidRenderer;
import com.arise.mod.network.ArisePayloads;
import com.arise.mod.registry.AriseEntities;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.rendering.v1.EntityModelLayerRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.minecraft.client.model.Dilation;
import net.minecraft.client.model.TexturedModelData;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.render.entity.model.PlayerEntityModel;
import net.minecraft.client.util.InputUtil;
import org.lwjgl.glfw.GLFW;

/**
 * Client entrypoint: registers entity renderers/model layer, key bindings,
 * the {@code SyncStatePayload} receiver and the HUD overlay.
 */
public final class AriseClient implements ClientModInitializer {
    private static KeyBinding skillKey;
    private static KeyBinding summonKey;
    private static KeyBinding exchangeKey;

    @Override
    public void onInitializeClient() {
        EntityModelLayerRegistry.registerModelLayer(AriseHumanoidRenderer.LAYER,
                () -> TexturedModelData.of(PlayerEntityModel.getTexturedModelData(Dilation.NONE, false), 64, 64));

        AriseEntities.bossTypes().forEach((path, type) ->
                EntityRendererRegistry.register(type, context -> new AriseHumanoidRenderer<>(context, path)));
        AriseEntities.shadowTypes().forEach((path, type) ->
                EntityRendererRegistry.register(type, context -> new AriseHumanoidRenderer<>(context, path)));
        AriseEntities.mobTypes().forEach((path, type) ->
                EntityRendererRegistry.register(type, context -> new AriseHumanoidRenderer<>(context, path)));

        ClientPlayNetworking.registerGlobalReceiver(ArisePayloads.SyncStatePayload.ID,
                (payload, context) -> context.client().execute(() -> ClientState.get().update(payload)));

        KeyBinding.Category category = KeyBinding.Category.create(AriseMod.id("abilities"));
        skillKey = KeyBindingHelper.registerKeyBinding(new KeyBinding(
                "key.arise.use_skill", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_R, category));
        summonKey = KeyBindingHelper.registerKeyBinding(new KeyBinding(
                "key.arise.summon_shadow", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_G, category));
        exchangeKey = KeyBindingHelper.registerKeyBinding(new KeyBinding(
                "key.arise.shadow_exchange", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_V, category));

        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            ClientState.get().tick();
            if (client.player == null) {
                return;
            }
            while (skillKey.wasPressed()) {
                sendAction("skill", "mutilate");
            }
            while (summonKey.wasPressed()) {
                sendAction("summon", "");
            }
            while (exchangeKey.wasPressed()) {
                sendAction("skill", "shadow_exchange");
            }
        });

        HudElementRegistry.addLast(AriseMod.id("hud"), new AriseHud());
    }

    private static void sendAction(String action, String arg) {
        if (ClientPlayNetworking.canSend(ArisePayloads.ActionPayload.ID)) {
            ClientPlayNetworking.send(new ArisePayloads.ActionPayload(action, arg));
        }
    }
}
