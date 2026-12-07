package dev.lowpix.winterworks.mixin.fletching;

import com.llamalad7.mixinextras.sugar.Local;
import dev.lowpix.winterworks.fletching.ArrowSpec;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.entity.projectile.Arrow;
import net.minecraft.world.entity.projectile.SpectralArrow;
import net.minecraft.world.item.ProjectileWeaponItem;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

/**
 * Plain feathers make arrows slightly faster (docs/feathers/FLETCHING.md "Stats"), the vanilla arrow included: a vanilla
 * arrow (plain, tipped or spectral) shot by a player from a bow or crossbow leaves 5 % faster, and its base damage is
 * divided by the same amount so it still hits as hard as vanilla. Our own arrows scale themselves in FletchedArrow#shoot.
 */
@Mixin(ProjectileWeaponItem.class)
abstract class FeatherSpeedMixin {
    @ModifyArg(method = "shoot", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/server/level/ServerLevel;addFreshEntity(Lnet/minecraft/world/entity/Entity;)Z"))
    private Entity ww$featherSpeed(Entity projectile, @Local(argsOnly = true, ordinal = 0) LivingEntity shooter) {
        if (shooter instanceof Player && (projectile.getClass() == Arrow.class || projectile.getClass() == SpectralArrow.class)) {
            float k = ArrowSpec.PLAIN.speed();
            projectile.setDeltaMovement(projectile.getDeltaMovement().scale(k));
            AbstractArrow arrow = (AbstractArrow) projectile;
            arrow.setBaseDamage(arrow.getBaseDamage() / k);
        }
        return projectile;
    }
}
