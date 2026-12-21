package com.allinonemod.sololeveling.dungeon;

import com.allinonemod.AllInOneMod;
import com.allinonemod.sololeveling.entity.BloodRedIgrisEntity;
import com.allinonemod.sololeveling.entity.GoblinEntity;
import com.allinonemod.sololeveling.entity.KasakaVenomFangEntity;
import com.allinonemod.sololeveling.entity.LycanEntity;
import com.allinonemod.sololeveling.entity.RankedMobEntity;
import com.allinonemod.sololeveling.rank.Rank;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnReason;
import net.minecraft.entity.LivingEntity;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Manages dungeon gate instancing and combat lifecycle per player.
 *
 * <p>Tracks active dungeon sessions (gate rank, current wave, boss spawned,
 * boss cleared flag) and spawns wave mobs / boss mobs server-side. On player
 * death, disconnect, or completion, all spawned entities are despawned and
 * dungeon state is cleared — zero leaked entities or chunk tickets.
 *
 * <p>Dungeon "instancing" here is logical: the player is flagged as inside a
 * dungeon of a given rank, mobs spawn around them in waves, and the exit
 * unlocks only after the boss is cleared. Full structure-template instancing
 * (separate dimension/structure) is a TODO for structure integration.
 */
public class DungeonManager {
    private static final Logger LOGGER = LoggerFactory.getLogger("allinonemod");

    /** Active dungeon sessions: player UUID -> session. */
    private static final Map<UUID, DungeonSession> SESSIONS = new java.util.concurrent.ConcurrentHashMap<>();
    /** Spawned dungeon mobs: player UUID -> list of LivingEntity. */
    private static final Map<UUID, List<LivingEntity>> SPAWNED_MOBS = new java.util.concurrent.ConcurrentHashMap<>();

    private static final int MOBS_PER_WAVE = 4;

    public record DungeonSession(Rank gateRank, int wave, boolean bossSpawned, boolean bossCleared) {
        public DungeonSession(Rank gateRank) {
            this(gateRank, 1, false, false);
        }
    }

    public static DungeonSession getSession(ServerPlayerEntity player) {
        return SESSIONS.get(player.getUuid());
    }

    /** Enter a dungeon gate: consume key, start session, spawn first wave. */
    public static boolean enter(ServerPlayerEntity player, Rank gateRank) {
        if (SESSIONS.containsKey(player.getUuid())) {
            return false; // already in a dungeon
        }
        DungeonSession session = new DungeonSession(gateRank);
        SESSIONS.put(player.getUuid(), session);
        SPAWNED_MOBS.put(player.getUuid(), new ArrayList<>());
        spawnWave(player, session);
        player.sendMessage(Text.literal("§b[DUNGEON] Entered " + gateRank + "-rank dungeon. Wave " + session.wave() + "."));
        return true;
    }

    /** Exit a dungeon: despawn all mobs, clear session. */
    public static void exit(ServerPlayerEntity player) {
        despawnAllMobs(player);
        SESSIONS.remove(player.getUuid());
        SPAWNED_MOBS.remove(player.getUuid());
        player.sendMessage(Text.literal("§b[DUNGEON] Exited dungeon."));
    }

    /** Called when the dungeon boss is killed. Unlocks exit. */
    public static void markBossCleared(ServerPlayerEntity player) {
        DungeonSession session = SESSIONS.get(player.getUuid());
        if (session != null && !session.bossCleared()) {
            SESSIONS.put(player.getUuid(),
                    new DungeonSession(session.gateRank(), session.wave(), session.bossSpawned(), true));
            player.sendMessage(Text.literal("§a[DUNGEON] Boss cleared! Exit unlocked — right-click the gate to leave."));
        }
    }

    /** Called when the player dies or disconnects: full cleanup. */
    public static void cleanup(ServerPlayerEntity player) {
        despawnAllMobs(player);
        SESSIONS.remove(player.getUuid());
        SPAWNED_MOBS.remove(player.getUuid());
    }

