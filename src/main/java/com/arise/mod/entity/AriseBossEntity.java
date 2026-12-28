package com.arise.mod.entity;

import com.arise.mod.boss.AriseBoss;
import com.arise.mod.boss.BossPhaseService;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.mob.ZombieEntity;
import net.minecraft.registry.Registries;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.world.World;

/**
 * Arise boss mob. Uses the Bedrock canonical entity id ({@code sl:<path>}) so
 * Rust tables (boss XP, boss-to-shadow mapping, phase transition) can be
 * queried without translation tables on the Java side.
 */
public class AriseBossEntity extends AriseMobEntity implements AriseBoss {
    /** Strict HP ratio gate matching the Rust/Rockbedrock {@code < 0.30} rule. */
    private static final float PHASE_GATE_RATIO = 0.30f;
    /** How often (in ticks) the phase gate is evaluated while in phase 1. */
    private static final int PHASE_CHECK_INTERVAL = 20;

    private int arisePhase = 1;
    private boolean ariseDeathHandled;

    public AriseBossEntity(EntityType<? extends ZombieEntity> entityType, World world) {
        super(entityType, world);
        this.setPersistent();
    }

    @Override
    public String ariseBossId() {
        Identifier id = Registries.ENTITY_TYPE.getId(this.getType());
        String path = id != null ? id.getPath() : "unknown";
        return "sl:" + path;
    }

    @Override
    public int arisePhase() {
        return this.arisePhase;
    }

    @Override
    public void ariseSetPhase(int phase) {
        if (phase >= 2) {
            this.arisePhase = 2;
        }
    }

    /** Idempotency flag for the boss death hook (XP + shadow extraction run once). */
    public boolean ariseDeathHandled() {
        return this.ariseDeathHandled;
    }

    public void ariseMarkDeathHandled() {
        this.ariseDeathHandled = true;
    }

    @Override
    public void tick() {
        super.tick();
        if (!(this.getEntityWorld() instanceof ServerWorld) || this.arisePhase >= 2) {
            return;
        }
        // Cheap local gate: only ask Rust once per second while the boss is
        // alive and already below 30% health. Rust makes the final decision
        // (strict < 0.30, dead bosses never transition, phase 2 idempotent).
        if (this.age % PHASE_CHECK_INTERVAL != 0) {
            return;
        }
        float maxHealth = this.getMaxHealth();
        float health = this.getHealth();
        if (maxHealth > 0.0f && health > 0.0f && health < maxHealth * PHASE_GATE_RATIO) {
            BossPhaseService.evaluate(this, null);
        }
    }
}
