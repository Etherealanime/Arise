package com.allinonemod.sololeveling.item;

import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.entity.player.PlayerInventory;
import net.minecraft.inventory.SimpleInventory;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.screen.NamedScreenHandlerFactory;
import net.minecraft.screen.ScreenHandler;
import net.minecraft.text.Text;
import net.minecraft.util.Hand;
import net.minecraft.util.TypedActionResult;
import net.minecraft.world.World;

/**
 * Dimensional / System Backpack item. Right-clicking opens a persistent extra
 * inventory (27 slots) backed by {@link BackpackScreenHandler} and NBT.
 */
public class SystemBackpackItem extends Item {
    public SystemBackpackItem(Settings settings) {
        super(settings.maxCount(1));
    }

    @Override
    public TypedActionResult<ItemStack> use(World world, PlayerEntity player, Hand hand) {
        ItemStack stack = player.getStackInHand(hand);
        if (!world.getEntityWorld().isClient && BackpackScreenHandler.TYPE != null) {
            SimpleInventory inventory = new SimpleInventory(27);
            BackpackScreenHandler.loadFromNbt(player, inventory);
            player.openHandledScreen(new NamedScreenHandlerFactory() {
                @Override
                public ScreenHandler createMenu(int syncId, PlayerInventory playerInventory, PlayerEntity playerEntity) {
                    return new BackpackScreenHandler(syncId, playerInventory, inventory);
                }

                @Override
                public Text getDisplayName() {
                    return Text.literal("System Backpack");
                }
            });
        }
        return TypedActionResult.success(stack);
    }
}
