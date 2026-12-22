package com.allinonemod.sololeveling.quest;

import com.allinonemod.AllInOneMod;
import com.allinonemod.sololeveling.progression.PlayerProgression;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Jinwoo's Daily Quest / Training tracker.
 *
 * <p>Tracks real in-game actions (sprint distance, mob kills, training mat
 * reps) and grants rewards. If a player skips a daily quest, the Penalty Zone
 * mechanic can be triggered (fatigue gain / stat lock) by the caller.
 */
public class DailyQuestManager {
    public static final String QUEST_SPRINT = "sprint_distance";
    public static final String QUEST_KILLS = "mob_kills";
    public static final String QUEST_REPS = "training_reps";

    private static final Map<UUID, QuestState> STATES = new java.util.concurrent.ConcurrentHashMap<>();

    public record QuestState(int sprintBlocks, int kills, int reps, int pushUps, int sitUps, int runBlocks, boolean completed) {
        public QuestState {
        }
    }

    public static QuestState get(ServerPlayerEntity player) {
        return STATES.computeIfAbsent(player.getUuid(), k -> new QuestState(0, 0, 0, 0, 0, 0, false));
    }

    public static void addSprintBlocks(ServerPlayerEntity player, int blocks) {
        var s = get(player);
        STATES.put(player.getUuid(), new QuestState(s.sprintBlocks() + blocks, s.kills(), s.reps(), s.pushUps(), s.sitUps(), s.runBlocks(), s.completed()));
        checkComplete(player);
    }

    public static void addKill(ServerPlayerEntity player) {
        var s = get(player);
        STATES.put(player.getUuid(), new QuestState(s.sprintBlocks(), s.kills() + 1, s.reps(), s.pushUps(), s.sitUps(), s.runBlocks(), s.completed()));
        checkComplete(player);
    }

    public static void addRep(ServerPlayerEntity player) {
        var s = get(player);
        STATES.put(player.getUuid(), new QuestState(s.sprintBlocks(), s.kills(), s.reps() + 1, s.pushUps(), s.sitUps(), s.runBlocks(), s.completed()));
        checkComplete(player);
    }

    public static void addPushUp(ServerPlayerEntity player) {
        var s = get(player);
        STATES.put(player.getUuid(), new QuestState(s.sprintBlocks(), s.kills(), s.reps(), s.pushUps() + 1, s.sitUps(), s.runBlocks(), s.completed()));
        checkComplete(player);
    }

    public static void addSitUp(ServerPlayerEntity player) {
        var s = get(player);
        STATES.put(player.getUuid(), new QuestState(s.sprintBlocks(), s.kills(), s.reps(), s.pushUps(), s.sitUps() + 1, s.runBlocks(), s.completed()));
        checkComplete(player);
    }

    public static void addRunBlocks(ServerPlayerEntity player, int blocks) {
        var s = get(player);
        STATES.put(player.getUuid(), new QuestState(s.sprintBlocks(), s.kills(), s.reps(), s.pushUps(), s.sitUps(), s.runBlocks() + blocks, s.completed()));
        checkComplete(player);
    }

    private static void checkComplete(ServerPlayerEntity player) {
        var s = get(player);
        if (s.completed()) {
            return;
        }
        boolean done = s.sprintBlocks() >= 500 && s.kills() >= 10 && s.reps() >= 20
                && s.pushUps() >= 100 && s.sitUps() >= 100 && s.runBlocks() >= 10000;
        if (done) {
            STATES.put(player.getUuid(), new QuestState(s.sprintBlocks(), s.kills(), s.reps(), s.pushUps(), s.sitUps(), s.runBlocks(), true));
            PlayerProgression.addXp(player, 100);
            player.sendMessage(Text.literal("§b[SYSTEM] §aDaily Quest Complete! §e+100 XP"));
        }
    }

    /** Call once per in-game day to reset progress and apply penalty if skipped. */
    public static void resetDaily(ServerPlayerEntity player) {
        var s = get(player);
        if (!s.completed()) {
            PlayerProgression.addFatigue(player, 20);
            player.sendMessage(Text.literal("§c[SYSTEM] Daily quest skipped. Penalty Zone: +20 fatigue."));
        }
        STATES.put(player.getUuid(), new QuestState(0, 0, 0, 0, 0, 0, false));
    }
}
