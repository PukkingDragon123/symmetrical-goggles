package dev.lowpix.winterworks.mixin.oceanfarm;

import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import dev.lowpix.winterworks.oceanfarm.EnrichedFarmlandBlock;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/**
 * A ripe crop on Enriched Farmland drops one more of its produce (docs/OCEAN_UPDATE.md section 13), however it is
 * broken: by hand, water, pistons, villagers or the Harvester (they all go through a block's drops).
 */
@Mixin(BlockBehaviour.class)
public abstract class CropBonusDropMixin {
    @ModifyReturnValue(method = "getDrops", at = @At("RETURN"))
    private List<ItemStack> ww$enrichedBonus(List<ItemStack> drops, BlockState state, LootParams.Builder params) {
        if (!(state.getBlock() instanceof CropBlock)) {
            return drops;
        }
        Vec3 at = params.getOptionalParameter(LootContextParams.ORIGIN);
        if (at == null) {
            return drops;
        }
        ItemStack bonus = EnrichedFarmlandBlock.bonus(state, params.getLevel(), BlockPos.containing(at), drops);
        if (bonus.isEmpty()) {
            return drops;
        }
        List<ItemStack> out = new ArrayList<>(drops);
        out.add(bonus);
        return out;
    }
}
