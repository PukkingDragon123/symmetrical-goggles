package dev.lowpix.winterworks.mixin.whale;

import com.llamalad7.mixinextras.sugar.Local;
import net.minecraft.core.Registry;
import net.minecraft.gametest.framework.GameTestServer;
import net.minecraft.server.WorldLoader;
import net.minecraft.world.level.dimension.LevelStem;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

/**
 * GameTests only: vanilla's test server builds its world from the flat preset's three dimensions alone, so data-pack
 * dimensions (the whale's belly, {@code winterworks:whale_belly}) are missing there. This hands the preset the data
 * packs' dimensions too, as a normal world load does, so the belly can be tested. The lambda is targeted by its
 * intermediary name (the same in development and production); if it is not found, nothing changes.
 */
@Mixin(GameTestServer.class)
public abstract class GameTestBellyMixin {
    @ModifyArg(method = "method_40377", remap = false, require = 0, at = @At(value = "INVOKE", remap = true,
            target = "Lnet/minecraft/world/level/levelgen/WorldDimensions;bake(Lnet/minecraft/core/Registry;)Lnet/minecraft/world/level/levelgen/WorldDimensions$Complete;"))
    private static Registry<LevelStem> winterworks$bellyInTests(Registry<LevelStem> empty, @Local(argsOnly = true) WorldLoader.DataLoadContext ctx) {
        return ctx.datapackDimensions().registryOrThrow(net.minecraft.core.registries.Registries.LEVEL_STEM);
    }
}
