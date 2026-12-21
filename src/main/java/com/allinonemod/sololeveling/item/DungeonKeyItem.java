package com.allinonemod.sololeveling.item;

import com.allinonemod.sololeveling.dungeon.DungeonGateBlock;
import net.minecraft.item.Item;

/**
 * Consumable key used to open {@link DungeonGateBlock} gates. Consumed on use.
 */
public class DungeonKeyItem extends Item {
    private final DungeonGateBlock.Rank keyRank;

    public DungeonKeyItem(Settings settings, DungeonGateBlock.Rank keyRank) {
        super(settings);
        this.keyRank = keyRank;
    }

    public DungeonGateBlock.Rank getKeyRank() {
        return keyRank;
    }
}
