package dev.lowpix.winterworks.mixin.oceanfarm;

import dev.lowpix.winterworks.oceanfarm.PearlSprinklerBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.FarmBlock;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** A Pearl Sprinkler over farmland counts as water near it (docs/OCEAN_UPDATE.md section 13): asked in its random tick. */
@Mixin(FarmBlock.class)
public abstract class FarmBlockMixin {
    @Inject(method = "isNearWater", at = @At("HEAD"), cancellable = true)
    private static void ww$sprinkler(LevelReader level, BlockPos pos, CallbackInfoReturnable<Boolean> cir) {
        if (level instanceof ServerLevel server && PearlSprinklerBlock.waters(server, pos)) {
            cir.setReturnValue(true);
        }
    }
}
