package com.allinonemod.sololeveling.entity;

import com.allinonemod.sololeveling.rank.Rank;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.SpawnReason;
import net.minecraft.entity.attribute.DefaultAttributeContainer;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.Entity;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.world.World;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Shadow Commander Igris — the summonable shadow guardian (earned via Shadow
 * Extraction, not given instantly).
 *
 * <p>This is the shadow-army version of Igris. It is spawned by
 * {@link com.allinonemod.sololeveling.shadow.ShadowArmy#summon} after the
 * player extracts the boss {@link BloodRedIgrisEntity}. It keeps an arise
 * animation state machine and a level derived from the ShadowEntry.
 */
public class IgrisEntity extends LivingEntity {
    private static final Logger LOGGER = LoggerFactory.getLogger("allinonemod");

    public enum ArisePhase {
        IDLE, ANTICIPATION, COMMAND_SNAP, DETONATION, SHADOW_EXTRACTION, STABILIZATION
    }

    private static final int ARISE_TOTAL = 60;
    private static final int T_ANTICIPATION = 20;
    private static final int T_COMMAND_SNAP = 25;
    private static final int T_DETONATION = 40;
    private static final int T_SHADOW_EXTRACTION = 50;

    private static final int ATTACK_TOTAL = 20;
    private static final int ATTACK_COOLDOWN = 40;

    private int ariseTick = 0;
    private ArisePhase arisePhase = ArisePhase.IDLE;
    private boolean arising = false;

    private int attackTick = 0;
    private int attackCooldown = 0;
    private boolean attacking = false;

    public IgrisEntity(EntityType<? extends LivingEntity> type, World world) {
        super(type, world);
    }

    public static DefaultAttributeContainer.Builder createAttributes() {
        return LivingEntity.createLivingAttributes()
                .add(EntityAttributes.MAX_HEALTH, 360.0)
                .add(EntityAttributes.ATTACK_DAMAGE, 12.0)
                .add(EntityAttributes.ARMOR, 8.0)
                .add(EntityAttributes.MOVEMENT_SPEED, 0.30);
    }

    public void startArise() {
        this.arising = true;
        this.ariseTick = 0;
        this.arisePhase = ArisePhase.ANTICIPATION;
    }

    @Override
    public void tick() {
        super.tick();
        if (getWorld().isClient || !arising) {
            return;
        }

        // Render-distance scoped AI culling: skip pathfinding/AI if no player
        // is within render distance. Prevents forcing extra chunk loads.
        ServerWorld sw = (ServerWorld) getWorld();
        int renderDistance = sw.getChunkManager().getRenderDistance();
        double cullDistSq = (renderDistance * 16.0) * (renderDistance * 16.0);
        boolean anyPlayerNear = sw.getPlayers().stream()
                .anyMatch(p -> p.squaredDistanceTo(this) <= cullDistSq);
        if (!anyPlayerNear) {
            return; // pause AI until a player comes back into range
        }

        int prev = ariseTick - 1;
        ariseTick++;

        if (ariseTick == 1) {
            sw.spawnParticles(ParticleTypes.SOUL_FIRE_FLAME, getX(), getY(), getZ(), 12, 0.35, 0.6, 0.35, 0.06);
            sw.playSound(null, getX(), getY(), getZ(), SoundEvents.ENTITY_ENDERMAN_TELEPORT, SoundCategory.HOSTILE, 1.0f, 0.8f);
        }
        if (prev < T_ANTICIPATION && ariseTick >= T_ANTICIPATION) {
            arisePhase = ArisePhase.COMMAND_SNAP;
            sw.playSound(null, getX(), getY(), getZ(), SoundEvents.ITEM_SHIELD_BLOCK, SoundCategory.HOSTILE, 1.2f, 1.0f);
        }
        if (prev < T_COMMAND_SNAP && ariseTick >= T_COMMAND_SNAP) {
            arisePhase = ArisePhase.DETONATION;
            sw.spawnParticles(ParticleTypes.EXPLOSION, getX(), getY(), getZ(), 1, 0.6, 0.6, 0.6, 0.0);
            sw.spawnParticles(ParticleTypes.DRAGON_BREATH, getX(), getY() + 1.0, getZ(), 25, 0.7, 1.2, 0.7, 0.12);
            sw.playSound(null, getX(), getY(), getZ(), SoundEvents.ENTITY_WARDEN_SONIC_BOOM, SoundCategory.HOSTILE, 1.5f, 0.7f);
        }
        if (prev < T_DETONATION && ariseTick >= T_DETONATION) {
            arisePhase = ArisePhase.SHADOW_EXTRACTION;
            sw.spawnParticles(ParticleTypes.PORTAL, getX(), getY(), getZ(), 45, 0.6, 1.2, 0.6, 0.12);
        }
        if (prev < T_SHADOW_EXTRACTION && ariseTick >= T_SHADOW_EXTRACTION) {
            arisePhase = ArisePhase.STABILIZATION;
            sw.spawnParticles(ParticleTypes.SOUL_FIRE_FLAME, getX(), getY() + 1.0, getZ(), 18, 0.35, 0.7, 0.35, 0.05);
            sw.playSound(null, getX(), getY(), getZ(), SoundEvents.ENTITY_PLAYER_LEVELUP, SoundCategory.HOSTILE, 1.0f, 1.2f);
        }
        if (ariseTick >= ARISE_TOTAL) {
            arisePhase = ArisePhase.IDLE;
            arising = false;
            ariseTick = 0;
        }

        // ---- Attack animation ----
        if (attackCooldown > 0) {
            attackCooldown--;
        }
        if (attackTick > 0) {
            attackTick--;
            if (attackTick == ATTACK_TOTAL / 2) {
                // Mid-attack: strike effect
                sw.spawnParticles(ParticleTypes.SWEEP_ATTACK, getX(), getY() + 1.0, getZ(), 8, 0.5, 0.5, 0.5, 0.1);
                sw.playSound(null, getX(), getY(), getZ(), SoundEvents.ENTITY_IRON_GOLEM_ATTACK, SoundCategory.HOSTILE, 1.0f, 1.0f);
            }
        }
    }

    public ArisePhase getArisePhase() {
        return arisePhase;
    }

    public float getAriseProgress() {
        return arising ? ariseTick / (float) ARISE_TOTAL : 0.0f;
    }

    public boolean isArising() {
        return arising;
    }

    /** Start an attack animation. Call from attack logic. */
    public void startAttack() {
        if (!attacking && attackCooldown <= 0) {
            attacking = true;
            attackTick = ATTACK_TOTAL;
            attackCooldown = ATTACK_COOLDOWN;
        }
    }

    public boolean isAttacking() {
        return attacking;
    }

    public int getAttackTick() {
        return attackTick;
    }

    @Override
    public boolean attackEntityAsMob(Entity target) {
        startAttack();
        boolean result = super.attackEntityAsMob(target);
        if (result) {
            ServerWorld sw = getServerWorld();
            if (sw != null) {
                sw.spawnParticles(ParticleTypes.CRIT, target.getX(), target.getY() + 0.5, target.getZ(), 4, 0.3, 0.3, 0.3, 0.1);
            }
        }
        return result;
    }

    /** Register attributes hook (called from AllInOneMod). */
    public static void registerAttributes() {
        // registration done in AllInOneMod via FabricDefaultAttributeRegistry
    }

    @Override
    public net.minecraft.util.Arm getMainArm() {
        return net.minecraft.util.Arm.RIGHT;
    }
}
