package com.arise.mod.mixin;

import com.arise.mod.entity.ShadowSoldierEntity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.entity.player.PlayerEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Shadow target guard: shadows never pick players as their own target. The
 * owner (or a server-side skill / extraction effect) assigns their target,
 * matching the Bedrock shadow legion command model. Cheap: one instanceof
 * check per {@code setTarget} call.
 */
@Mixin(MobEntity.class)
public abstract class MobEntityMixin {
    @Inject(method = "setTarget", at = @At("HEAD"), cancellable = true)
    private void arise$guardShadowTarget(LivingEntity target, CallbackInfo ci) {
        if ((Object) this instanceof ShadowSoldierEntity && target instanceof PlayerEntity) {
            ci.cancel();
        }
    }
}
