package com.allinonemod.sololeveling.item;

import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.text.Text;
import net.minecraft.util.UseAction;
import net.minecraft.world.World;

/**
 * Mana potion: restores the player's system MP (stubbed stat) and plays a
 * drink sound. Full mana pool + HUD integration is stubbed for the client.
 */
public class ManaPotionItem extends Item {
    public ManaPotionItem(Settings settings) {
        super(settings);
    }

    @Override
    public ItemStack finishUsing(ItemStack stack, World world, LivingEntity user) {
        if (!world.isClient && user instanceof PlayerEntity player) {
            // TODO: restore MP from com.allinonemod.sololeveling.progression.PlayerProgression (MP field).
            player.sendMessage(Text.literal("§b[SYSTEM] Mana restored (stub)."));
        }
        return super.finishUsing(stack, world, user);
    }

    @Override
    public int getMaxUseTime(ItemStack stack) {
        return 32;
    }

    @Override
    public UseAction getUseAction(ItemStack stack) {
        return UseAction.DRINK;
    }
}
