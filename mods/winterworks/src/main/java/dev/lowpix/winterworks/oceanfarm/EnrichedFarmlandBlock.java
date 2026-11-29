package dev.lowpix.winterworks.oceanfarm;

import com.mojang.serialization.MapCodec;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.FarmBlock;
import net.minecraft.world.level.block.state.BlockState;
import dev.lowpix.winterworks.registry.OceanFarmBlocks;

/**
 * Enriched Farmland (docs/OCEAN_UPDATE.md section 13): farmland worked with Shell Grit, speckled with pale grit. It is
 * farmland in every way (crops are planted on it, it is watered and dries like farmland, through
 * mixin.oceanfarm.CropFarmlandMixin and friends), except that trampling never turns it back to dirt, and a fully grown
 * crop on it drops one more of its produce ({@link #bonus}, through mixin.oceanfarm.BlockDropsMixin).
 */
public class EnrichedFarmlandBlock extends FarmBlock {
    @SuppressWarnings("unchecked")
    public static final MapCodec<FarmBlock> CODEC = (MapCodec<FarmBlock>) (MapCodec<?>) simpleCodec(EnrichedFarmlandBlock::new);

    public EnrichedFarmlandBlock(Properties p) {
        super(p);
    }

    @Override
    public MapCodec<FarmBlock> codec() {
        return CODEC;
    }

    /** Trampling never turns it to dirt: only the fall itself counts. */
    @Override
    public void fallOn(Level level, BlockState state, BlockPos pos, Entity entity, float distance) {
        entity.causeFallDamage(distance, 1.0f, entity.damageSources().fall());
    }

    /** Is this farmland (vanilla's or enriched)? */
    public static boolean isFarmland(BlockState s) {
        return s.is(Blocks.FARMLAND) || s.is(OceanFarmBlocks.ENRICHED_FARMLAND);
    }

    /**
     * The extra drop of a ripe crop at `pos` on enriched farmland: one more of its produce (wheat, a carrot, a potato, a
     * beetroot; for other crops whatever they drop that isn't their seed, else the seed), or empty.
     */
    public static ItemStack bonus(BlockState state, ServerLevel level, BlockPos pos, List<ItemStack> drops) {
        if (!(state.getBlock() instanceof CropBlock crop) || !crop.isMaxAge(state) || !level.getBlockState(pos.below()).is(OceanFarmBlocks.ENRICHED_FARMLAND)) {
            return ItemStack.EMPTY;
        }
        Item produce = produceOf(state.getBlock(), crop.getCloneItemStack(level, pos, state).getItem(), drops);
        return produce == Items.AIR ? ItemStack.EMPTY : new ItemStack(produce);
    }

    private static Item produceOf(Block block, Item seed, List<ItemStack> drops) {
        if (block == Blocks.WHEAT) {
            return Items.WHEAT;
        }
        if (block == Blocks.CARROTS) {
            return Items.CARROT;
        }
        if (block == Blocks.POTATOES) {
            return Items.POTATO;
        }
        if (block == Blocks.BEETROOTS) {
            return Items.BEETROOT;
        }
        for (ItemStack s : drops) {
            if (!s.isEmpty() && s.getItem() != seed && s.getItem() != Items.POISONOUS_POTATO) {
                return s.getItem();
            }
        }
        return drops.stream().anyMatch(s -> s.is(seed)) ? seed : BuiltInRegistries.ITEM.get(BuiltInRegistries.BLOCK.getKey(block));
    }
}
