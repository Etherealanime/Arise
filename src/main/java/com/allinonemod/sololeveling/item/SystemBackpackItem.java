package com.allinonemod.sololeveling.item;

import net.minecraft.item.Item;

/**
 * Dimensional / System Backpack item. Right-clicking opens a persistent extra
 * inventory (storage backing stubbed; a teammate wires the screen handler +
 * NBT storage per player UUID).
 */
public class SystemBackpackItem extends Item {
    public SystemBackpackItem(Settings settings) {
        super(settings.maxCount(1));
    }
}
