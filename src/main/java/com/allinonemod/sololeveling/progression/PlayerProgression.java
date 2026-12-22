package com.allinonemod.sololeveling.progression;

import com.allinonemod.sololeveling.shadow.ShadowArmy;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.text.Text;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Jinwoo's System per-player progression: level, XP, stats, unspent points,
 * fatigue and the shadow army reference.
 *
 * <p>Runtime state lives in static maps keyed by player UUID. Persistence
 * (NBT load/save on login/logout) is provided via {@link #load} /
 * {@link #save} and should be wired to Fabric {@code ServerPlayerEvents}.
 */
public class PlayerProgression {
    private static final Logger LOGGER = LoggerFactory.getLogger("allinonemod");

    // Base stats: STR / AGI / VIT / INT / PER
    private static final Map<UUID, Integer> LEVEL = new java.util.concurrent.ConcurrentHashMap<>();
    private static final Map<UUID, Long> XP = new java.util.concurrent.ConcurrentHashMap<>();
    private static final Map<UUID, Integer> UNSPENT = new java.util.concurrent.ConcurrentHashMap<>();
    private static final Map<UUID, int[]> STATS = new java.util.concurrent.ConcurrentHashMap<>();
    private static final Map<UUID, Integer> FATIGUE = new java.util.concurrent.ConcurrentHashMap<>();
    private static final Map<UUID, Integer> MANA = new java.util.concurrent.ConcurrentHashMap<>();
    private static final Map<UUID, Integer> MANA_MAX = new java.util.concurrent.ConcurrentHashMap<>();

    private static final int[] STAT_ORDER = {0, 1, 2, 3, 4}; // STR, AGI, VIT, INT, PER
    private static final String[] STAT_NAMES = {"STR", "AGI", "VIT", "INT", "PER"};
    private static final int MAX_LEVEL = 100;
    private static final long XP_PER_LEVEL = 100;
    private static final int BASE_MANA_MAX = 100;

    static {
        for (UUID dummy : new UUID[0]) { /* no-op */ }
    }

    public static int getLevel(ServerPlayerEntity player) {
        return LEVEL.computeIfAbsent(player.getUuid(), k -> 1);
    }

    public static int getLevel(UUID uuid) {
        return LEVEL.getOrDefault(uuid, 1);
    }

    public static long getXp(ServerPlayerEntity player) {
        return XP.getOrDefault(player.getUuid(), 0L);
    }

    public static long getXp(UUID uuid) {
        return XP.getOrDefault(uuid, 0L);
    }

    public static int getUnspent(ServerPlayerEntity player) {
        return UNSPENT.getOrDefault(player.getUuid(), 0);
    }

    public static int getUnspent(UUID uuid) {
        return UNSPENT.getOrDefault(uuid, 0);
    }

    public static int getStat(ServerPlayerEntity player, int index) {
        return STATS.computeIfAbsent(player.getUuid(), k -> new int[5])[index];
    }

    public static int getStat(UUID uuid, int index) {
        int[] stats = STATS.getOrDefault(uuid, new int[5]);
        return stats[index];
    }

    public static int getFatigue(ServerPlayerEntity player) {
        return FATIGUE.getOrDefault(player.getUuid(), 0);
    }

    public static int getFatigue(UUID uuid) {
        return FATIGUE.getOrDefault(uuid, 0);
    }

    public static int getMana(ServerPlayerEntity player) {
        return MANA.getOrDefault(player.getUuid(), getManaMax(player));
    }

    public static int getMana(UUID uuid) {
        return MANA.getOrDefault(uuid, getManaMax(uuid));
    }

    public static int getManaMax(ServerPlayerEntity player) {
        return MANA_MAX.getOrDefault(player.getUuid(), BASE_MANA_MAX);
    }

    public static int getManaMax(UUID uuid) {
        return MANA_MAX.getOrDefault(uuid, BASE_MANA_MAX);
    }

    public static void setMana(ServerPlayerEntity player, int mana) {
        MANA.put(player.getUuid(), Math.max(0, Math.min(mana, getManaMax(player))));
    }

    public static boolean consumeMana(ServerPlayerEntity player, int amount) {
        if (getMana(player) >= amount) {
            MANA.merge(player.getUuid(), -amount, Integer::sum);
            return true;
        }
        return false;
    }

    public static void restoreMana(ServerPlayerEntity player, int amount) {
        MANA.merge(player.getUuid(), amount, Math::min); // cap at max via setMana below
        int current = getMana(player);
        int max = getManaMax(player);
        if (current > max) MANA.put(player.getUuid(), max);
    }

    public static String statName(int index) {
        return STAT_NAMES[index];
    }

    /** Add XP, handle level-ups and grant unspent stat points. Returns true if level changed. */
    public static boolean addXp(ServerPlayerEntity player, long amount) {
        UUID id = player.getUuid();
        int lv = getLevel(player);
        long xp = getXp(player) + amount;
        boolean leveled = false;
        while (lv < MAX_LEVEL && xp >= XP_PER_LEVEL) {
            xp -= XP_PER_LEVEL;
            lv++;
            leveled = true;
            UNSPENT.merge(id, 3, Integer::sum); // 3 stat points per level
            player.sendMessage(Text.literal("§b[SYSTEM] §6§lLEVEL UP! §r§eYou are now Level " + lv + "! §7(+3 stat points)"));
            ShadowArmy.getArmy(player); // ensure army initialised
        }
        LEVEL.put(id, lv);
        XP.put(id, xp);
        return leveled;
    }

    public static void addKillXp(ServerPlayerEntity player, int rankTier) {
        addXp(player, rankTier * 5L);
    }

    /** Spend one unspent point on the given stat index (0=STR..4=PER). */
    public static boolean spendPoint(ServerPlayerEntity player, int statIndex) {
        UUID id = player.getUuid();
        if (getUnspent(player) <= 0 || statIndex < 0 || statIndex >= 5) {
            return false;
        }
        int[] stats = STATS.computeIfAbsent(id, k -> new int[5]);
        stats[statIndex]++;
        UNSPENT.merge(id, -1, Integer::sum);
        return true;
    }

    /** Called daily / on login to reset fatigue. */
    public static void resetFatigue(ServerPlayerEntity player) {
        FATIGUE.put(player.getUuid(), 0);
    }

    public static void addFatigue(ServerPlayerEntity player, int amount) {
        FATIGUE.merge(player.getUuid(), amount, Integer::sum);
    }

    public static int getMaxFatigue() {
        return 100;
    }

    /* ---------------- NBT persistence ---------------- */

    private static final String NBT_LEVEL = "SoloLeveling_Level";
    private static final String NBT_XP = "SoloLeveling_Xp";
    private static final String NBT_UNSPENT = "SoloLeveling_Unspent";
    private static final String NBT_STATS = "SoloLeveling_Stats";
    private static final String NBT_FATIGUE = "SoloLeveling_Fatigue";
    private static final String NBT_MANA = "SoloLeveling_Mana";
    private static final String NBT_MANA_MAX = "SoloLeveling_ManaMax";

    public static void load(ServerPlayerEntity player, NbtCompound tag) {
        UUID id = player.getUuid();
        LEVEL.put(id, tag.getInt(NBT_LEVEL, 1));
        XP.put(id, tag.getLong(NBT_XP, 0L));
        UNSPENT.put(id, tag.getInt(NBT_UNSPENT, 0));
        FATIGUE.put(id, tag.getInt(NBT_FATIGUE, 0));
        MANA.put(id, tag.getInt(NBT_MANA, getManaMax(id)));
        MANA_MAX.put(id, tag.getInt(NBT_MANA_MAX, BASE_MANA_MAX));
        int[] stats = new int[5];
        for (int i = 0; i < 5; i++) {
            stats[i] = tag.getInt(NBT_STATS + i, 0);
        }
        STATS.put(id, stats);
    }

    public static void save(ServerPlayerEntity player, NbtCompound tag) {
        UUID id = player.getUuid();
        tag.putInt(NBT_LEVEL, getLevel(player));
        tag.putLong(NBT_XP, getXp(player));
        tag.putInt(NBT_UNSPENT, getUnspent(player));
        tag.putInt(NBT_FATIGUE, getFatigue(player));
        tag.putInt(NBT_MANA, getMana(player));
        tag.putInt(NBT_MANA_MAX, getManaMax(player));
        int[] stats = STATS.getOrDefault(id, new int[5]);
        for (int i = 0; i < 5; i++) {
            tag.putInt(NBT_STATS + i, stats[i]);
        }
    }
}
