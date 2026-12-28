package com.arise.mod.boss;

import com.arise.mod.AriseMod;
import com.arise.mod.entity.AriseBossEntity;
import com.arise.mod.nativebridge.NativeBridge;
import com.arise.mod.nativebridge.NativeJson;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.util.math.Box;

import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Boss phase-transition service.
 *
 * <p>The decision is owned by Rust ({@code arise.combat.v1} op
 * {@code boss_phase}): strict {@code health / max_health < 0.30}, dead bosses
 * never transition, phase 2 is terminal/idempotent. This mirrors the opt-in
 * Bedrock {@code sl:phase_transition} script event (64-block boss search,
 * {@code sl:phase2} flag guard). Java only forwards health values and applies
 * the resulting actions (phase flag, effects, HUD sync).
 */
public final class BossPhaseService {
    /** Matches the Bedrock script event's {@code maxDistance: 64}. */
    public static final double SEARCH_RADIUS = 64.0;

    private BossPhaseService() {
    }

    /**
     * Evaluate one boss via Rust. When {@code notify} is non-null the player
     * receives feedback for transition or already-phase-2. When {@code silent}
     * is {@code false}, effects and a server-wide phase message are emitted on
     * transition.
     */
    public static boolean evaluate(AriseBossEntity boss, ServerPlayerEntity notify) {
        if (!(boss.getEntityWorld() instanceof ServerWorld world)) {
            return false;
        }
        int phase = boss.arisePhase();
        String payload = "{\"boss\":\"" + NativeJson.escape(boss.ariseBossId())
                + "\",\"health\":" + boss.getHealth()
                + ",\"max_health\":" + boss.getMaxHealth()
                + ",\"phase\":" + phase
                + ",\"phase2\":" + (phase >= 2 ? "true" : "false") + "}";
        Map<String, Object> result = NativeJson.parseObject(NativeBridge.evaluateCombat("boss_phase", payload));
        if (!NativeJson.isOk(result)) {
            if (notify != null) {
                notify.sendMessage(Text.translatable("arise.system.hud.degraded").formatted(Formatting.RED), false);
            }
            return false;
        }
        boolean shouldTransition = NativeJson.getBoolean(result, "should_transition", false);
        boolean alreadyPhase2 = NativeJson.getBoolean(result, "already_phase2", false);
        if (shouldTransition) {
            int newPhase = NativeJson.getInt(result, "new_phase", 2);
            boss.ariseSetPhase(newPhase);
            applyTransitionEffects(world, boss);
            Text message = Text.translatable("arise.boss.phase2", boss.getDisplayName())
                    .formatted(Formatting.DARK_PURPLE, Formatting.BOLD);
            for (ServerPlayerEntity nearby : world.getPlayers(player -> player.squaredDistanceTo(boss) <= 96.0 * 96.0)) {
                nearby.sendMessage(message, false);
            }
            if (notify != null) {
                notify.sendMessage(message, true);
            }
            return true;
        }
        if (notify != null) {
            if (alreadyPhase2) {
                notify.sendMessage(Text.translatable("arise.boss.phase2.already", boss.getDisplayName())
                        .formatted(Formatting.GRAY), false);
            } else {
                double ratio = NativeJson.getDouble(result, "hp_ratio", 1.0);
                double threshold = NativeJson.getDouble(result, "threshold", 0.30);
                notify.sendMessage(Text.translatable("arise.boss.phase2.wait", boss.getDisplayName(),
                                String.format(Locale.ROOT, "%.0f%%", ratio * 100.0),
                                String.format(Locale.ROOT, "%.0f%%", threshold * 100.0))
                        .formatted(Formatting.GRAY), false);
            }
        }
        return false;
    }

    private static void applyTransitionEffects(ServerWorld world, AriseBossEntity boss) {
        world.spawnParticles(ParticleTypes.SOUL, boss.getX(), boss.getY() + 1.2, boss.getZ(),
                40, 0.8, 0.9, 0.8, 0.05);
        world.spawnParticles(ParticleTypes.SOUL_FIRE_FLAME, boss.getX(), boss.getY() + 0.6, boss.getZ(),
                24, 0.6, 0.6, 0.6, 0.03);
        world.playSound(null, boss.getX(), boss.getY(), boss.getZ(),
                SoundEvents.ENTITY_ENDER_DRAGON_GROWL, SoundCategory.HOSTILE, 1.0f, 0.85f);
        world.playSound(null, boss.getX(), boss.getY(), boss.getZ(),
                SoundEvents.BLOCK_BEACON_DEACTIVATE, SoundCategory.HOSTILE, 0.8f, 0.6f);
    }

