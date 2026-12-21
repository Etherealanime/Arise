package com.allinonemod.sololeveling.dungeon;

import com.allinonemod.sololeveling.item.DungeonKeyItem;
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

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Dungeon Gate block (E–S Rank). Right-clicking a gate attempts to enter an
 * instanced dungeon room managed by {@link DungeonManager}.
 *
 * <p>Lifecycle enforced server-side:
 * <ul>
 *   <li>Key consumption on unlock (matching rank key required)</li>
 *   <li>Wave/spawn spawning via DungeonManager</li>
 *   <li>Boss-clear unlocks exit</li>
 *   <li>Exit teleport + cleanup on death/disconnect/completion</li>
 * </ul>
 */
public class DungeonGateBlock extends Block {
    private static final Logger LOGGER = LoggerFactory.getLogger("allinonemod");
    private final Rank rank;

    /** Per-player dungeon state: UUID -> {rank, bossCleared}. */
    private static final Map<UUID, DungeonState> DUNGEON_STATE = new ConcurrentHashMap<>();

    public record DungeonState(Rank rank, boolean bossCleared) {
        public DungeonState(Rank rank) {
            this(rank, false);
        }
    }

    public enum Rank { E, D, C, B, A, S }

    public DungeonGateBlock(Settings settings, Rank rank) {
        super(settings);
        this.rank = rank;
    }

    public Rank getGateRank() {
        return rank;
    }

    /** Returns the player's current dungeon state, or null if not in a dungeon. */
    public static DungeonState getDungeonState(PlayerEntity player) {
        return DUNGEON_STATE.get(player.getUuid());
    }

    /** Marks the player as having cleared the boss in their current dungeon. */
    public static void markBossCleared(PlayerEntity player) {
        DungeonState state = DUNGEON_STATE.get(player.getUuid());
        if (state != null && !state.bossCleared()) {
            DUNGEON_STATE.put(player.getUuid(), new DungeonState(state.rank(), true));
            player.sendMessage(Text.literal("§a[DUNGEON] Boss cleared! Exit unlocked."));
        }
    }

    /** Removes the player's dungeon state (exit). */
    public static void exitDungeon(PlayerEntity player) {
        DUNGEON_STATE.remove(player.getUuid());
        player.sendMessage(Text.literal("§b[DUNGEON] Exited dungeon."));
    }

    @Override
    protected ActionResult useOnBlock(BlockState state, World world, BlockPos pos,
                                      PlayerEntity player, Hand hand, BlockHitResult hit) {
        ItemStack stack = player.getStackInHand(hand);

        if (world.isClient) {
            if (stack.getItem() instanceof DungeonKeyItem key) {
                if (key.getKeyRank() == rank) {
                    player.sendMessage(Text.literal("§a[SYSTEM] Right-click to enter " + rank + " Gate."));
                } else {
                    player.sendMessage(Text.literal("§7[SYSTEM] Wrong-rank key for this " + rank + " Gate."));
                }
            } else if (DUNGEON_STATE.containsKey(player.getUuid())) {
                player.sendMessage(Text.literal("§a[SYSTEM] Right-click to exit dungeon."));
            } else {
                player.sendMessage(Text.literal("§7[SYSTEM] A " + rank + " Gate — requires a matching Dungeon Key."));
            }
            return ActionResult.SUCCESS;
        }

        DungeonState current = DUNGEON_STATE.get(player.getUuid());

        // Already in a dungeon — right-click to exit (only if boss cleared)
        if (current != null) {
            if (current.bossCleared()) {
                exitDungeon(player);
                com.allinonemod.sololeveling.dungeon.DungeonManager.exit((net.minecraft.server.network.ServerPlayerEntity) player);
                return ActionResult.SUCCESS;
            } else {
                player.sendMessage(Text.literal("§c[DUNGEON] Boss not yet cleared. Defeat the boss to unlock the exit."));
                return ActionResult.FAIL;
            }
        }

        // Not in a dungeon — attempt entry
        if (!(stack.getItem() instanceof DungeonKeyItem key)) {
            player.sendMessage(Text.literal("§7[SYSTEM] A " + rank + " Gate — requires a matching Dungeon Key."));
            return ActionResult.PASS;
        }

        if (key.getKeyRank() != rank) {
            player.sendMessage(Text.literal("§c[SYSTEM] Wrong-rank key for this " + rank + " Gate."));
            return ActionResult.FAIL;
        }

        // Consume the key and enter via DungeonManager (full lifecycle).
        stack.decrement(1);
        DUNGEON_STATE.put(player.getUuid(), new DungeonState(rank));
        boolean entered = com.allinonemod.sololeveling.dungeon.DungeonManager.enter(
                (net.minecraft.server.network.ServerPlayerEntity) player, rank);
        if (!entered) {
            // Rollback state if entry failed
            DUNGEON_STATE.remove(player.getUuid());
            stack.increment(1);
            player.sendMessage(Text.literal("§c[DUNGEON] Failed to enter dungeon."));
            return ActionResult.FAIL;
        }
        player.sendMessage(Text.literal("§b[SYSTEM] Entering " + rank + "-Rank Dungeon Gate."));
        player.sendMessage(Text.literal("§7[DUNGEON] Defeat the boss to unlock the exit, then right-click the gate again to leave."));
        return ActionResult.SUCCESS;
    }
}
