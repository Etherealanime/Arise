package com.arise.mod.entity;

import net.minecraft.entity.EntityType;
import net.minecraft.entity.ai.goal.LookAtEntityGoal;
import net.minecraft.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.entity.ai.goal.SwimGoal;
import net.minecraft.entity.ai.goal.WanderAroundFarGoal;
import net.minecraft.entity.mob.ZombieEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.world.World;

import java.util.UUID;

/**
 * Summoned shadow soldier (all four shadow variants share this class and vary
 * only by texture through their entity type). Shadows never target players on
 * their own: the owner's attacks and extraction order assign their target,
 * mirroring the Bedrock shadow legion's command model.
 */
public class ShadowSoldierEntity extends AriseMobEntity {
    private UUID ariseOwner;
    private int ariseLifetime;

    public ShadowSoldierEntity(EntityType<? extends ZombieEntity> entityType, World world) {
        super(entityType, world);
        this.setPersistent();
    }

    /** Mark this shadow as owned by {@code owner} for {@code lifetimeTicks}. */
    public void ariseBind(UUID owner, int lifetimeTicks) {
        this.ariseOwner = owner;
        this.ariseLifetime = Math.max(1, lifetimeTicks);
    }

    public UUID ariseOwner() {
        return this.ariseOwner;
    }

    @Override
    protected void initGoals() {
        this.goalSelector.add(0, new SwimGoal(this));
        this.goalSelector.add(2, new MeleeAttackGoal(this, 1.25, true));
        this.goalSelector.add(7, new WanderAroundFarGoal(this, 0.7));
        this.goalSelector.add(8, new LookAtEntityGoal(this, PlayerEntity.class, 12.0f));
    }

    @Override
    public void tick() {
        super.tick();
        if (this.getEntityWorld() instanceof ServerWorld world) {
            // Particles are emitted once per second to keep bandwidth minimal.
            if (this.age % 20 == 0) {
                world.spawnParticles(ParticleTypes.SMOKE,
                        this.getX(), this.getY() + 1.0, this.getZ(), 2, 0.2, 0.3, 0.2, 0.01);
            }
            if (this.ariseOwner != null && this.age > 20) {
                this.ariseLifetime--;
                if (this.ariseLifetime <= 0) {
                    world.spawnParticles(ParticleTypes.SMOKE,
                            this.getX(), this.getY() + 0.8, this.getZ(), 16, 0.4, 0.6, 0.4, 0.02);
                    this.discard();
                }
            }
        }
    }
}
