package com.arise.mod.shadow;

import com.arise.mod.entity.AriseBossEntity;
import com.arise.mod.entity.ShadowSoldierEntity;
import com.arise.mod.nativebridge.NativeBridge;
import com.arise.mod.nativebridge.NativeJson;
import com.arise.mod.network.AriseSync;
import com.arise.mod.progress.PlayerProgress;
import com.arise.mod.registry.AriseEntities;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnReason;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.util.math.Box;

import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Shadow extraction and summoning service.
 *
 * <p>All authoritative decisions come from the Rust engine through
 * {@code arise.combat.v1}: {@code resolve_shadow} (allowlist/alias/boss
 * mapping), {@code shadow_from_boss} (boss -&gt; shadow table) and the
 * {@code nativeShadowCap}/{@code nativeCanSummonShadow} exports. Java only
 * spawns the entity, plays effects and records the roster string.
 */
public final class ShadowArmyService {
    /** Lifetime of a summoned shadow in ticks (120 seconds). */
    public static final int SHADOW_LIFETIME_TICKS = 20 * 120;
    /** Search radius around the player used to count owned shadows. */
    public static final double OWNED_SEARCH_RADIUS = 128.0;
    private static final String DEFAULT_SHADOW = "sl:shadow_soldier";

    private ShadowArmyService() {
    }

    /** Count shadows owned by {@code owner} in {@code world} (bounded box query). */
    public static int countOwned(ServerWorld world, UUID owner) {
        if (world == null || owner == null) {
            return 0;
        }
        Box box = new Box(-3.0E7, -2048.0, -3.0E7, 3.0E7, 2048.0, 3.0E7);
        List<ShadowSoldierEntity> owned = world.getEntitiesByClass(ShadowSoldierEntity.class, box,
                shadow -> owner.equals(shadow.ariseOwner()) && !shadow.isRemoved());
        return owned.size();
    }

    /**
     * Summon a shadow for {@code player}. {@code input} may be empty (default
     * soldier), a shadow id/key/alias or a boss id; anything outside the Rust
     * allowlist is refused.
     */
    public static boolean summon(ServerPlayerEntity player, String input) {
        if (player == null) {
            return false;
        }
        ServerWorld world = player.getEntityWorld();
        String raw = input == null ? "" : input.trim();
        String payload = "{\"input\":\"" + NativeJson.escape(raw) + "\",\"fallback\":\"" + DEFAULT_SHADOW + "\"}";
        Map<String, Object> resolved = NativeJson.parseObject(NativeBridge.evaluateCombat("resolve_shadow", payload));
        if (!NativeJson.isOk(resolved)) {
            player.sendMessage(Text.translatable("arise.system.hud.degraded").formatted(Formatting.RED), false);
            return false;
        }
        String shadowId = NativeJson.getString(resolved, "shadow", "");
        if (shadowId.isEmpty()) {
            player.sendMessage(Text.translatable("arise.shadow.unknown", raw).formatted(Formatting.GRAY), false);
            return false;
        }
        return summonResolved(player, world, shadowId);
    }

    private static boolean summonResolved(ServerPlayerEntity player, ServerWorld world, String shadowId) {
        PlayerProgress progress = PlayerProgress.of(player);
        int current = countOwned(world, player.getUuid());
        if (!progress.canSummonShadow(current)) {
            int cap = progress.shadowCap();
            if (cap <= 0) {
                player.sendMessage(Text.translatable("arise.system.hud.degraded").formatted(Formatting.RED), false);
            } else {
                player.sendMessage(Text.translatable("arise.shadow.cap", cap).formatted(Formatting.YELLOW), false);
            }
            return false;
        }
        EntityType<ShadowSoldierEntity> type = AriseEntities.shadowType(shadowId);
        if (type == null) {
            player.sendMessage(Text.translatable("arise.shadow.unknown", shadowId).formatted(Formatting.GRAY), false);
            return false;
        }
        ShadowSoldierEntity shadow = type.create(world, SpawnReason.MOB_SUMMONED);
        if (shadow == null) {
            return false;
        }
        // Deterministic fan-out behind the owner so stacked summons stay clickable.
        double angle = Math.toRadians(player.getYaw() + 180.0f + current * 51.0);
        double distance = 1.6 + (current % 2) * 0.6;
        double sx = player.getX() + Math.sin(angle) * distance;
        double sz = player.getZ() + Math.cos(angle) * distance;
        shadow.refreshPositionAndAngles(sx, player.getY(), sz, player.getYaw(), 0.0f);
        shadow.ariseBind(player.getUuid(), SHADOW_LIFETIME_TICKS);
        world.spawnEntity(shadow);
        world.spawnParticles(ParticleTypes.SOUL, sx, player.getY() + 1.0, sz, 18, 0.35, 0.6, 0.35, 0.02);
        world.playSound(null, sx, player.getY(), sz, SoundEvents.ENTITY_ENDERMAN_TELEPORT,
                SoundCategory.PLAYERS, 0.9f, 1.15f);

        progress.addShadow(shadowId);
        String path = shadowId.contains(":") ? shadowId.substring(shadowId.indexOf(':') + 1) : shadowId;
        Text display = Text.translatable("entity.arise." + path);
        player.sendMessage(Text.translatable("arise.shadow.summoned", display).formatted(Formatting.AQUA), false);
        AriseSync.sync(player);
        return true;
    }

    /**
     * Boss death extraction hook. Queries Rust {@code shadow_from_boss}; if
     * the boss is mapped, summons its shadow when the cap allows and records
     * it in the roster.
     */
    public static void onBossDefeated(ServerPlayerEntity player, AriseBossEntity boss) {
        if (player == null || boss == null) {
            return;
        }
        String payload = "{\"entity\":\"" + NativeJson.escape(boss.ariseBossId()) + "\"}";
        Map<String, Object> mapped = NativeJson.parseObject(NativeBridge.evaluateCombat("shadow_from_boss", payload));
        if (!NativeJson.isOk(mapped)) {
            player.sendMessage(Text.translatable("arise.system.hud.degraded").formatted(Formatting.RED), false);
            return;
        }
        boolean isMapped = NativeJson.getBoolean(mapped, "mapped", false);
        String shadowId = NativeJson.getString(mapped, "shadow", "");
        if (!isMapped || shadowId.isEmpty()) {
            player.sendMessage(Text.translatable("arise.shadow.unmapped", boss.getDisplayName()).formatted(Formatting.GRAY), false);
            return;
        }
        ServerWorld world = player.getEntityWorld();
        summonResolved(player, world, shadowId);
    }

    /** Nearest living shadow owned by {@code owner} within {@code radius}, or {@code null}. */
    public static ShadowSoldierEntity nearestOwned(ServerWorld world, PlayerEntity owner, double radius) {
        if (world == null || owner == null) {
            return null;
        }
        Box box = owner.getBoundingBox().expand(radius);
        List<ShadowSoldierEntity> candidates = world.getEntitiesByClass(ShadowSoldierEntity.class, box,
                shadow -> owner.getUuid().equals(shadow.ariseOwner()) && shadow.isAlive());
        ShadowSoldierEntity best = null;
        double bestDistance = Double.MAX_VALUE;
        for (ShadowSoldierEntity candidate : candidates) {
            double distance = candidate.squaredDistanceTo(owner);
            if (distance <= radius * radius && distance < bestDistance) {
                best = candidate;
                bestDistance = distance;
            }
        }
        return best;
    }
}
