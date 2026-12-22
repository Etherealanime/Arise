package com.allinonemod.sololeveling.entity;

import com.allinonemod.sololeveling.rank.Rank;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.attribute.DefaultAttributeContainer;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.item.Item;
import net.minecraft.world.World;

/** C-Rank mini-boss: Kasaka the Venom-Fanged. Source of kasaka_fang. */
public class KasakaVenomFangEntity extends RankedMobEntity {
    public KasakaVenomFangEntity(EntityType<? extends LivingEntity> type, World world) {
        super(type, world, Rank.C);
    }

    public static DefaultAttributeContainer.Builder createAttributes() {
        return LivingEntity.createLivingAttributes()
                .add(EntityAttributes.MAX_HEALTH, Rank.C.baseHealth())
                .add(EntityAttributes.ATTACK_DAMAGE, 10.0)
                .add(EntityAttributes.ARMOR, 4.0)
                .add(EntityAttributes.MOVEMENT_SPEED, 0.30);
    }

    @Override
    protected Item createDroppedLoot() {
        return AllInOneMod.KASAKA_FANG;
    }

    @Override
    public net.minecraft.util.Arm getMainArm() {
        return net.minecraft.util.Arm.RIGHT;
    }
}
