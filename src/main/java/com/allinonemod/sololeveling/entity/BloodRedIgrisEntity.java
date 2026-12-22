package com.allinonemod.sololeveling.entity;

import com.allinonemod.sololeveling.rank.Rank;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.attribute.DefaultAttributeContainer;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.world.World;

/**
 * A/S-Rank boss: Blood-Red Commander Igris. High-tier extraction target and
 * the boss template that players must earn before commanding the shadow Igris.
 */
public class BloodRedIgrisEntity extends RankedMobEntity {
    public BloodRedIgrisEntity(EntityType<? extends LivingEntity> type, World world) {
        super(type, world, Rank.S);
    }

    public static DefaultAttributeContainer.Builder createAttributes() {
        return LivingEntity.createLivingAttributes()
                .add(EntityAttributes.MAX_HEALTH, Rank.S.baseHealth())
                .add(EntityAttributes.ATTACK_DAMAGE, 16.0)
                .add(EntityAttributes.ARMOR, 8.0)
                .add(EntityAttributes.MOVEMENT_SPEED, 0.26);
    }

    @Override
    protected Item createDroppedLoot() {
        return net.minecraft.item.Items.IRON_SWORD;
    }

    @Override
    public net.minecraft.util.Arm getMainArm() {
        return net.minecraft.util.Arm.RIGHT;
    }
}
