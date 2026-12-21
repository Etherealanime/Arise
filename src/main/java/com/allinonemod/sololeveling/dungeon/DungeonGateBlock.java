package com.allinonemod.sololeveling.dungeon;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Hand;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.World;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Dungeon Gate block (E–S Rank). Right-clicking a gate attempts to teleport the
 * player into an instanced dungeon room.
 *
 * <p>Full instanced dungeon generation (structure templates, wave rooms, boss
 * room, exit lock until cleared) is stubbed here and should be wired to a
 * world-generation / teleportation system by a teammate. The block enforces
 * that the player holds a {@link com.allinonemod.sololeveling.item.DungeonKeyItem}
 * matching the gate's rank.
 */
public class DungeonGateBlock extends Block {
    private static final Logger LOGGER = LoggerFactory.getLogger("allinonemod");
    private final Rank rank;

    public enum Rank { E, D, C, B, A, S }

    public DungeonGateBlock(Settings settings, Rank rank) {
        super(settings);
        this.rank = rank;
    }

    public Rank getGateRank() {
        return rank;
    }

    @Override
    protected ActionResult useOnBlock(BlockState state, World world, BlockPos pos,
                                      PlayerEntity player, Hand hand, BlockHitResult hit) {
        ItemStack stack = player.getStackInHand(hand);
        if (!world.isClient && stack.getItem() instanceof com.allinonemod.sololeveling.item.DungeonKeyItem key) {
            if (key.getKeyRank() != rank) {
                player.sendMessage(Text.literal("§c[SYSTEM] Wrong-rank key for this " + rank + " Gate."));
                return ActionResult.FAIL;
            }
            // TODO: teleport player to instanced dungeon; consume key; lock exit until boss cleared.
            player.sendMessage(Text.literal("§b[SYSTEM] Entering " + rank + "-Rank Dungeon Gate (stub)."));
            stack.decrement(1);
            return ActionResult.SUCCESS;
        }
        player.sendMessage(Text.literal("§7[SYSTEM] A " + rank + " Gate — requires a matching Dungeon Key."));
        return ActionResult.PASS;
    }
}
