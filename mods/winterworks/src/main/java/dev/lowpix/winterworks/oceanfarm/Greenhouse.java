package dev.lowpix.winterworks.oceanfarm;

import dev.lowpix.winterworks.registry.OceanFarmBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Greenhouse Glass and frost (docs/OCEAN_UPDATE.md section 13). A crop with Greenhouse Glass over it (up to
 * {@link #REACH} blocks up, nothing solid between, the sky's light coming through the glass) grows {@link #BOOST} times
 * as fast and is safe from the cold. The cold (a Cold Zone rule for crops): under the open sky in a biome where snow
 * falls, crops grow at {@link #FROST} speed (frost), and in a snowstorm a random tick may nip an unripe crop back a
 * stage (1 in {@link #FREEZE_CHANCE}; freezing). Both hook vanilla's crop growth (mixin.oceanfarm.CropGrowthMixin):
 * a few block lookups up the crop's own column, only on the crop's random tick.
 */
public final class Greenhouse {
    public static final int REACH = 8;
    public static final float BOOST = 1.25f, FROST = 0.5f;
    public static final int FREEZE_CHANCE = 6;
    /** The sky light over the glass (full daylight: nothing but more glass or air above it). */
    public static final int MIN_SKY = 15;

    private Greenhouse() {}

    /** Is there greenhouse glass over `crop` (up to 8 blocks, nothing solid between) with daylight coming through? */
    public static boolean covered(BlockGetter level, BlockPos crop) {
        BlockPos.MutableBlockPos m = crop.mutable();
        for (int i = 1; i <= REACH; i++) {
            m.move(Direction.UP);
            BlockState s = level.getBlockState(m);
            if (s.is(OceanFarmBlocks.GREENHOUSE)) {
                return !(level instanceof LevelReader r) || r.getBrightness(LightLayer.SKY, m.above()) >= MIN_SKY;
            }
            if (s.isSolidRender(level, m)) {
                return false;
            }
        }
        return false;
    }

    /** Is `crop` out in the cold: a biome where snow falls, nothing over it? */
    public static boolean frosty(LevelReader level, BlockPos crop) {
        return level.getHeight(Heightmap.Types.MOTION_BLOCKING, crop.getX(), crop.getZ()) <= crop.getY()
                && level.getBiome(crop).value().coldEnoughToSnow(crop);
    }

    /** The factor on vanilla's growth speed for the crop at `pos` (CropBlock#getGrowthSpeed, used by crops and stems). */
    public static float growthFactor(BlockGetter level, BlockPos pos) {
        if (covered(level, pos)) {
            return BOOST;
        }
        return level instanceof LevelReader r && frosty(r, pos) ? FROST : 1f;
    }

    /** At the start of a crop's random tick: in a snowstorm an exposed, unripe crop may freeze back a stage (true: it did). */
    public static boolean freeze(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        return state.getBlock() instanceof CropBlock && level.isRaining()
                && level.getBiome(pos).value().getPrecipitationAt(pos) == Biome.Precipitation.SNOW && freezeInStorm(state, level, pos, random);
    }

    /** The freezing itself, in a snowstorm (the caller knows it snows there): 1 in FREEZE_CHANCE, exposed and unripe. */
    public static boolean freezeInStorm(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        if (!(state.getBlock() instanceof CropBlock crop) || random.nextInt(FREEZE_CHANCE) != 0) {
            return false;
        }
        int age = crop.getAge(state);
        if (age <= 0 || crop.isMaxAge(state) || !frosty(level, pos) || covered(level, pos)) {
            return false;
        }
        level.setBlock(pos, crop.getStateForAge(age - 1), Block.UPDATE_CLIENTS);
        level.sendParticles(ParticleTypes.SNOWFLAKE, pos.getX() + 0.5, pos.getY() + 0.4, pos.getZ() + 0.5, 6, 0.3, 0.2, 0.3, 0.01);
        return true;
    }
}
