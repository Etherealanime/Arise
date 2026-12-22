package com.allinonemod.sololeveling.item;

import com.allinonemod.sololeveling.network.PacketHandlers;
import com.allinonemod.sololeveling.progression.PlayerProgression;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.Text;
import net.minecraft.util.UseAction;
import net.minecraft.world.World;

/**
 * Mana potion: restores the player's system MP via
 * {@link PlayerProgression#restoreMana(ServerPlayerEntity, int)}.
 */
public class ManaPotionItem extends Item {
    public ManaPotionItem(Settings settings) {
        super(settings);
    }

    @Override
    public ItemStack finishUsing(ItemStack stack, World world, LivingEntity user) {
        if (!world.getEntityWorld().isClient && user instanceof PlayerEntity player) {
            PlayerProgression.restoreMana(player, 40);
            player.sendMessage(Text.literal(
                    "§b[SYSTEM] §aMana restored: §b" + PlayerProgression.getMana(player)
                            + " / " + PlayerProgression.getManaMax(player)));
            player.getServerWorld().playSound(null, player.getX(), player.getY(), player.getZ(),
                    SoundEvents.ENTITY_PLAYER_BURP, SoundCategory.PLAYERS, 0.5f, 1.0f);
            // Sync updated mana to client
            PacketHandlers.sendPlayerStateSync(player);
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
