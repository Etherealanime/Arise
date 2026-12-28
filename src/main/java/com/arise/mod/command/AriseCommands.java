package com.arise.mod.command;

import com.arise.mod.boss.BossPhaseService;
import com.arise.mod.combat.SkillService;
import com.arise.mod.nativebridge.NativeBridge;
import com.arise.mod.nativebridge.NativeJson;
import com.arise.mod.network.AriseSync;
import com.arise.mod.progress.PlayerProgress;
import com.arise.mod.shadow.ShadowArmyService;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;

import java.util.List;
import java.util.Map;

/**
 * {@code /arise ...} operator/player commands. Every gameplay number shown
 * here comes from the Rust engine (or from the cached progress NBT written
 * from Rust results); commands never compute formulas themselves.
 *
 * <pre>
 * /arise status
 * /arise xp &lt;amount&gt;
 * /arise skill &lt;name&gt;
 * /arise shadow [name]
 * /arise dungeon &lt;tier&gt;
 * /arise phase [boss]
 * /arise version
 * </pre>
 */
public final class AriseCommands {
    private static final String[] DUNGEON_TIERS = {"e_rank", "carthenon", "redgate", "demon_castle", "monarch"};

    private AriseCommands() {
    }

    public static void register() {
        CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) ->
                dispatcher.register(CommandManager.literal("arise")
                        .then(CommandManager.literal("status").executes(AriseCommands::status))
                        .then(CommandManager.literal("version").executes(AriseCommands::version))
                        .then(CommandManager.literal("xp")
                                .then(CommandManager.argument("amount", IntegerArgumentType.integer(1, 1_000_000))
                                        .executes(AriseCommands::xp)))
                        .then(CommandManager.literal("skill")
                                .then(CommandManager.argument("name", StringArgumentType.greedyString())
                                        .executes(AriseCommands::skill)))
                        .then(CommandManager.literal("shadow")
                                .executes(context -> shadow(context.getSource(), ""))
                                .then(CommandManager.argument("name", StringArgumentType.greedyString())
                                        .executes(context -> shadow(context.getSource(),
                                                StringArgumentType.getString(context, "name")))))
                        .then(CommandManager.literal("dungeon")
                                .then(CommandManager.argument("tier", StringArgumentType.word())
                                        .executes(AriseCommands::dungeon)))
                        .then(CommandManager.literal("phase")
                                .executes(context -> phase(context.getSource(), ""))
                                .then(CommandManager.argument("boss", StringArgumentType.greedyString())
                                        .executes(context -> phase(context.getSource(),
                                                StringArgumentType.getString(context, "boss")))))
                ));
    }

    private static int feedback(ServerCommandSource source, Text text) {
        source.sendFeedback(() -> text, false);
        return 1;
    }

    private static int feedback(ServerCommandSource source, String text, Formatting color) {
        return feedback(source, Text.literal(text).formatted(color));
    }

    private static int status(com.mojang.brigadier.context.CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        ServerPlayerEntity player = source.getPlayer();
        if (player == null) {
            source.sendError(Text.literal("Run /arise status as a player."));
            return 0;
        }
        PlayerProgress progress = PlayerProgress.of(player);
        int owned = ShadowArmyService.countOwned(player.getEntityWorld(), player.getUuid());
        feedback(source, Text.translatable("arise.status.native",
                (NativeBridge.isLoaded() ? "" : "[degraded] ") + NativeBridge.loadMessage())
                .formatted(NativeBridge.isLoaded() ? Formatting.GREEN : Formatting.RED));
        feedback(source, Text.translatable("arise.status.contract",
                NativeBridge.isLoaded() ? String.valueOf(NativeBridge.contractVersion()) : "unavailable")
                .formatted(Formatting.AQUA));
        feedback(source, Text.translatable("arise.status.level",
                progress.level(), progress.xp(), progress.threshold(), progress.upgrades())
                .formatted(Formatting.WHITE));
        feedback(source, Text.translatable("arise.status.shadows",
                owned, progress.shadowCap(), progress.mana() + "/" + progress.maxMana())
                .formatted(Formatting.LIGHT_PURPLE));
        AriseSync.sync(player);
        return 1;
    }

    private static int version(com.mojang.brigadier.context.CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        feedback(source, "[Arise] library=" + NativeBridge.LIBRARY_NAME
                + " contract=" + (NativeBridge.isLoaded() ? NativeBridge.contractVersion() : "unavailable")
                + " jni_exports=" + NativeBridge.declaredNativeMethodCount()
                + " mod_contract=" + com.arise.mod.AriseMod.CONTRACT_VERSION,
                NativeBridge.isLoaded() ? Formatting.AQUA : Formatting.RED);
        feedback(source, "[Arise] " + NativeBridge.loadMessage(),
                NativeBridge.isLoaded() ? Formatting.GRAY : Formatting.RED);
        return 1;
    }

    private static int xp(com.mojang.brigadier.context.CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        ServerPlayerEntity player = source.getPlayer();
        if (player == null) {
            source.sendError(Text.literal("Run /arise xp as a player."));
            return 0;
        }
        int amount = IntegerArgumentType.getInteger(context, "amount");
        PlayerProgress progress = PlayerProgress.of(player);
        boolean leveled = progress.applyXp(amount);
        if (!NativeBridge.isLoaded()) {
            feedback(source, Text.translatable("arise.system.hud.degraded").formatted(Formatting.RED));
            return 0;
        }
        feedback(source, Text.literal("[Arise] +" + amount + " XP -> Lv." + progress.level()
                + " (" + progress.xp() + "/" + progress.threshold() + ")"
                + (leveled ? " [LEVEL UP]" : "")).formatted(Formatting.AQUA));
        AriseSync.sync(player);
        return 1;
    }

    private static int skill(com.mojang.brigadier.context.CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        ServerPlayerEntity player = source.getPlayer();
        if (player == null) {
            source.sendError(Text.literal("Run /arise skill as a player."));
            return 0;
        }
        String name = StringArgumentType.getString(context, "name");
        return SkillService.useSkill(player, name) ? 1 : 0;
    }

    private static int shadow(ServerCommandSource source, String name) {
        ServerPlayerEntity player = source.getPlayer();
        if (player == null) {
            source.sendError(Text.literal("Run /arise shadow as a player."));
            return 0;
        }
        return ShadowArmyService.summon(player, name) ? 1 : 0;
    }

    private static int dungeon(com.mojang.brigadier.context.CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        String tier = StringArgumentType.getString(context, "tier");
        long seed = source.getWorld().getSeed() + source.getServer().getTicks();
        String json = NativeBridge.generateDungeonLayout(seed, tier, 6, 5, 4);
        Map<String, Object> result = NativeJson.parseObject(json);
        String contract = NativeJson.getString(result, "contract", "");
        if (!"arise.dungeon.v1".equals(contract) || result.containsKey("error") && !result.containsKey("waves")) {
            String hint = "tiers: " + String.join(", ", DUNGEON_TIERS);
            String error = NativeJson.getString(result, "error", NativeBridge.isLoaded()
                    ? "unknown dungeon tier '" + tier + "'" : NativeBridge.loadMessage());
            feedback(source, Text.literal("[Arise] Dungeon layout failed: " + error + " (" + hint + ").")
                    .formatted(Formatting.RED));
            return 0;
        }
        String error = NativeJson.getString(result, "error", "");
        if (!error.isEmpty()) {
            feedback(source, Text.literal("[Arise] Dungeon layout failed: " + error).formatted(Formatting.RED));
            return 0;
        }
        String rank = NativeJson.getString(result, "rank", "?");
        String resolvedTier = NativeJson.getString(result, "tier", tier);
        List<Object> waves = NativeJson.getList(result, "waves");
        Map<String, Object> tierMath = NativeJson.getObject(result, "tier_math");
        int totalEnemies = NativeJson.getInt(tierMath, "total_enemies", 0);
        int totalWaveXp = NativeJson.getInt(tierMath, "total_wave_xp", 0);
        int quality = NativeJson.getInt(result, "quality", -1);
        int rescored = NativeBridge.scoreDungeonLayout(json);
        feedback(source, Text.literal("[Arise] Dungeon " + resolvedTier + " (rank " + rank + ", seed " + seed + ")"
                + ": " + waves.size() + " waves, " + totalEnemies + " enemies, " + totalWaveXp
                + " wave XP, quality " + quality + (rescored >= 0 ? " [score " + rescored + "]" : ""))
                .formatted(Formatting.GOLD));
        return 1;
    }

    private static int phase(ServerCommandSource source, String boss) {
        ServerPlayerEntity player = source.getPlayer();
        if (player == null) {
            source.sendError(Text.literal("Run /arise phase as a player near the boss."));
            return 0;
        }
        int transitions = BossPhaseService.triggerNearby(player, boss);
        return transitions > 0 ? 1 : 0;
    }
}
