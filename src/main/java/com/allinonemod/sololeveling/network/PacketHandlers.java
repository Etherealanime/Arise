package com.allinonemod.sololeveling.network;

import com.allinonemod.AllInOneMod;
import com.allinonemod.sololeveling.entity.ShadowCorpseEntity;
import com.allinonemod.sololeveling.progression.PlayerProgression;
import com.allinonemod.sololeveling.shadow.ShadowArmy;
import com.allinonemod.sololeveling.shadow.ShadowEntry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.entity.Entity;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.math.BlockPos;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * Server-side handlers for Solo Leveling C2S payloads, plus server-to-client
 * state sync helpers.
 *
 * <p>All handlers run on the logical server thread. World mutations are
 * performed directly inside the receiver (Fabric networking receivers are
 * already executed on the server thread).
 *
 * <p>Shadow summoning is unlimited (no cap). Spawned shadow entities are
 * tracked per player so dismiss/despawn and cleanup-on-death operate
 * server-side.
 */
public final class PacketHandlers {
    private PacketHandlers() {
    }

    /**
     * Register all C2S payload receivers on the logical server.
     * Call once from mod init (server side).
     */
    public static void registerServer() {
        // OpenTabletPayload — server acknowledges the client's request to open the tablet.
        ServerPlayNetworking.registerGlobalReceiver(ModPayloads.OpenTabletPayload.ID,
                (payload, context) -> {
                    ServerPlayerEntity player = context.player();
                    // No-op acknowledgment; client handles screen opening.
                });

        // SummonShadowPayload — summon or dismiss a shadow from the player's army.
        ServerPlayNetworking.registerGlobalReceiver(ModPayloads.SummonShadowPayload.ID,
                (payload, context) -> {
                    ServerPlayerEntity player = context.player();
                    UUID shadowUuid = payload.shadowUuid();
                    if (ShadowArmy.getArmy(player).stream().anyMatch(e -> e.uuid().equals(shadowUuid) && e.summoned())) {
                        ShadowArmy.dismiss(player, shadowUuid);
                        player.sendMessage(Text.literal("§b[SYSTEM] Shadow recalled."));
                    } else {
                        boolean ok = ShadowArmy.summon(player, shadowUuid);
                        if (ok) {
                            player.sendMessage(Text.literal("§b[SYSTEM] Shadow summoned!"));
                        } else {
                            player.sendMessage(Text.literal("§c[SYSTEM] Shadow not found in army."));
                        }
                    }
                    // Sync updated shadow army to client (pageable).
                    sendShadowArmyPageSync(player);
                });

        // ExtractShadowPayload — attempt Shadow Extraction on a nearby ShadowCorpseEntity.
        ServerPlayNetworking.registerGlobalReceiver(ModPayloads.ExtractShadowPayload.ID,
                (payload, context) -> {
                    ServerPlayerEntity player = context.player();
                    ServerWorld world = player.getServerWorld();
                    BlockPos pos = new BlockPos(payload.corpseX(), payload.corpseY(), payload.corpseZ());

                    if (player.getPos().distanceTo(net.minecraft.util.math.Vec3d.of(pos)) > 6.0) {
                        player.sendMessage(Text.literal("§c[SYSTEM] Too far from the corpse."));
                        return;
                    }

                    world.getEntitiesByType(AllInOneMod.SHADOW_CORPSE, Entity::isAlive)
                            .stream()
                            .filter(ent -> ent instanceof ShadowCorpseEntity)
                            .map(ent -> (ShadowCorpseEntity) ent)
                            .filter(corpse -> corpse.getBlockPos().equals(pos))
                            .findFirst()
                            .ifPresentOrElse(
                                    corpse -> handleExtraction(player, corpse),
                                    () -> player.sendMessage(Text.literal("§c[SYSTEM] No extractable corpse here."))
                            );
                });

        // AllocateStatPayload — spend one unspent stat point (0=STR .. 4=PER).
        ServerPlayNetworking.registerGlobalReceiver(ModPayloads.AllocateStatPayload.ID,
                (payload, context) -> {
                    ServerPlayerEntity player = context.player();
                    int statIndex = payload.statIndex();
                    if (PlayerProgression.spendPoint(player, statIndex)) {
                        String name = PlayerProgression.statName(statIndex);
                        player.sendMessage(Text.literal(
                                "§b[SYSTEM] §aStat increased: §e" + name
                                        + " §7(Unspent: §c" + PlayerProgression.getUnspent(player) + "§7)"));
                        // Sync updated player state to client
                        sendPlayerStateSync(player);
                    } else {
                        player.sendMessage(Text.literal("§c[SYSTEM] No unspent stat points or invalid stat."));
                    }
                });
    }

