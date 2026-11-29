package dev.lowpix.winterworks.mixin.oceanfarm;

import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import dev.lowpix.winterworks.oceanfarm.EnrichedFarmlandBlock;
import dev.lowpix.winterworks.oceanfarm.Greenhouse;
import dev.lowpix.winterworks.registry.OceanFarmBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Crops on Enriched Farmland, under Greenhouse Glass and in the cold (docs/OCEAN_UPDATE.md section 13): crops may be
 * planted on enriched farmland and count it as farmland for their growth speed; the growth speed (shared with stems and
 * pitcher crops) is scaled by Greenhouse#growthFactor; a snowstorm may freeze an exposed crop back (Greenhouse#freeze).
 */
@Mixin(CropBlock.class)
public abstract class CropGrowthMixin {
    @ModifyReturnValue(method = "mayPlaceOn", at = @At("RETURN"))
    private boolean ww$enriched(boolean ok, BlockState state, BlockGetter level, BlockPos pos) {
        return ok || state.is(OceanFarmBlocks.ENRICHED_FARMLAND);
    }

    @WrapOperation(method = "getGrowthSpeed", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/level/block/state/BlockState;is(Lnet/minecraft/world/level/block/Block;)Z"))
    private static boolean ww$enrichedIsFarmland(BlockState state, Block block, Operation<Boolean> original) {
        return original.call(state, block) || block == Blocks.FARMLAND && EnrichedFarmlandBlock.isFarmland(state);
    }

    @ModifyReturnValue(method = "getGrowthSpeed", at = @At("RETURN"))
    private static float ww$greenhouse(float speed, Block block, BlockGetter level, BlockPos pos) {
        return speed * Greenhouse.growthFactor(level, pos);
    }

    @Inject(method = "randomTick", at = @At("HEAD"), cancellable = true)
    private void ww$freeze(BlockState state, ServerLevel level, BlockPos pos, RandomSource random, CallbackInfo ci) {
        if (Greenhouse.freeze(state, level, pos, random)) {
            ci.cancel();
        }
    }
}