    /**
     * {@code /arise phase [boss]} — evaluate every matching boss within 64
     * blocks of {@code player}. {@code bossFilter} accepts {@code igris},
     * {@code sl:igris} or {@code arise:igris}; blank means all nearby bosses.
     * Returns the number of transitions performed.
     */
    public static int triggerNearby(ServerPlayerEntity player, String bossFilter) {
        ServerWorld world = player.getEntityWorld();
        Box box = new Box(player.getBlockPos()).expand(SEARCH_RADIUS);
        String canonical = canonicalBossFilter(bossFilter);
        List<AriseBossEntity> bosses = world.getEntitiesByClass(AriseBossEntity.class, box,
                boss -> boss.isAlive() && (canonical.isEmpty() || canonical.equals(boss.ariseBossId())));
        if (bosses.isEmpty()) {
            player.sendMessage(Text.literal("[Arise] No matching boss within "
                    + (int) SEARCH_RADIUS + " blocks" + (canonical.isEmpty() ? "." : " (" + canonical + ")."))
                    .formatted(Formatting.GRAY), false);
            return 0;
        }
        int transitions = 0;
        int already = 0;
        int waiting = 0;
        for (AriseBossEntity boss : bosses) {
            int phase = boss.arisePhase();
            String payload = "{\"boss\":\"" + NativeJson.escape(boss.ariseBossId())
                    + "\",\"health\":" + boss.getHealth()
                    + ",\"max_health\":" + boss.getMaxHealth()
                    + ",\"phase\":" + phase
                    + ",\"phase2\":" + (phase >= 2 ? "true" : "false") + "}";
            Map<String, Object> result = NativeJson.parseObject(NativeBridge.evaluateCombat("boss_phase", payload));
            if (!NativeJson.isOk(result)) {
                player.sendMessage(Text.translatable("arise.system.hud.degraded").formatted(Formatting.RED), false);
                return transitions;
            }
            if (NativeJson.getBoolean(result, "should_transition", false)) {
                boss.ariseSetPhase(NativeJson.getInt(result, "new_phase", 2));
                applyTransitionEffects(world, boss);
                transitions++;
                Text message = Text.translatable("arise.boss.phase2", boss.getDisplayName())
                        .formatted(Formatting.DARK_PURPLE, Formatting.BOLD);
                for (ServerPlayerEntity nearby : world.getPlayers(p -> p.squaredDistanceTo(boss) <= 96.0 * 96.0)) {
                    nearby.sendMessage(message, false);
                }
            } else if (NativeJson.getBoolean(result, "already_phase2", false)) {
                already++;
            } else {
                waiting++;
            }
        }
        if (transitions == 0 && already == bosses.size()) {
            player.sendMessage(Text.literal("[Arise] " + (bosses.size() == 1 ? "That boss is" : "Those bosses are")
                    + " already in Phase 2.").formatted(Formatting.GRAY), false);
        } else if (transitions == 0 && waiting > 0) {
            player.sendMessage(Text.literal("[Arise] Phase transition requires HP below 30% (strictly) and a living boss.")
                    .formatted(Formatting.GRAY), false);
        }
        return transitions;
    }

    /** Canonicalise a user-supplied boss id ({@code igris}/{@code arise:igris} -> {@code sl:igris}). */
    public static String canonicalBossFilter(String raw) {
        if (raw == null) {
            return "";
        }
        String trimmed = raw.trim().toLowerCase(Locale.ROOT);
        if (trimmed.isEmpty()) {
            return "";
        }
        if (trimmed.startsWith(AriseMod.BEDROCK_PREFIX) || trimmed.startsWith(AriseMod.FABRIC_PREFIX)) {
            return trimmed.startsWith(AriseMod.FABRIC_PREFIX)
                    ? AriseMod.BEDROCK_PREFIX + trimmed.substring(AriseMod.FABRIC_PREFIX.length())
                    : trimmed;
        }
        return AriseMod.BEDROCK_PREFIX + trimmed;
    }
}
