package com.arise.mod.mixin;

import com.arise.mod.boss.BossHooks;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.damage.DamageSource;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Boss death hook. Injects at the head of {@code LivingEntity#onDeath} and
 * forwards Arise bosses to {@link BossHooks}; idempotency is enforced by the
 * boss entity's {@code ariseDeathHandled} flag, so the hook is safe even if
 * the method is invoked more than once.
 */
@Mixin(LivingEntity.class)
public abstract class LivingEntityMixin {
    @Inject(method = "onDeath", at = @At("HEAD"))
    private void arise$onDeath(DamageSource source, CallbackInfo ci) {
        BossHooks.onLivingDeath((LivingEntity) (Object) this);
    }
}
