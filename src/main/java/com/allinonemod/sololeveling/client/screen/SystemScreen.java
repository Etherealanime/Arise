package com.allinonemod.sololeveling.client.screen;

import com.allinonemod.sololeveling.client.state.ClientProgressionState;
import com.allinonemod.sololeveling.network.ClientNetwork;
import com.allinonemod.sololeveling.shadow.ShadowEntry;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.widget.ButtonWidget;
import net.minecraft.client.network.ClientPlayerEntity;
import net.minecraft.text.Text;

import java.util.List;

/**
 * Jinwoo's System tablet screen (client only).
 *
 * <p>Styled with dark translucent panels and glowing cyan/blue accents
 * (#47B8FF). Tabs: Status, Daily Quest, Shadow Army. Stat allocation sends an
 * {@link com.allinonemod.sololeveling.network.ModPayloads.AllocateStatPayload}
 * to the server. Shadow Army list reads from the client-side synced state
 * ({@link ClientProgressionState}) which is kept up to date via S2C payloads.
 */
public class SystemScreen extends Screen {
    private static final int TAB_STATUS = 0;
    private static final int TAB_QUEST = 1;
    private static final int TAB_SHADOWS = 2;

    private int currentTab = TAB_STATUS;

    public SystemScreen() {
        super(Text.literal("§b[SYSTEM] Tablet"));
    }

    @Override
    protected void init() {
        super.init();
        int w = width / 2;
        int y = height / 2 - 40;

        // Tab buttons
        addDrawableChild(ButtonWidget.builder(Text.literal("Status"), btn -> currentTab = TAB_STATUS)
                .dimensions(w - 110, y, 100, 20).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Daily Quest"), btn -> currentTab = TAB_QUEST)
                .dimensions(w - 10, y, 100, 20).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("Shadows"), btn -> currentTab = TAB_SHADOWS)
                .dimensions(w + 90, y, 100, 20).build());

        // Stat allocation buttons (Status tab)
        addDrawableChild(ButtonWidget.builder(Text.literal("+STR"), btn -> allocateStat(0))
                .dimensions(w - 110, y + 50, 40, 20).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("+AGI"), btn -> allocateStat(1))
                .dimensions(w - 60, y + 50, 40, 20).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("+VIT"), btn -> allocateStat(2))
                .dimensions(w - 10, y + 50, 40, 20).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("+INT"), btn -> allocateStat(3))
                .dimensions(w + 40, y + 50, 40, 20).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("+PER"), btn -> allocateStat(4))
                .dimensions(w + 90, y + 50, 40, 20).build());
    }

    private void allocateStat(int statIndex) {
        ClientPlayerEntity player = client.player;
        if (player == null) {
            return;
        }
        // Send C2S payload to allocate the stat point on the server.
        ClientNetwork.sendAllocateStat(statIndex);
    }

    @Override
    public void render(DrawContext context, int mouseX, int mouseY, float delta) {
        context.fillGradient(0, 0, width, height, 0x22101010, 0x44101010);

        // Title
        context.drawCenteredText(textRenderer, Text.literal("§b§l[SYSTEM] HUNTER TABLET"), width / 2, 25, 0x47B8FF);

        ClientPlayerEntity player = client.player;
        if (player == null) {
            super.render(context, mouseX, mouseY, delta);
            return;
        }

        // Read from client-side synced state (populated by S2C payloads).
        ClientProgressionState.PlayerSnapshot snap = ClientProgressionState.getPlayerSnapshot(player.getUuid());
        List<ShadowEntry> army = ClientProgressionState.getShadowArmy(player.getUuid());

        int cx = width / 2;
        int startY = 80;

        switch (currentTab) {
            case TAB_STATUS -> renderStatus(context, cx, startY, snap);
            case TAB_QUEST -> renderQuest(context, cx, startY);
            case TAB_SHADOWS -> renderShadows(context, cx, startY, army);
        }

        context.drawCenteredText(textRenderer, Text.literal("§8Close: ESC  |  §47B8FF Accent"),
                width / 2, height - 30, 0x555555);
        super.render(context, mouseX, mouseY, delta);
    }

    private void renderStatus(DrawContext context, int cx, int y, ClientProgressionState.PlayerSnapshot snap) {
        context.drawCenteredText(textRenderer, Text.literal("§7Level: §6" + snap.level() + " §7| XP: §a" + snap.xp() + "/100"), cx, y, 0xFFFFFF);
        context.drawCenteredText(textRenderer, Text.literal("§7Mana: §b" + snap.mana() + " / " + snap.maxMana()), cx, y + 18, 0xFFFFFF);
        context.drawCenteredText(textRenderer, Text.literal("§7Unspent Points: §e" + snap.unspent()), cx, y + 36, 0xFFFFFF);
        context.drawCenteredText(textRenderer, Text.literal(
                "§7STR: §c" + snap.str()
                        + "  §7AGI: §6" + snap.agi()
                        + "  §7VIT: §a" + snap.vit()
                        + "  §7INT: §b" + snap.int_()
                        + "  §7PER: §d" + snap.per()), cx, y + 60, 0xFFFFFF);
        context.drawCenteredText(textRenderer, Text.literal("§8Click +STAT buttons to spend unspent points."), cx, y + 84, 0x888888);
    }

    private void renderQuest(DrawContext context, int cx, int y) {
        context.drawCenteredText(textRenderer, Text.literal("§a§lDAILY QUEST"), cx, y, 0x47B8FF);
        context.drawCenteredText(textRenderer, Text.literal("§7Sprint: §f0 / 500 blocks"), cx, y + 24, 0xFFFFFF);
        context.drawCenteredText(textRenderer, Text.literal("§7Kills: §f0 / 10 mobs"), cx, y + 42, 0xFFFFFF);
        context.drawCenteredText(textRenderer, Text.literal("§7Training Reps: §f0 / 20"), cx, y + 60, 0xFFFFFF);
        context.drawCenteredText(textRenderer, Text.literal("§cPenalty Zone: fatigue +20 if skipped today."), cx, y + 84, 0xFF5555);
    }

    private void renderShadows(DrawContext context, int cx, int y, List<ShadowEntry> army) {
        context.drawCenteredText(textRenderer, Text.literal("§d§lSHADOW ARMY"), cx, y, 0x47B8FF);
        if (army.isEmpty()) {
            context.drawCenteredText(textRenderer, Text.literal("§7No shadows extracted yet."), cx, y + 24, 0xFFFFFF);
            context.drawCenteredText(textRenderer, Text.literal("§7Defeat ranked bosses and use H to extract."), cx, y + 42, 0x888888);
        } else {
            int yy = y + 24;
            for (ShadowEntry entry : army) {
                String summoned = entry.summoned() ? " §a[SUMMONED]" : " §7[dismissed]";
                context.drawCenteredText(textRenderer, Text.literal(
                        "§7" + entry.rank() + " §6Lv." + entry.level() + " " + entry.entityType() + summoned), cx, yy, 0xFFFFFF);
                yy += 18;
                if (yy > height - 60) {
                    context.drawCenteredText(textRenderer, Text.literal("§7(and more...)"), cx, yy, 0x888888);
                    break;
                }
            }
        }
        context.drawCenteredText(textRenderer, Text.literal("§7Summoned shadows: unlimited."), cx, y + 100, 0x888888);
    }
}
