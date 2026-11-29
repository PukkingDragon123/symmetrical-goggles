package dev.lowpix.winterworks.mixin.harvester;

import dev.lowpix.winterworks.harvester.PlantDefence;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.PitcherCropBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * A mature pitcher crop's lower half keeps random-ticking (vanilla stops at the last stage; its own randomTick does
 * nothing then), only so that crops grown before this update start their scent tick (harvester.PlantDefence).
 */
@Mixin(PitcherCropBlock.class)
public abstract class PitcherCropScentMixin {
    @Inject(method = "isRandomlyTicking", at = @At("RETURN"), cancellable = true)
    private void ww$matureTicks(BlockState state, CallbackInfoReturnable<Boolean> cir) {
        if (!cir.getReturnValueZ() && state.getValue(PitcherCropBlock.HALF) == DoubleBlockHalf.LOWER) {
            cir.setReturnValue(true);
        }
    }

    @Inject(method = "randomTick", at = @At("HEAD"))
    private void ww$restartScent(BlockState state, ServerLevel level, BlockPos pos, RandomSource random, CallbackInfo ci) {
        PlantDefence.ensureScheduled(level, pos, state);
    }
}
