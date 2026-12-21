package com.allinonemod.sololeveling.client.screen;

import com.allinonemod.AllInOneMod;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.text.Text;

/**
 * Jinwoo's System tablet screen (client only).
 *
 * <p>Styled with dark translucent panels and glowing cyan/blue accents
 * (#47B8FF). Currently a stub that lists the planned tabs; a teammate fills in
 * the real Status / Daily Quest / Shadow Army layouts and Blender-sourced
 * textures.
 */
public class SystemScreen extends Screen {
    public SystemScreen() {
        super(Text.literal("§b[SYSTEM] Tablet"));
    }

    @Override
    protected void init() {
        super.init();
        // TODO: add tab buttons (Status, Daily Quest, Shadow Army) and slot widgets.
    }

    @Override
    public void render(DrawContext context, int mouseX, int mouseY, float delta) {
        context.fillGradient(0, 0, context.getScaledWindowWidth(), context.getScaledWindowHeight(),
                0x22101010, 0x44101010);
        context.drawCenteredText(textRenderer, Text.literal("§b§l[SYSTEM] HUNTER TABLET"),
                context.getScaledWindowWidth() / 2, 40, 0x47B8FF);
        context.drawCenteredText(textRenderer, Text.literal("§7Tabs: Status  |  Daily Quest  |  Shadow Army"),
                context.getScaledWindowWidth() / 2, 60, 0xAAAAAA);
        context.drawCenteredText(textRenderer, Text.literal("§8(Stub UI — Blender assets pending)"),
                context.getScaledWindowWidth() / 2, context.getScaledWindowHeight() - 30, 0x555555);
        super.render(context, mouseX, mouseY, delta);
    }
}
