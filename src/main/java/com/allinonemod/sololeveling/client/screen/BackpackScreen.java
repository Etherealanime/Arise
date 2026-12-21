package com.allinonemod.sololeveling.client.screen;

import com.allinonemod.AllInOneMod;
import com.allinonemod.sololeveling.item.BackpackScreenHandler;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.HandledScreen;
import net.minecraft.client.gui.widget.ButtonWidget;
import net.minecraft.client.network.ClientPlayerEntity;
import net.minecraft.entity.player.PlayerInventory;
import net.minecraft.item.ItemStack;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;

/**
 * Client GUI screen for the System Backpack dimensional storage.
 *
 * <p>Renders a 27-slot backpack inventory backed by {@link BackpackScreenHandler}.
 * Registered via {@code HandledScreens.register} in {@link SoloLevelingClient}.
 *
 * <p>Client-only: extends {@link HandledScreen}, never loaded on a dedicated server.
 */
public class BackpackScreen extends HandledScreen<BackpackScreenHandler> {
    private static final Identifier BACKGROUND_TEXTURE =
            Identifier.of(AllInOneMod.MOD_ID, "textures/gui/backpack.png");

    public BackpackScreen(BackpackScreenHandler handler, PlayerInventory inventory, Text title) {
        super(handler, inventory, title);
        this.backgroundWidth = 176;
        // 180px accommodates 3 container rows + 3 player-inventory rows + hotbar
        // within the 256x256 backpack.png texture.
        this.backgroundHeight = 180;
    }

    @Override
    protected void init() {
        super.init();
        // Close button
        addDrawableChild(ButtonWidget.builder(Text.literal("Close"), btn -> client.player.closeScreen())
                .dimensions(width - 100, height - 30, 80, 20).build());
    }

    @Override
    protected void drawBackground(DrawContext context, float delta, int mouseX, int mouseY) {
        int x = (width - backgroundWidth) / 2;
        int y = (height - backgroundHeight) / 2;
        context.drawTexture(BACKGROUND_TEXTURE, x, y, 0, 0, backgroundWidth, backgroundHeight);
    }

    @Override
    public void render(DrawContext context, int mouseX, int mouseY, float delta) {
        renderBackground(context, mouseX, mouseY, delta);
        super.render(context, mouseX, mouseY, delta);
        drawMouseoverTooltip(context, mouseX, mouseY);
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
