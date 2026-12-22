package com.allinonemod.sololeveling.entity;

import com.allinonemod.sololeveling.rank.Rank;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.attribute.DefaultAttributeContainer;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.world.World;

/** E-Rank common mob: Goblin. Weak, drops low-tier loot, extraction-eligible = false. */
public class GoblinEntity extends RankedMobEntity {
    public GoblinEntity(EntityType<? extends LivingEntity> type, World world) {
        super(type, world, Rank.E);
    }

    public static DefaultAttributeContainer.Builder createAttributes() {
        return LivingEntity.createLivingAttributes()
                .add(EntityAttributes.MAX_HEALTH, Rank.E.baseHealth())
                .add(EntityAttributes.ATTACK_DAMAGE, 3.0)
                .add(EntityAttributes.ARMOR, 1.0)
                .add(EntityAttributes.MOVEMENT_SPEED, 0.28);
    }

    @Override
    protected Item createDroppedLoot() {
        return net.minecraft.item.Items.ROTTEN_FLESH;
    }

    @Override
    public net.minecraft.util.Arm getMainArm() {
        return net.minecraft.util.Arm.RIGHT;
    }
}
