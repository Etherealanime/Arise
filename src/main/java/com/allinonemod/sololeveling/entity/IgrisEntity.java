package com.allinonemod.sololeveling.entity;

import net.minecraft.entity.EntityClassification;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.SpawnReason;
import net.minecraft.entity.attribute.DefaultAttributeContainer;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.util.Identifier;
import net.minecraft.world.World;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Shadow Commander Igris - the Solo Leveling shadow guardian summoned via Sneak + System Tablet.
 *
 * <p>This is the <b>common (server + client)</b> entity class. It owns the ARISE! animation state
 * machine and triggers the server-side particles / sounds for the 3.0s summon sequence. Visual
 * posing is deliberately separated into the client-side {@code IgrisModel} / {@code IgrisRenderer}
 * so a Blender-exported mesh can be dropped in later without touching this class.
 *
 * <h2>3.0s ARISE! sequence (60 ticks @ 20 tps)</h2>
 * <table>
 *   <tr><th>Phase</th><th>Ticks</th><th>Duration</th><th>Visual intent</th></tr>
 *   <tr><td>ANTICIPATION</td><td>0 - 19</td><td>1.0s</td><td>Crouch + charge, dark soul-fire particles rise</td></tr>
 *   <tr><td>COMMAND_SNAP</td><td>20 - 24</td><td>0.25s</td><td>Sharp command snap, shield-block "snap" sound</td></tr>
 *   <tr><td>DETONATION</td><td>25 - 39</td><td>0.75s</td><td>Shockwave explosion + dragon breath burst</td></tr>
 *   <tr><td>SHADOW_EXTRACTION</td><td>40 - 49</td><td>0.5s</td><td>Rise from shadow portal, portal particles</td></tr>
 *   <tr><td>STABILIZATION</td><td>50 - 59</td><td>0.5s</td><td>Settle into idle guardian pose, level-up chime</td></tr>
 * </table>
 */
public class IgrisEntity extends LivingEntity {
    private static final Logger LOGGER = LoggerFactory.getLogger("allinonemod");
    public static final Identifier ID = Identifier.of("allinonemod", "igris");

    public enum ArisePhase {
        IDLE,
        ANTICIPATION,
        COMMAND_SNAP,
        DETONATION,
        SHADOW_EXTRACTION,
        STABILIZATION
    }

    // 3.0s @ 20 ticks-per-second = 60 ticks total
    private static final int ARISE_TOTAL = 60;
    private static final int T_ANTICIPATION = 20;
    private static final int T_COMMAND_SNAP = 25;
    private static final int T_DETONATION = 40;
    private static final int T_SHADOW_EXTRACTION = 50;

    private int ariseTick = 0;
    private ArisePhase arisePhase = ArisePhase.IDLE;
    private boolean arising = false;

    public IgrisEntity(EntityType<? extends LivingEntity> type, World world) {
        super(type, world);
    }

    /**
     * Registers the Igris entity type and its default attributes.
     */
    public static EntityType<IgrisEntity> register() {
        RegistryKey<EntityType<?>> key = RegistryKey.of(RegistryKeys.ENTITY_TYPE, ID);
        EntityType<IgrisEntity> type = EntityType.Builder.create(EntityClassification.MONSTER, IgrisEntity::new)
                .dimensions(0.7f, 1.9f)
                .build(key);
        return (EntityType<IgrisEntity>) Registry.register(Registries.ENTITY_TYPE, key, type);
    }

    public static DefaultAttributeContainer.Builder createAttributes() {
        return LivingEntity.createLivingAttributes()
                .add(EntityAttributes.GENERIC_MAX_HEALTH, 360.0)
                .add(EntityAttributes.GENERIC_ATTACK_DAMAGE, 12.0)
                .add(EntityAttributes.GENERIC_ARMOR, 8.0)
                .add(EntityAttributes.GENERIC_MOVEMENT_SPEED, 0.30);
    }

    /** Starts the 3.0s ARISE! sequence from the IDLE state. */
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

        ServerWorld sw = (ServerWorld) getWorld();
        int prevTick = ariseTick - 1;
        ariseTick++;

        // ---- Phase entrance effects (triggered exactly once on phase transition) ----

        if (ariseTick == 1) {
            // Anticipation begins: charge up with dark soul fire
            sw.spawnParticles(ParticleTypes.SOUL_FIRE_FLAME, getX(), getY(), getZ(), 12, 0.35, 0.6, 0.35, 0.06);
            sw.playSound(null, getX(), getY(), getZ(), SoundEvents.ENTITY_ENDERMAN_TELEPORT, SoundCategory.HOSTILE, 1.0f, 0.8f);
        }

        if (prevTick < T_ANTICIPATION && ariseTick >= T_ANTICIPATION) {
            this.arisePhase = ArisePhase.COMMAND_SNAP;
            sw.spawnParticles(ParticleTypes.ENTITY_EFFECT, getX(), getY(), getZ(), 10, 0.4, 0.4, 0.4, 0.1);
            sw.playSound(null, getX(), getY(), getZ(), SoundEvents.ITEM_SHIELD_BLOCK, SoundCategory.HOSTILE, 1.2f, 1.0f);
        }

        if (prevTick < T_COMMAND_SNAP && ariseTick >= T_COMMAND_SNAP) {
            this.arisePhase = ArisePhase.DETONATION;
            sw.spawnParticles(ParticleTypes.EXPLOSION, getX(), getY(), getZ(), 1, 0.6, 0.6, 0.6, 0.0);
            sw.spawnParticles(ParticleTypes.DRAGON_BREATH, getX(), getY() + 1.0, getZ(), 25, 0.7, 1.2, 0.7, 0.12);
            sw.playSound(null, getX(), getY(), getZ(), SoundEvents.ENTITY_WARDEN_SONIC_BOOM, SoundCategory.HOSTILE, 1.5f, 0.7f);
        }

        if (prevTick < T_DETONATION && ariseTick >= T_DETONATION) {
            this.arisePhase = ArisePhase.SHADOW_EXTRACTION;
            sw.spawnParticles(ParticleTypes.PORTAL, getX(), getY(), getZ(), 45, 0.6, 1.2, 0.6, 0.12);
            sw.playSound(null, getX(), getY(), getZ(), SoundEvents.BLOCK_PORTAL_AMBIENT, SoundCategory.HOSTILE, 1.0f, 0.6f);
        }

        if (prevTick < T_SHADOW_EXTRACTION && ariseTick >= T_SHADOW_EXTRACTION) {
            this.arisePhase = ArisePhase.STABILIZATION;
            sw.spawnParticles(ParticleTypes.SOUL_FIRE_FLAME, getX(), getY() + 1.0, getZ(), 18, 0.35, 0.7, 0.35, 0.05);
            sw.playSound(null, getX(), getY(), getZ(), SoundEvents.ENTITY_PLAYER_LEVELUP, SoundCategory.HOSTILE, 1.0f, 1.2f);
        }

        if (ariseTick >= ARISE_TOTAL) {
            this.arisePhase = ArisePhase.IDLE;
            this.arising = false;
            this.ariseTick = 0;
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
}
