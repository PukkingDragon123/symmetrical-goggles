package dev.lowpix.winterworks.oceanfarm;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.registry.OceanFarmBlocks;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BrushableBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;
import net.minecraft.world.level.storage.loot.LootTable;

/**
 * Worldgen of the oysters and sea glass (docs/OCEAN_UPDATE.md section 13; placed features from
 * tools/data_ocean_farm.py), both vegetal decoration and both clipped to the chunk being decorated:
 * <ul>
 * <li>{@code oyster_patch}: a patch of 3-8 spots of pearl oysters (1-4 to a spot, most often 2 or 3) on a sand or
 * gravel floor between y {@link #OYSTER_LOW} and the surface (warm and lukewarm reefs, and the shallow shelf of the
 * temperate ocean), their pearls at every stage, a few ripe; they glow softly in the water.</li>
 * <li>{@code beach_sea_glass}: on beaches, now and then a pebble or a little pile of sea glass on the sand (green most
 * often, then white, aqua, amber), and sometimes a block of suspicious sand just under it
 * ({@code archaeology/beach_sand}: more sea glass, shell fragments, the odd nautilus shell).</li>
 * </ul>
 */
public final class OceanFarmWorldgen {
    public static final int OYSTER_LOW = 38;
    public static final ResourceKey<LootTable> BEACH_SAND = ResourceKey.create(Registries.LOOT_TABLE, Winterworks.id("archaeology/beach_sand"));
    public static final Feature<NoneFeatureConfiguration> OYSTER_PATCH = reg("oyster_patch", OceanFarmWorldgen::oysters);
    public static final Feature<NoneFeatureConfiguration> BEACH_SEA_GLASS = reg("beach_sea_glass", OceanFarmWorldgen::seaGlass);

    private OceanFarmWorldgen() {}

    private interface Place {
        boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx);
    }

    private static Feature<NoneFeatureConfiguration> reg(String name, Place p) {
        return Registry.register(BuiltInRegistries.FEATURE, Winterworks.id(name), new Feature<>(NoneFeatureConfiguration.CODEC) {
            @Override
            public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
                return p.place(ctx);
            }
        });
    }

    static void init() {}

    private static boolean water(BlockState s) {
        return s.is(Blocks.WATER) || s.is(Blocks.SEAGRASS);
    }

    private static boolean oysters(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
        return oysterPatch(ctx.level(), ctx.origin(), ctx.random()) > 0;
    }

    /** A patch of oysters round `origin` (the first water block over the floor). Returns how many it laid. */
    public static int oysterPatch(WorldGenLevel level, BlockPos origin, RandomSource r) {
        if (origin.getY() < OYSTER_LOW || origin.getY() > level.getSeaLevel() - 3) {
            return 0;
        }
        return layOysters(level, origin, r);
    }

    /** The patch itself, at any depth. */
    public static int layOysters(WorldGenLevel level, BlockPos origin, RandomSource r) {
        if (!water(level.getBlockState(origin))) {
            return 0;
        }
        int n = 3 + r.nextInt(6), placed = 0;
        BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
        for (int i = 0; i < n * 3 && placed < n; i++) {
            int dx = (int) Math.round(r.nextGaussian() * 1.8), dz = (int) Math.round(r.nextGaussian() * 1.8);
            m.set(origin.getX() + dx, origin.getY() + 2, origin.getZ() + dz);
            for (int k = 0; k < 5 && water(level.getBlockState(m.below())); k++) {
                m.move(Direction.DOWN);
            }
            if (!level.ensureCanWrite(m) || !water(level.getBlockState(m)) || !level.getBlockState(m.below()).is(OceanFarmBlocks.OYSTER_BEDS)
                    || !level.getFluidState(m.above()).isSource()) {
                continue;
            }
            int pearl = r.nextInt(10) < 2 ? OysterClusterBlock.RIPE : r.nextInt(OysterClusterBlock.RIPE);
            int k = r.nextInt(10), oysters = k < 2 ? 1 : k < 5 ? 2 : k < 8 ? 3 : 4;
            level.setBlock(m, OceanFarmBlocks.OYSTER_CLUSTER.defaultBlockState().setValue(OysterClusterBlock.OYSTERS, oysters)
                    .setValue(OysterClusterBlock.PEARL, pearl).setValue(OysterClusterBlock.WATERLOGGED, true), Block.UPDATE_CLIENTS);
            placed++;
        }
        return placed;
    }

    private static boolean seaGlass(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
        return seaGlassAt(ctx.level(), ctx.origin(), ctx.random());
    }

    /** Sea glass on the beach sand at `origin` (the first air block over it), maybe with suspicious sand below. */
    public static boolean seaGlassAt(WorldGenLevel level, BlockPos origin, RandomSource r) {
        BlockPos below = origin.below();
        if (!level.ensureCanWrite(origin) || !level.getBlockState(origin).isAir() || !level.getBlockState(below).is(Blocks.SAND)) {
            return false;
        }
        int k = r.nextInt(20);
        String colour = k < 8 ? "green" : k < 13 ? "white" : k < 17 ? "aqua" : "amber";
        int pebbles = r.nextInt(4) == 0 ? 2 : 1;
        level.setBlock(origin, OceanFarmBlocks.SEA_GLASS.get(colour).defaultBlockState().setValue(SeaGlassBlock.PEBBLES, pebbles),
                Block.UPDATE_CLIENTS);
        if (r.nextInt(3) == 0) {
            BlockPos dig = below.below(r.nextInt(2));
            if (level.ensureCanWrite(dig) && level.getBlockState(dig).is(Blocks.SAND) && level.getBlockState(dig.below()).blocksMotion()) {
                level.setBlock(dig, Blocks.SUSPICIOUS_SAND.defaultBlockState(), Block.UPDATE_CLIENTS);
                if (level.getBlockEntity(dig) instanceof BrushableBlockEntity b) {
                    b.setLootTable(BEACH_SAND, r.nextLong());
                }
            }
        }
        return true;
    }

    /** The colours in their usual order (for tests and the screenshot harness). */
    public static List<String> colours() {
        return OceanFarmBlocks.GLASS_COLOURS;
    }
}
