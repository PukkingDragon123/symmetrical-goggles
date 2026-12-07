package dev.lowpix.winterworks.eagle;

import com.mojang.serialization.Codec;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;

/**
 * A wild eagle nest (tools/data_eagle.py places it in eagle habitat after the trees, rarely): on the crown of a tall
 * tree, or on a high cliff top in the mountains (a ledge with a long drop beside it). It holds 1-3 eggs, and the
 * mother sits on them. Tries a few spots round the placement origin and gives up quietly if none fits.
 */
public class EagleNestFeature extends Feature<NoneFeatureConfiguration> {
    /** A cliff nest needs this height above sea level and a drop of this many blocks beside it. */
    static final int CLIFF_HEIGHT = 40, CLIFF_DROP = 6;

    public EagleNestFeature(Codec<NoneFeatureConfiguration> codec) {
        super(codec);
    }

    @Override
    public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
        WorldGenLevel level = ctx.level();
        RandomSource r = ctx.random();
        BlockPos origin = ctx.origin();
        for (int attempt = 0; attempt < 8; attempt++) {
            int x = origin.getX() + r.nextInt(16) - 8 + 8, z = origin.getZ() + r.nextInt(16) - 8 + 8;
            x = (origin.getX() & ~15) + Math.floorMod(x, 16);
            z = (origin.getZ() & ~15) + Math.floorMod(z, 16);
            int y = level.getHeight(Heightmap.Types.WORLD_SURFACE_WG, x, z);
            BlockPos pos = new BlockPos(x, y, z);
            if (fits(level, pos)) {
                build(level, pos, r);
                return true;
            }
        }
        return false;
    }

    /** On a tree crown (leaves underneath, a tall trunk) or a high cliff edge, with air above. */
    static boolean fits(WorldGenLevel level, BlockPos pos) {
        if (!level.isEmptyBlock(pos) || !level.isEmptyBlock(pos.above())) {
            return false;
        }
        BlockState below = level.getBlockState(pos.below());
        if (below.is(BlockTags.LEAVES)) {
            int ground = level.getHeight(Heightmap.Types.OCEAN_FLOOR_WG, pos.getX(), pos.getZ());
            return pos.getY() - ground >= 6;
        }
        if (!below.isSolid() || below.is(BlockTags.LOGS) || pos.getY() < level.getSeaLevel() + CLIFF_HEIGHT) {
            return false;
        }
        for (Direction d : Direction.Plane.HORIZONTAL) {
            BlockPos side = pos.relative(d, 2);
            int h = level.getHeight(Heightmap.Types.WORLD_SURFACE_WG, side.getX(), side.getZ());
            if (pos.getY() - h >= CLIFF_DROP) {
                return true;
            }
        }
        return false;
    }

    /** The nest, its eggs and the mother sitting on them. */
    static void build(WorldGenLevel level, BlockPos pos, RandomSource r) {
        int eggs = 1 + r.nextInt(3);
        level.setBlock(pos, Eagles.EAGLE_NEST.defaultBlockState().setValue(EagleNestBlock.EGGS, eggs), Block.UPDATE_CLIENTS);
        if (level.getBlockEntity(pos) instanceof EagleNestBlock.NestBlockEntity be) {
            be.setWild(true);
        }
        level.scheduleTick(pos, Eagles.EAGLE_NEST, EagleNestBlock.CHECK_TICKS);
        EagleEntity mother = Eagles.EAGLE.create(level.getLevel());
        if (mother != null) {
            var seat = EagleEntity.seat(pos);
            mother.moveTo(seat.x, seat.y, seat.z, r.nextFloat() * 360f, 0f);
            mother.finalizeSpawn(level, level.getCurrentDifficultyAt(pos), MobSpawnType.STRUCTURE, null);
            mother.setNest(pos);
            mother.startBrooding(2400 + r.nextInt(2400));
            level.addFreshEntityWithPassengers(mother);
        }
    }
}
