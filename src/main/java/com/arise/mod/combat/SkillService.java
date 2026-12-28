package com.arise.mod.combat;

import com.arise.mod.entity.ShadowSoldierEntity;
import com.arise.mod.nativebridge.NativeBridge;
import com.arise.mod.nativebridge.NativeJson;
import com.arise.mod.network.AriseSync;
import com.arise.mod.progress.PlayerProgress;
import com.arise.mod.shadow.ShadowArmyService;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.effect.StatusEffect;
import net.minecraft.entity.effect.StatusEffectInstance;
import net.minecraft.entity.effect.StatusEffects;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.network.packet.s2c.play.PositionFlag;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.entry.RegistryEntry;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/**
 * Skill execution service.
 *
 * <p>Every number (cooldown, windup, radius, damage, XP gain, knockback
 * strength/threshold, dash vector, buff duration/amplifier, lifesteal) is
 * produced by the Rust engine through {@code arise.combat.v1} op
 * {@code skill}. Java resolves the skill key to index the stored cooldown,
 * gathers targets in the returned radius, applies damage/knockback/effects
 * and forwards XP to {@code nativeApplyXpGain}. No damage or cooldown formula
 * is duplicated here.
 */
public final class SkillService {
    private SkillService() {
    }

    /**
     * Mirror of the Rust alias table ({@code combat::resolve_skill_key}) used
     * only to look up the stored cooldown before asking Rust; Rust still
     * rejects canonicalises the key on every {@code skill} call. Returns
     * {@code null} for unknown input.
     */
    public static String canonicalSkill(String input) {
        if (input == null) {
            return null;
        }
        String raw = input.trim().toLowerCase(Locale.ROOT);
        if (raw.isEmpty()) {
            return null;
        }
        StringBuilder normalised = new StringBuilder(raw.length());
        boolean lastUnderscore = false;
        for (int i = 0; i < raw.length(); i++) {
            char c = raw.charAt(i);
            boolean keep = (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9');
            if (keep) {
                normalised.append(c);
                lastUnderscore = false;
            } else if (!lastUnderscore && normalised.length() > 0) {
                normalised.append('_');
                lastUnderscore = true;
            }
        }
        while (normalised.length() > 0 && normalised.charAt(normalised.length() - 1) == '_') {
            normalised.setLength(normalised.length() - 1);
        }
        String collapsed = normalised.toString();
        for (String key : PlayerProgress.SKILL_KEYS) {
            if (key.equals(collapsed) || key.equals(raw)) {
                return key;
            }
        }
        return switch (collapsed) {
            case "ruler_s_authority", "rulers_authority" -> "ruler";
            case "domain_of_the_monarch" -> "domain";
            case "shadow_swap", "shadow_exchange_skill" -> "shadow_exchange";
            default -> null;
        };
    }

    /** Execute a skill for {@code player}; returns {@code true} when the skill fired. */
    public static boolean useSkill(ServerPlayerEntity player, String skillInput) {
        if (player == null) {
            return false;
        }
        ServerWorld world = player.getEntityWorld();
        String key = canonicalSkill(skillInput);
        if (key == null) {
            player.sendMessage(Text.translatable("arise.skill.unknown", String.valueOf(skillInput))
                    .formatted(Formatting.GRAY), true);
            return false;
        }
        PlayerProgress progress = PlayerProgress.of(player);
        int now = world.getServer().getTicks();
        int remaining = progress.cooldownRemaining(key, now);

        // First call: validate readiness and read the authoritative radius.
        Map<String, Object> spec = NativeJson.parseObject(NativeBridge.evaluateCombat("skill",
                skillPayload(key, progress.level(), remaining, 0)));
        if (!NativeJson.isOk(spec)) {
            player.sendMessage(Text.translatable("arise.system.hud.degraded").formatted(Formatting.RED), true);
            return false;
        }
        String displayName = NativeJson.getString(spec, "display_name", key);
        if (!NativeJson.getBoolean(spec, "ready", false)) {
            String seconds = String.format(Locale.ROOT, "%.1f",
                    NativeJson.getDouble(spec, "cooldown_seconds", remaining / 20.0));
            player.sendMessage(Text.translatable("arise.skill.cooldown", displayName, seconds)
                    .formatted(Formatting.GRAY), true);
            return false;
        }
        double radius = NativeJson.getDouble(spec, "radius", 0.0);

        // Gather targets for damaging / AoE skills.
        List<LivingEntity> targets = new ArrayList<>();
        if (radius > 0.0 && !"domain".equals(key)) {
            Box box = player.getBoundingBox().expand(radius, radius * 0.5 + 1.0, radius);
            List<LivingEntity> candidates = world.getEntitiesByClass(LivingEntity.class, box,
                    entity -> entity.isAlive()
                            && entity != player
                            && !(entity instanceof PlayerEntity)
                            && !(entity instanceof ShadowSoldierEntity));
            double radiusSq = radius * radius;
            for (LivingEntity candidate : candidates) {
                if (candidate.squaredDistanceTo(player) <= radiusSq) {
                    targets.add(candidate);
                }
            }
        }

        // Second call: authoritative per-hit numbers for the actual target count.
        Map<String, Object> result = NativeJson.parseObject(NativeBridge.evaluateCombat("skill",
                skillPayload(key, progress.level(), 0, targets.size())));
        if (!NativeJson.isOk(result)) {
            player.sendMessage(Text.translatable("arise.system.hud.degraded").formatted(Formatting.RED), true);
            return false;
        }
        int cooldownTicks = NativeJson.getInt(result, "cooldown_ticks", 0);
        int damage = NativeJson.getInt(result, "damage_per_target", 0);
        int totalDamage = NativeJson.getInt(result, "total_damage", 0);
        int xpGain = NativeJson.getInt(result, "xp_gain", 0);
        double lifesteal = NativeJson.getDouble(result, "lifesteal", 0.0);

        Map<String, Object> knockback = NativeJson.getObject(result, "knockback");
        boolean knockbackApplies = NativeJson.getBoolean(knockback, "applies", false);
        double knockbackStrength = NativeJson.getDouble(knockback, "strength", 0.0);
        double knockbackVertical = NativeJson.getDouble(knockback, "vertical", 0.0);

        Map<String, Object> dash = NativeJson.getObject(result, "dash");
        double dashForward = NativeJson.getDouble(dash, "forward", 0.0);
        double dashUp = NativeJson.getDouble(dash, "up", 0.0);

        // Cooldown is always committed once the skill fires (matches Bedrock
        // checkCooldown ordering, including utility skills with no targets).
        progress.setCooldownReadyAt(key, now + cooldownTicks);

        boolean exchange = "shadow_exchange".equals(key);
        boolean buffSkill = !NativeJson.getList(result, "effects").isEmpty();

        if (exchange) {
            applyShadowExchange(player, world, radius);
        }

        // Damage + knockback.
        if (damage > 0 && !targets.isEmpty()) {
            Vec3d pushDir = horizontalFacing(player);
            for (LivingEntity target : targets) {
                target.damage(world, player.getDamageSources().playerAttack(player), (float) damage);
                if (knockbackApplies && knockbackStrength > 0.0) {
                    Vec3d away = horizontalFromTo(player, target, pushDir);
                    target.addVelocity(away.x * knockbackStrength, knockbackVertical, away.z * knockbackStrength);
                    target.velocityDirty = true;
                }
            }
            world.spawnParticles(ParticleTypes.CRIT, player.getX(), player.getY() + 1.0, player.getZ(),
                    10 + targets.size() * 4, radius * 0.35, 0.35, radius * 0.35, 0.12);
            world.playSound(null, player.getX(), player.getY(), player.getZ(),
                    SoundEvents.ENTITY_PLAYER_ATTACK_SWEEP, SoundCategory.PLAYERS, 1.0f, 1.05f);
        }

        // Lifesteal (Arise expansion: Bloodlust).
        if (lifesteal > 0.0 && totalDamage > 0) {
            float heal = (float) (totalDamage * lifesteal);
            if (heal > 0.0f) {
                player.heal(heal);
            }
        }

        // Dash impulse (Mutilate / Dagger Rush).
        if (!exchange && (dashForward > 0.0 || dashUp > 0.0)) {
            Vec3d dir = horizontalFacing(player);
            player.addVelocity(dir.x * dashForward, dashUp, dir.z * dashForward);
            player.velocityDirty = true;
        }

        // Buff effects (Domain of the Monarch: speed + strength, no particles).
        applyEffects(player, result);

        if (buffSkill && !exchange) {
            world.spawnParticles(ParticleTypes.ENCHANT, player.getX(), player.getY() + 1.0, player.getZ(),
                    24, radius * 0.3, 0.6, radius * 0.3, 0.4);
            world.playSound(null, player.getX(), player.getY(), player.getZ(),
                    SoundEvents.BLOCK_BEACON_ACTIVATE, SoundCategory.PLAYERS, 0.9f, 1.4f);
        }

        // XP gain from Rust xp_gain (already multiplied by hit count).
        if (xpGain > 0 && progress.applyXp(xpGain)) {
            world.playSound(null, player.getX(), player.getY(), player.getZ(),
                    SoundEvents.ENTITY_PLAYER_LEVELUP, SoundCategory.PLAYERS, 0.7f, 1.1f);
        }

        if (!targets.isEmpty() || buffSkill) {
            player.sendMessage(Text.translatable("arise.skill.used", displayName, targets.size(), damage, xpGain)
                    .formatted(Formatting.AQUA), true);
        }
        AriseSync.sync(player);
        return true;
    }

    private static String skillPayload(String key, int level, int remaining, int targets) {
        return "{\"skill\":\"" + NativeJson.escape(key)
                + "\",\"level\":" + level
                + ",\"cooldown_remaining_ticks\":" + remaining
                + ",\"targets\":" + targets
                + ",\"knockback_resistance\":0.0}";
    }

    private static void applyShadowExchange(ServerPlayerEntity player, ServerWorld world, double radius) {
        ShadowSoldierEntity shadow = ShadowArmyService.nearestOwned(world, player, Math.max(radius, 64.0));
        if (shadow == null) {
            player.sendMessage(Text.translatable("arise.skill.exchange.none").formatted(Formatting.GRAY), true);
            return;
        }
        double fromX = player.getX();
        double fromY = player.getY();
        double fromZ = player.getZ();
        world.spawnParticles(ParticleTypes.PORTAL, fromX, fromY + 1.0, fromZ, 24, 0.3, 0.6, 0.3, 0.1);
        player.teleport(world, shadow.getX(), shadow.getY(), shadow.getZ(), Set.<PositionFlag>of(),
                shadow.getYaw(), shadow.getPitch(), true);
        world.spawnParticles(ParticleTypes.PORTAL, shadow.getX(), shadow.getY() + 1.0, shadow.getZ(),
                24, 0.3, 0.6, 0.3, 0.1);
        world.playSound(null, shadow.getX(), shadow.getY(), shadow.getZ(),
                SoundEvents.ENTITY_ENDERMAN_TELEPORT, SoundCategory.PLAYERS, 1.0f, 1.0f);
    }

    private static void applyEffects(ServerPlayerEntity player, Map<String, Object> result) {
        List<Object> effects = NativeJson.getList(result, "effects");
        if (effects.isEmpty()) {
            return;
        }
        for (Object entry : effects) {
            if (!(entry instanceof Map<?, ?> map)) {
                continue;
            }
            String id = map.get("id") instanceof String text ? text : "";
            RegistryEntry<StatusEffect> effect = statusEffect(id);
            if (effect == null) {
                continue;
            }
            int duration = map.get("duration_ticks") instanceof Number number ? number.intValue() : 0;
            int amplifier = map.get("amplifier") instanceof Number number ? number.intValue() : 0;
            boolean showParticles = !Boolean.FALSE.equals(map.get("show_particles"));
            if (duration > 0) {
                player.addStatusEffect(new StatusEffectInstance(effect, duration, Math.max(0, amplifier),
                        false, showParticles, true));
            }
        }
    }

    private static RegistryEntry<StatusEffect> statusEffect(String id) {
        return switch (id) {
            case "speed" -> StatusEffects.SPEED;
            case "strength" -> StatusEffects.STRENGTH;
            case "regeneration" -> StatusEffects.REGENERATION;
            case "resistance" -> StatusEffects.RESISTANCE;
            case "absorption" -> StatusEffects.ABSORPTION;
            default -> null;
        };
    }

    private static Vec3d horizontalFacing(PlayerEntity player) {
        Vec3d look = player.getRotationVec(1.0f);
        double length = Math.sqrt(look.x * look.x + look.z * look.z);
        if (length < 1.0E-4) {
            return new Vec3d(0.0, 0.0, 0.0);
        }
        return new Vec3d(look.x / length, 0.0, look.z / length);
    }

    private static Vec3d horizontalFromTo(PlayerEntity player, LivingEntity target, Vec3d fallback) {
        double dx = target.getX() - player.getX();
        double dz = target.getZ() - player.getZ();
        double length = Math.sqrt(dx * dx + dz * dz);
        if (length < 1.0E-4) {
            return fallback;
        }
        return new Vec3d(dx / length, 0.0, dz / length);
    }
}
