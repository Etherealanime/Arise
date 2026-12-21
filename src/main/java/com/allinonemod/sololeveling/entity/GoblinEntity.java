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
                .add(EntityAttributes.GENERIC_MAX_HEALTH, Rank.E.baseHealth())
                .add(EntityAttributes.GENERIC_ATTACK_DAMAGE, 3.0)
                .add(EntityAttributes.GENERIC_ARMOR, 1.0)
                .add(EntityAttributes.GENERIC_MOVEMENT_SPEED, 0.28);
    }

    @Override
    protected Item createDroppedLoot() {
        return net.minecraft.item.Items.ROTTEN_FLESH;
    }
}
