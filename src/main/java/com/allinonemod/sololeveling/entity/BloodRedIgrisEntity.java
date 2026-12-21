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
                .add(EntityAttributes.GENERIC_MAX_HEALTH, Rank.S.baseHealth())
                .add(EntityAttributes.GENERIC_ATTACK_DAMAGE, 16.0)
                .add(EntityAttributes.GENERIC_ARMOR, 8.0)
                .add(EntityAttributes.GENERIC_MOVEMENT_SPEED, 0.26);
    }

    @Override
    protected Item createDroppedLoot() {
        return net.minecraft.item.Items.IRON_SWORD;
    }
}
