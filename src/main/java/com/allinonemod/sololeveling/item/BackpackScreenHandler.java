package com.allinonemod.sololeveling.item;

import com.allinonemod.AllInOneMod;
import net.fabricmc.fabric.api.screenhandler.v1.ScreenHandlerRegistry;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.entity.player.PlayerInventory;
import net.minecraft.inventory.SimpleInventory;
import net.minecraft.item.ItemStack;
import net.minecraft.screen.ScreenHandler;
import net.minecraft.screen.ScreenHandlerType;
import net.minecraft.screen.GenericContainerScreenHandler;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;

/**
 * Screen handler for the System Backpack dimensional storage.
 *
 * <p>Backed by a {@link SimpleInventory} (27 slots) whose contents are
 * persisted to the player entity's persistent NBT under
 * {@code "SoloLevelingBackpack"}. Each player has their own backpack storage.
 *
 * <p>The {@link #TYPE} is registered in {@link AllInOneMod#onInitialize()}.
 */
public class BackpackScreenHandler extends GenericContainerScreenHandler {
    public static ScreenHandlerType<BackpackScreenHandler> TYPE;

    private static final String NBT_BACKPACK = "SoloLevelingBackpack";
    private static final int SIZE = 27;

    private final SimpleInventory inventory;

    public BackpackScreenHandler(int syncId, PlayerInventory playerInventory) {
        this(syncId, playerInventory, new SimpleInventory(SIZE));
    }

    public BackpackScreenHandler(int syncId, PlayerInventory playerInventory, SimpleInventory inventory) {
        super(TYPE, syncId, playerInventory, inventory, 3);
        this.inventory = inventory;
    }

    /** Load backpack contents from the player's persistent NBT. */
    public static void loadFromNbt(PlayerEntity player, SimpleInventory inventory) {
        net.minecraft.nbt.NbtCompound tag = player.getAttached(AllInOneMod.PLAYER_DATA_ATTACHMENT);
        if (!tag.contains(NBT_BACKPACK)) {
            return;
        }
        net.minecraft.nbt.NbtCompound invNbt = tag.getCompoundOrEmpty(NBT_BACKPACK);
        net.minecraft.nbt.NbtList list = invNbt.getListOrEmpty("Items");
        for (int i = 0; i < list.size() && i < SIZE; i++) {
            net.minecraft.nbt.NbtCompound slotNbt = list.getCompound(i);
            int slot = slotNbt.getByte("Slot", (byte) 0);
            if (slot >= 0 && slot < SIZE) {
                inventory.setStack(slot, ItemStack.fromNbt(slotNbt));
            }
        }
    }

    /** Save backpack contents to the player's persistent NBT. */
    public static void saveToNbt(PlayerEntity player, SimpleInventory inventory) {
        net.minecraft.nbt.NbtCompound tag = player.getAttached(AllInOneMod.PLAYER_DATA_ATTACHMENT);
        net.minecraft.nbt.NbtCompound invNbt = new net.minecraft.nbt.NbtCompound();
        net.minecraft.nbt.NbtList list = new net.minecraft.nbt.NbtList();
        for (int i = 0; i < SIZE; i++) {
            ItemStack stack = inventory.getStack(i);
            if (!stack.isEmpty()) {
                net.minecraft.nbt.NbtCompound slotNbt = stack.writeNbt(new net.minecraft.nbt.NbtCompound());
                slotNbt.putByte("Slot", (byte) i);
                list.add(slotNbt);
            }
        }
        invNbt.put("Items", list);
        tag.put(NBT_BACKPACK, invNbt);
    }

    @Override
    public void onClosed(PlayerEntity player) {
        super.onClosed(player);
        saveToNbt(player, inventory);
    }

    /**
     * Register the screen handler type. Call once from mod init.
     */
    public static void register() {
        TYPE = ScreenHandlerRegistry.registerSimple(
                Identifier.of(AllInOneMod.MOD_ID, "backpack"),
                (syncId, playerInventory) -> new BackpackScreenHandler(syncId, playerInventory)
        );
    }
}
