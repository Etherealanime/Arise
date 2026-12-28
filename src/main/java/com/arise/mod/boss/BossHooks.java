package com.arise.mod.boss;

import com.arise.mod.entity.AriseBossEntity;
import com.arise.mod.nativebridge.NativeBridge;
import com.arise.mod.network.AriseSync;
import com.arise.mod.progress.PlayerProgress;
import com.arise.mod.shadow.ShadowArmyService;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;

/**
 * Server-side boss death hook invoked from {@code LivingEntityMixin} at the
 * head of {@code LivingEntity#onDeath}. Idempotent per boss entity: the
 * {@code ariseDeathHandled} flag on {@link AriseBossEntity} guarantees XP and
 * shadow extraction run at most once even if the hook fires repeatedly.
 */
public final class BossHooks {
    private static final double NEAREST_PLAYER_RADIUS = 48.0;

    private BossHooks() {
    }

    public static void onLivingDeath(LivingEntity entity) {
        if (!(entity instanceof AriseBossEntity boss)) {
            return;
        }
        if (!(boss.getEntityWorld() instanceof ServerWorld world)) {
            return;
        }
        if (boss.ariseDeathHandled()) {
            return;
        }
        boss.ariseMarkDeathHandled();

        ServerPlayerEntity player = resolveOwner(boss, world);
        if (player == null) {
            return;
        }
        PlayerProgress progress = PlayerProgress.of(player);
        String bossId = boss.ariseBossId();

        // Boss XP reward is table-driven in Rust (17 entries, Bedrock parity).
        int xp = NativeBridge.xpForEntity(bossId);
        if (xp > 0) {
            boolean leveledUp = progress.applyXp(xp);
            player.sendMessage(Text.translatable("arise.boss.defeated.xp", boss.getDisplayName(), xp)
                    .formatted(Formatting.GOLD), false);
            if (leveledUp) {
                world.playSound(null, player.getX(), player.getY(), player.getZ(),
                        SoundEvents.ENTITY_PLAYER_LEVELUP, SoundCategory.PLAYERS, 0.9f, 1.0f);
            }
        }

        ShadowArmyService.onBossDefeated(player, boss);
        AriseSync.sync(player);
    }

    private static ServerPlayerEntity resolveOwner(AriseBossEntity boss, ServerWorld world) {
        PlayerEntity attacker = boss.getAttackingPlayer();
        if (attacker == null && boss.getAttacker() instanceof PlayerEntity player) {
            attacker = player;
        }
        if (attacker instanceof ServerPlayerEntity serverPlayer) {
            return serverPlayer;
        }
        ServerPlayerEntity nearest = null;
        double best = NEAREST_PLAYER_RADIUS * NEAREST_PLAYER_RADIUS;
        for (ServerPlayerEntity candidate : world.getPlayers()) {
            if (!candidate.isAlive() || candidate.isSpectator()) {
                continue;
            }
            double distance = candidate.squaredDistanceTo(boss);
            if (distance <= best) {
                best = distance;
                nearest = candidate;
            }
        }
        return nearest;
    }
}
