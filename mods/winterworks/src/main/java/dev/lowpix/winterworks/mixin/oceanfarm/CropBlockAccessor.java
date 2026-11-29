package dev.lowpix.winterworks.mixin.oceanfarm;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.CropBlock;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Invoker;

/** Vanilla's crop growth speed, for the GameTests (test.OceanFarmTests). */
@Mixin(CropBlock.class)
public interface CropBlockAccessor {
    @Invoker("getGrowthSpeed")
    static float ww$growthSpeed(Block block, BlockGetter level, BlockPos pos) {
        throw new AssertionError();
    }
}