    /* =====================================================================
     * Server-to-client state sync
     * ===================================================================== */

    /** Send the player's full progression state to the client. */
    public static void sendPlayerStateSync(ServerPlayerEntity player) {
        int level = PlayerProgression.getLevel(player);
        long xp = PlayerProgression.getXp(player);
        int mana = PlayerProgression.getMana(player);
        int maxMana = PlayerProgression.getManaMax(player);
        int fatigue = PlayerProgression.getFatigue(player);
        int unspent = PlayerProgression.getUnspent(player);
        int str = PlayerProgression.getStat(player, 0);
        int agi = PlayerProgression.getStat(player, 1);
        int vit = PlayerProgression.getStat(player, 2);
        int int_ = PlayerProgression.getStat(player, 3);
        int per = PlayerProgression.getStat(player, 4);

        ServerPlayNetworking.send(player,
                new ModPayloads.SyncPlayerStatePayload(level, xp, mana, maxMana, fatigue,
                        str, agi, vit, int_, per, unspent));
    }

    /**
     * Send the shadow army as pageable pages (default 16 entries per page).
     * Massive armies won't saturate a single packet.
     */
    public static void sendShadowArmyPageSync(ServerPlayerEntity player) {
        sendShadowArmyPageSync(player, 16);
    }

    public static void sendShadowArmyPageSync(ServerPlayerEntity player, int pageSize) {
        List<ShadowEntry> army = ShadowArmy.getArmy(player);
        int total = army.size();
        int totalPages = Math.max(1, (int) Math.ceil((double) total / pageSize));

        ServerPlayNetworking.send(player, new ModPayloads.SyncShadowArmyClearPayload());

        for (int page = 0; page < totalPages; page++) {
            int from = page * pageSize;
            int to = Math.min(from + pageSize, total);
            List<ModPayloads.SyncShadowArmyPagePayload.ShadowEntryPayload> pageEntries = new ArrayList<>();
            for (int i = from; i < to; i++) {
                ShadowEntry e = army.get(i);
                pageEntries.add(new ModPayloads.SyncShadowArmyPagePayload.ShadowEntryPayload(
                        e.uuid(), e.entityType(), e.rank().name(),
                        e.level(), e.xp(), e.maxHealth(), e.attackDamage(), e.summoned()
                ));
            }
            ServerPlayNetworking.send(player, new ModPayloads.SyncShadowArmyPagePayload(
                    page, totalPages, page == totalPages - 1, pageEntries
            ));
        }
    }

    /** Legacy full-army sync (single packet). Kept for callers that prefer it. */
    @Deprecated
    public static void sendShadowArmySync(ServerPlayerEntity player) {
        sendShadowArmyPageSync(player, 64);
    }

    /** Despawn all shadows and clear army state for a player (death/disconnect). */
    public static void cleanupShadows(ServerPlayerEntity player) {
        ShadowArmy.despawnAll(player);
    }

    private static void handleExtraction(ServerPlayerEntity player, ShadowCorpseEntity corpse) {
        if (!corpse.consumeAttempt()) {
            player.sendMessage(Text.literal("§c[SYSTEM] No extraction attempts remain on this corpse."));
            return;
        }

        ServerWorld world = player.getServerWorld();
        int level = PlayerProgression.getLevel(player);
        int intStat = PlayerProgression.getStat(player, 3); // INT is index 3
        double baseChance = 0.40 + (level * 0.02) + (intStat * 0.01);
        double chance = Math.min(0.90, Math.max(0.05, baseChance));

        if (world.random.nextDouble() < chance) {
            ShadowEntry entry = ShadowEntry.newShadow(corpse.getSourceType(), corpse.getRank());
            ShadowArmy.addShadow(player, entry);
            player.sendMessage(Text.literal(
                    "§b[SYSTEM] §aShadow Extraction succeeded! §e" + corpse.getRank() + " §7shadow added to your army."));
            world.spawnParticles(ParticleTypes.PORTAL,
                    corpse.getX(), corpse.getY(), corpse.getZ(), 20, 0.6, 1.0, 0.6, 0.1);
            corpse.discard();
            sendShadowArmyPageSync(player);
        } else {
            int left = corpse.getAttemptsLeft();
            player.sendMessage(Text.literal(
                    "§c[SYSTEM] Shadow Extraction failed. Attempts remaining: §c" + left));
            if (left <= 0) {
                corpse.discard();
            }
        }
    }
}
