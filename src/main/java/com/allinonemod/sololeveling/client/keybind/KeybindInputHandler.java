package com.allinonemod.sololeveling.client.keybind;

import com.allinonemod.AllInOneMod;
import com.allinonemod.sololeveling.client.screen.SystemScreen;
import com.allinonemod.sololeveling.network.ModPayloads;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import net.minecraft.util.math.Vec3d;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.hit.EntityHitResult;
import net.minecraft.entity.Entity;

/**
 * Client-side keybind input handler for Solo Leveling.
 *
 * <p>Registers a client tick listener that checks keybind presses and sends
 * the appropriate C2S payload to the server.
 *
 * <p>Keys: T = open tablet, G = summon/dismiss shadow, H = extract shadow
 * from looked-at corpse.
 */
public final class KeybindInputHandler {
    private static boolean tabletPressed;
    private static boolean summonPressed;
    private static boolean extractPressed;

    public static void register() {
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            handleTablet(client);
            handleSummon(client);
            handleExtract(client);
        });
    }

    private static void handleTablet(MinecraftClient client) {
        boolean pressed = KeyBindings.OPEN_TABLET.isPressed();
        if (pressed && !tabletPressed) {
            // Send C2S payload to notify server, then open screen client-side.
            ClientPlayNetworking.send(new ModPayloads.OpenTabletPayload());
            if (client.player != null) {
                client.setScreen(new com.allinonemod.sololeveling.client.screen.SystemScreen());
            }
        }
        tabletPressed = pressed;
    }

    private static void handleSummon(MinecraftClient client) {
        boolean pressed = KeyBindings.SUMMON_SHADOW.isPressed();
        if (pressed && !summonPressed) {
            if (client.player != null) {
                // TODO: send the currently selected shadow UUID from UI state.
                // For now, summon/dismiss is handled entirely by the System Screen.
            }
        }
        summonPressed = pressed;
    }

    private static void handleExtract(MinecraftClient client) {
        boolean pressed = KeyBindings.EXTRACT_SHADOW.isPressed();
        if (pressed && !extractPressed) {
            if (client.player != null) {
                HitResult hit = client.crosshairTarget;
                if (hit instanceof EntityHitResult ehr) {
                    Entity entity = ehr.getEntity();
                    if (entity.getType() == AllInOneMod.SHADOW_CORPSE) {
                        Vec3d pos = new Vec3d(entity.getX(), entity.getY(), entity.getZ());
                        ClientPlayNetworking.send(new ModPayloads.ExtractShadowPayload(
                                (int) pos.x, (int) pos.y, (int) pos.z));
                    }
                }
            }
        }
        extractPressed = pressed;
    }

    private KeybindInputHandler() {
    }
}