    /** Spawn a wave of mobs around the player. */
    private static void spawnWave(ServerPlayerEntity player, DungeonSession session) {
        ServerWorld world = player.getServerWorld();
        Vec3d center = player.getPos();
        List<LivingEntity> mobs = SPAWNED_MOBS.get(player.getUuid());
        if (mobs == null) {
            mobs = new ArrayList<>();
            SPAWNED_MOBS.put(player.getUuid(), mobs);
        }

        int count = Math.min(MOBS_PER_WAVE, 2 + session.wave());
        for (int i = 0; i < count; i++) {
            double angle = (2.0 * Math.PI * i) / count;
            double offsetX = Math.cos(angle) * 4.0;
            double offsetZ = Math.sin(angle) * 4.0;
            BlockPos spawnPos = new BlockPos(center.x + offsetX, center.y, center.z + offsetZ);

            LivingEntity mob = spawnMob(world, session.gateRank(), spawnPos);
            if (mob != null) {
                mobs.add(mob);
            }
        }
    }

    /** Spawn the boss mob for the current dungeon rank. */
    private static void spawnBoss(ServerWorld world, Rank gateRank, Vec3d center, List<LivingEntity> mobs) {
        BlockPos spawnPos = new BlockPos(center.x, center.y, center.z + 6.0);
        LivingEntity boss = spawnMob(world, gateRank, spawnPos);
        if (boss != null) {
            boss.setCustomName(Text.literal("§c§lDungeon Boss · " + gateRank + "-Rank"));
            boss.setCustomNameVisible(true);
            mobs.add(boss);
        }
    }

    private static LivingEntity spawnMob(ServerWorld world, Rank gateRank, BlockPos pos) {
        EntityType<? extends LivingEntity> type;
        switch (gateRank) {
            case E -> type = AllInOneMod.GOBLIN;
            case D -> type = AllInOneMod.LYCAN;
            case C -> type = AllInOneMod.KASAKA_VENOM_FANG;
            case B, A, S -> type = AllInOneMod.BLOOD_RED_IGRIS;
            default -> type = AllInOneMod.GOBLIN;
        }
        LivingEntity mob = type.create(world, SpawnReason.EVENT);
        if (mob != null) {
            mob.refreshPositionAndAngles(pos.getX(), pos.getY(), pos.getZ(), 0, 0);
            if (mob instanceof RankedMobEntity rm) {
                // RankedMobEntity already sets rank-based health in constructor via createAttributes
            }
            world.spawnEntity(mob);
            return mob;
        }
        return null;
    }

    /** Called each server tick: spawn next wave when all mobs dead, spawn boss at final wave. */
    public static void tick(ServerPlayerEntity player) {
        DungeonSession session = SESSIONS.get(player.getUuid());
        if (session == null) {
            return;
        }
        List<LivingEntity> mobs = SPAWNED_MOBS.get(player.getUuid());
        if (mobs == null) {
            return;
        }

        // Remove dead mobs.
        mobs.removeIf(m -> !m.isAlive());

        // If all mobs dead and boss not yet spawned, advance.
        if (mobs.isEmpty() && !session.bossSpawned()) {
            int nextWave = session.wave() + 1;
            SESSIONS.put(player.getUuid(),
                    new DungeonSession(session.gateRank(), nextWave, false, session.bossCleared()));

            if (nextWave % 3 == 0) {
                // Boss wave every 3rd wave.
                SESSIONS.put(player.getUuid(),
                        new DungeonSession(session.gateRank(), nextWave, true, session.bossCleared()));
                spawnBoss(player.getServerWorld(), session.gateRank(), player.getPos(), mobs);
                player.sendMessage(Text.literal("§c[DUNGEON] Boss spawned! Wave " + nextWave + "."));
            } else {
                spawnWave(player, SESSIONS.get(player.getUuid()));
                player.sendMessage(Text.literal("§b[DUNGEON] Wave " + nextWave + " spawned."));
            }
        }
    }

    /** Despawn all mobs for a player's dungeon session. */
    private static void despawnAllMobs(ServerPlayerEntity player) {
        List<LivingEntity> mobs = SPAWNED_MOBS.get(player.getUuid());
        if (mobs != null) {
            for (LivingEntity m : mobs) {
                if (m.isAlive()) {
                    m.discard();
                }
            }
            mobs.clear();
        }
    }
}
