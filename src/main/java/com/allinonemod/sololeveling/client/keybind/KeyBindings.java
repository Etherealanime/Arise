package com.allinonemod.sololeveling.client.keybind;

import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;

/**
 * Client keybindings for the Solo Leveling system. Registered in
 * {@link com.allinonemod.sololeveling.client.SoloLevelingClient}.
 *
 * <p>Key defaults:
 * <ul>
 *   <li>T - Open System Tablet</li>
 *   <li>G - Summon/Dismiss leading shadow</li>
 *   <li>H - Attempt Shadow Extraction on looked-at corpse</li>
 * </ul>
 */
public class KeyBindings {
    public static final KeyBinding OPEN_TABLET = KeyBindingHelper.registerKeyBinding(
            new KeyBinding("key.allinonemod.open_tablet", InputUtil.Type.KEYSYM,
                    org.lwjgl.glfw.GLFW.GLFW_KEY_T, "category.allinonemod.sololeveling"));
    public static final KeyBinding SUMMON_SHADOW = KeyBindingHelper.registerKeyBinding(
            new KeyBinding("key.allinonemod.summon_shadow", InputUtil.Type.KEYSYM,
                    org.lwjgl.glfw.GLFW.GLFW_KEY_G, "category.allinonemod.sololeveling"));
    public static final KeyBinding EXTRACT_SHADOW = KeyBindingHelper.registerKeyBinding(
            new KeyBinding("key.allinonemod.extract_shadow", InputUtil.Type.KEYSYM,
                    org.lwjgl.glfw.GLFW.GLFW_KEY_H, "category.allinonemod.sololeveling"));

    private KeyBindings() {
    }
}
