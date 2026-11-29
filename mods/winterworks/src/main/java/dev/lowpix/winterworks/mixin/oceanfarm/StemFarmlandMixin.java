package dev.lowpix.winterworks.mixin.oceanfarm;

import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import dev.lowpix.winterworks.registry.OceanFarmBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.AttachedStemBlock;
import net.minecraft.world.level.block.PitcherCropBlock;
import net.minecraft.world.level.block.StemBlock;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/** Melon and pumpkin stems and pitcher crops grow on Enriched Farmland too (docs/OCEAN_UPDATE.md section 13). */
@Mixin({StemBlock.class, AttachedStemBlock.class, PitcherCropBlock.class})
public abstract class StemFarmlandMixin {
    @ModifyReturnValue(method = "mayPlaceOn", at = @At("RETURN"))
    private boolean ww$enriched(boolean ok, BlockState state, BlockGetter level, BlockPos pos) {
        return ok || state.is(OceanFarmBlocks.ENRICHED_FARMLAND);
    }
}
