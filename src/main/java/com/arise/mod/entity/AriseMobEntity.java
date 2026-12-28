package com.arise.mod.entity;

import net.minecraft.entity.EntityType;
import net.minecraft.entity.ai.goal.ActiveTargetGoal;
import net.minecraft.entity.ai.goal.LookAtEntityGoal;
import net.minecraft.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.entity.ai.goal.RevengeGoal;
import net.minecraft.entity.ai.goal.SwimGoal;
import net.minecraft.entity.ai.goal.WanderAroundFarGoal;
import net.minecraft.entity.attribute.DefaultAttributeContainer;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.mob.HostileEntity;
import net.minecraft.entity.mob.ZombieEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.world.World;

/**
 * Shared Arise humanoid mob (reuses the vanilla zombie biped model/texture
 * layers so every Arise entity renders without custom model JSON). Daylight
 * burning and water conversion are disabled; goals are a small, predictable
 * melee kit so server tick cost stays flat.
 */
public class AriseMobEntity extends ZombieEntity {
    public AriseMobEntity(EntityType<? extends ZombieEntity> entityType, World world) {
        super(entityType, world);
        this.setCanPickUpLoot(false);
    }

    /** Default attributes for regular Arise mobs; bosses pass larger values. */
    public static DefaultAttributeContainer.Builder createAriseAttributes(
            double maxHealth, double attackDamage, double movementSpeed, double armor) {
        return HostileEntity.createHostileAttributes()
                .add(EntityAttributes.MAX_HEALTH, maxHealth)
                .add(EntityAttributes.ATTACK_DAMAGE, attackDamage)
                .add(EntityAttributes.MOVEMENT_SPEED, movementSpeed)
                .add(EntityAttributes.ARMOR, armor)
                .add(EntityAttributes.FOLLOW_RANGE, 32.0);
    }

    @Override
    protected boolean burnsInDaylight() {
        return false;
    }

    @Override
    protected void convertInWater(ServerWorld world) {
        // Arise mobs never turn into drowned.
    }

    @Override
    protected void initGoals() {
        this.goalSelector.add(0, new SwimGoal(this));
        this.goalSelector.add(2, new MeleeAttackGoal(this, 1.0, false));
        this.goalSelector.add(7, new WanderAroundFarGoal(this, 0.8));
        this.goalSelector.add(8, new LookAtEntityGoal(this, PlayerEntity.class, 8.0f));
        this.targetSelector.add(1, new RevengeGoal(this));
        this.targetSelector.add(2, new ActiveTargetGoal<>(this, PlayerEntity.class, true));
    }
}
