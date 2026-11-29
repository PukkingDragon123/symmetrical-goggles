package dev.lowpix.winterworks.mixin.ocean;

import dev.lowpix.winterworks.ocean.CalmSeas;
import dev.lowpix.winterworks.registry.OceanEffects;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Calm Seas being put on a living entity (any way: drunk, splashed, a cloud, an arrow) tells ocean.CalmSeas. */
@Mixin(LivingEntity.class)
public abstract class CalmSeasMixin {
    @Inject(method = "addEffect(Lnet/minecraft/world/effect/MobEffectInstance;Lnet/minecraft/world/entity/Entity;)Z", at = @At("HEAD"))
    private void ww$calmSeas(MobEffectInstance effect, Entity source, CallbackInfoReturnable<Boolean> cir) {
        LivingEntity self = (LivingEntity) (Object) this;
        if (!self.level().isClientSide && effect.is(OceanEffects.CALM_SEAS) && self.canBeAffected(effect)) {
            CalmSeas.calmed(self, source);
        }
    }
}
