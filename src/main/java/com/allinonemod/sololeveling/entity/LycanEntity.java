package com.allinonemod.sololeveling.entity;

import com.allinonemod.sololeveling.rank.Rank;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.attribute.DefaultAttributeContainer;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.world.World;

/** D-Rank mid mob: Steel-Fanged Lycan. Faster, extraction-eligible = false. */
public class LycanEntity extends RankedMobEntity {
    public LycanEntity(EntityType<? extends LivingEntity> type, World world) {
        super(type, world, Rank.D);
    }

    public static DefaultAttributeContainer.Builder createAttributes() {
        return LivingEntity.createLivingAttributes()
                .add(EntityAttributes.MAX_HEALTH, Rank.D.baseHealth())
                .add(EntityAttributes.ATTACK_DAMAGE, 6.0)
                .add(EntityAttributes.ARMOR, 2.0)
                .add(EntityAttributes.MOVEMENT_SPEED, 0.34);
    }

    @Override
    protected Item createDroppedLoot() {
        return net.minecraft.item.Items.RABBIT_HIDE;
    }

    @Override
    public net.minecraft.util.Arm getMainArm() {
        return net.minecraft.util.Arm.RIGHT;
    }
}
