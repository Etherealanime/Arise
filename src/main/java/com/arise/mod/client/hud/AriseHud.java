package com.arise.mod.client.hud;

import com.arise.mod.AriseMod;
import net.minecraft.client.gl.RenderPipelines;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElement;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.font.TextRenderer;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.render.RenderTickCounter;
import net.minecraft.util.Identifier;

import java.util.Locale;

/**
 * Arise system HUD: a compact status panel in the top-left corner built from
 * the original template textures {@code textures/ui/sl_hud_panel.png} and
 * {@code textures/ui/sl_hud_divider.png}. Reads cached {@link ClientState}
 * fields only; no JNI, no JSON parsing and no per-frame allocations other
 * than the short strings drawn.
 *
 * <p>Cooldown legend: {@code M} Mutilate, {@code R} Ruler's Authority,
 * {@code D} Domain of the Monarch, {@code G} Dagger Rush, {@code S} Shadow
 * Exchange, {@code B} Bloodlust.
 */
public final class AriseHud implements HudElement {
    private static final Identifier PANEL = AriseMod.id("textures/ui/sl_hud_panel.png");
    private static final Identifier DIVIDER = AriseMod.id("textures/ui/sl_hud_divider.png");
    private static final int PANEL_WIDTH = 128;
    private static final int PANEL_HEIGHT = 64;
    private static final int COLOR_TITLE = 0x6FD8FF;
    private static final int COLOR_TEXT = 0xE8F6FF;
    private static final int COLOR_MUTED = 0x9FB6C8;
    private static final int COLOR_WARN = 0xFF6B6B;
    private static final String[] SKILL_SHORT = {"M", "R", "D", "G", "S", "B"};
    private static final float TICKS_PER_SECOND = 20.0f;

    @Override
    public void render(DrawContext context, RenderTickCounter tickCounter) {
        MinecraftClient client = MinecraftClient.getInstance();
        if (client == null || client.player == null || client.options.hudHidden) {
            return;
        }
        ClientState state = ClientState.get();
        if (!state.isSynced()) {
            return;
        }
        TextRenderer text = client.textRenderer;
        int x = 4;
        int y = 4;
        context.drawTexture(RenderPipelines.GUI_TEXTURED, PANEL, x, y, 0.0f, 0.0f,
                PANEL_WIDTH, PANEL_HEIGHT, PANEL_WIDTH, PANEL_HEIGHT);
        context.drawTexture(RenderPipelines.GUI_TEXTURED, DIVIDER, x, y + 1, 0.0f, 0.0f,
                PANEL_WIDTH, 4, PANEL_WIDTH, 4);

        int tx = x + 8;
        int ty = y + 8;
        context.drawTextWithShadow(text, "ARISE  Lv." + state.level(), tx, ty, COLOR_TITLE);
        context.drawTextWithShadow(text, "XP " + state.xp() + "/" + state.threshold(), tx, ty + 11, COLOR_TEXT);
        context.drawTextWithShadow(text, "Shadows " + state.shadows() + "/" + state.shadowCap(), tx, ty + 21, COLOR_TEXT);
        context.drawTextWithShadow(text, "MP " + state.mana() + "/" + state.maxMana(), tx, ty + 31, COLOR_TEXT);

        if (!state.nativeLoaded()) {
            context.drawTextWithShadow(text, "arise_core offline (degraded)", tx, ty + 43, COLOR_WARN);
            return;
        }
        context.drawTextWithShadow(text, cooldownLine(state, 0), tx, ty + 42, COLOR_MUTED);
        context.drawTextWithShadow(text, cooldownLine(state, 3), tx, ty + 52, COLOR_MUTED);
    }

    private static String cooldownLine(ClientState state, int start) {
        StringBuilder line = new StringBuilder(30);
        for (int i = start; i < start + 3 && i < ClientState.skillCount(); i++) {
            if (i > start) {
                line.append(' ');
            }
            line.append(SKILL_SHORT[i]).append(':');
            int ticks = state.cooldownTicks(i);
            if (ticks <= 0) {
                line.append("--");
            } else {
                line.append(String.format(Locale.ROOT, "%.1f", ticks / TICKS_PER_SECOND));
            }
        }
        return line.toString();
    }
}
