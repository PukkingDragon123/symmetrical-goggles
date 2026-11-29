package dev.lowpix.winterworks.mixin.harvester;

import dev.lowpix.winterworks.harvester.PlantDefence;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoublePlantBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Torchflowers burn whoever walks into them, grown pitcher plants keep a scheduled scent tick (harvester.PlantDefence).
 * Vanilla's torchflower (FlowerBlock), torchflower crop (CropBlock, which calls super), pitcher plant (DoublePlantBlock)
 * and pitcher crop don't override these BlockBehaviour defaults, so the hooks see them; the checks are reference
 * compares, cheap on these hot paths. The pitcher plant also random-ticks (its lower half), only to start the scent
 * tick of plants placed before this update.
 */
@Mixin(BlockBehaviour.class)
public abstract class PlantDefenceMixin {
    @Inject(method = "entityInside", at = @At("HEAD"))
    private void ww$torchflowerBurns(BlockState state, Level level, BlockPos pos, Entity entity, CallbackInfo ci) {
        if (state.is(Blocks.TORCHFLOWER) || state.is(Blocks.TORCHFLOWER_CROP)) {
            PlantDefence.entityInside(state, level, entity);
        }
    }

    @Inject(method = "onPlace", at = @At("HEAD"))
    private void ww$startScent(BlockState state, Level level, BlockPos pos, BlockState old, boolean moved, CallbackInfo ci) {
        if (level instanceof ServerLevel sl && (state.is(Blocks.PITCHER_PLANT) || state.is(Blocks.PITCHER_CROP))) {
            PlantDefence.ensureScheduled(sl, pos, state);
        }
    }

    @Inject(method = "tick", at = @At("HEAD"))
    private void ww$scentTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random, CallbackInfo ci) {
        if (state.is(Blocks.PITCHER_PLANT) || state.is(Blocks.PITCHER_CROP)) {
            PlantDefence.scentTick(level, pos, state, random);
        }
    }

    @Inject(method = "randomTick", at = @At("HEAD"))
    private void ww$restartScent(BlockState state, ServerLevel level, BlockPos pos, RandomSource random, CallbackInfo ci) {
        if (state.is(Blocks.PITCHER_PLANT)) {
            PlantDefence.ensureScheduled(level, pos, state);
        }
    }

    @Inject(method = "isRandomlyTicking", at = @At("HEAD"), cancellable = true)
    private void ww$pitcherTicks(BlockState state, CallbackInfoReturnable<Boolean> cir) {
        if (state.getBlock() == Blocks.PITCHER_PLANT && state.getValue(DoublePlantBlock.HALF) == DoubleBlockHalf.LOWER) {
            cir.setReturnValue(true);
        }
    }
}
