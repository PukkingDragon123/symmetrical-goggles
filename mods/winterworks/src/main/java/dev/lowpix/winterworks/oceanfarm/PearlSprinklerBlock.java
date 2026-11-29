package dev.lowpix.winterworks.oceanfarm;

import com.mojang.serialization.MapCodec;
import dev.lowpix.winterworks.registry.OceanFarmBlocks;
import dev.lowpix.winterworks.registry.OceanFarmParticles;
import dev.lowpix.winterworks.registry.OceanFarmSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.FarmBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * The Pearl Sprinkler (docs/OCEAN_UPDATE.md section 13): a copper sprinkler with a pearl in its nozzle, standing on a
 * block or hanging under one. It keeps farmland wet in a 9 x 9 square ({@link #REACH} each way) from its own level
 * down to {@link #BELOW} blocks under it, with no water anywhere: farmland asks for it in its own random tick (through
 * the POI index: mixin.oceanfarm.FarmBlockMixin), so the sprinkler never ticks for it. A redstone pulse makes it mist:
 * three bursts {@link #BURST} ticks apart (scheduled ticks), which put out fire and burning mobs in its square, soak
 * the farmland, and give every crop there a 1 in {@link #GROWTH_CHANCE} chance of an extra growth tick; then it rests
 * {@link #COOLDOWN} ticks before it can mist again ({@link #MIST}: 0 ready, 1-3 the bursts, 4 resting).
 */
public class PearlSprinklerBlock extends Block {
    public static final MapCodec<PearlSprinklerBlock> CODEC = simpleCodec(PearlSprinklerBlock::new);
    public static final BooleanProperty HANGING = BlockStateProperties.HANGING;
    public static final BooleanProperty POWERED = BlockStateProperties.POWERED;
    public static final IntegerProperty MIST = IntegerProperty.create("mist", 0, 4);
    public static final int REACH = 4, BELOW = 5;
    public static final int BURST = 10, COOLDOWN = 600, GROWTH_CHANCE = 4;
    private static final VoxelShape STANDING = Shapes.or(box(4, 0, 4, 12, 3, 12), box(5.5, 3, 5.5, 10.5, 10, 10.5), box(3, 10, 3, 13, 13, 13));
    private static final VoxelShape HANGING_SHAPE = Shapes.or(box(5.5, 13, 5.5, 10.5, 16, 10.5), box(4, 6, 4, 12, 13, 12),
            box(3, 3, 3, 13, 6, 13));

    public PearlSprinklerBlock(Properties p) {
        super(p);
        registerDefaultState(stateDefinition.any().setValue(HANGING, false).setValue(POWERED, false).setValue(MIST, 0));
    }

    @Override
    protected MapCodec<? extends Block> codec() {
        return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
        b.add(HANGING, POWERED, MIST);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext ctx) {
        for (Direction d : ctx.getNearestLookingDirections()) {
            if (d.getAxis() == Direction.Axis.Y) {
                BlockState s = defaultBlockState().setValue(HANGING, d == Direction.UP)
                        .setValue(POWERED, ctx.getLevel().hasNeighborSignal(ctx.getClickedPos()));
                if (s.canSurvive(ctx.getLevel(), ctx.getClickedPos())) {
                    return s;
                }
            }
        }
        return null;
    }

    private static Direction attached(BlockState s) {
        return s.getValue(HANGING) ? Direction.UP : Direction.DOWN;
    }

    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        Direction d = attached(state);
        return Block.canSupportCenter(level, pos.relative(d), d.getOpposite());
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction dir, BlockState other, LevelAccessor level, BlockPos pos, BlockPos otherPos) {
        return dir == attached(state) && !state.canSurvive(level, pos) ? Blocks.AIR.defaultBlockState()
                : super.updateShape(state, dir, other, level, pos, otherPos);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
        return state.getValue(HANGING) ? HANGING_SHAPE : STANDING;
    }

    // ------------------------------------------------------------------------------------------ watering

    /** Does a sprinkler keep the farmland at `farmland` wet? (The POI index, a 9 x 9 square, 0-5 blocks over it.) */
    public static boolean waters(ServerLevel level, BlockPos farmland) {
        return level.getPoiManager().getInSquare(h -> h.is(OceanFarmBlocks.SPRINKLER_POI), farmland, REACH, PoiManager.Occupancy.ANY)
                .anyMatch(r -> {
                    int dy = r.getPos().getY() - farmland.getY();
                    return dy >= 0 && dy <= BELOW;
                });
    }

    // ------------------------------------------------------------------------------------------ the mist

    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block block, BlockPos from, boolean moving) {
        if (level.isClientSide) {
            return;
        }
        boolean on = level.hasNeighborSignal(pos);
        if (on == state.getValue(POWERED)) {
            return;
        }
        BlockState next = state.setValue(POWERED, on);
        if (on && state.getValue(MIST) == 0) {   // a rising edge while ready: start misting
            next = next.setValue(MIST, 1);
            level.scheduleTick(pos, this, 1);
        }
        level.setBlock(pos, next, Block.UPDATE_CLIENTS);
    }

    @Override
    protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        int m = state.getValue(MIST);
        if (m >= 1 && m <= 3) {
            mist(level, pos, state, m, random);
            level.setBlock(pos, state.setValue(MIST, m + 1), Block.UPDATE_CLIENTS);
            level.scheduleTick(pos, this, m < 3 ? BURST : COOLDOWN);
        } else if (m == 4) {
            level.setBlock(pos, state.setValue(MIST, 0), Block.UPDATE_CLIENTS);
        }
    }

    /** The bottom of the square a sprinkler at `pos` covers, and its top. */
    public static AABB area(BlockPos pos) {
        return new AABB(pos.getX() - REACH, pos.getY() - BELOW, pos.getZ() - REACH, pos.getX() + REACH + 1, pos.getY() + 1,
                pos.getZ() + REACH + 1);
    }

    /** One burst of mist (`burst` 1-3): puts out fires, soaks the farmland, and on the last burst gives crops their chance. */
    public static void mist(ServerLevel level, BlockPos pos, BlockState state, int burst, RandomSource random) {
        double y = pos.getY() + (state.getValue(HANGING) ? 0.25 : 0.8);
        level.sendParticles(OceanFarmParticles.SPRINKLER_MIST, pos.getX() + 0.5, y, pos.getZ() + 0.5, 70, REACH * 0.55, 0.5, REACH * 0.55,
                0.02);
        level.sendParticles(OceanFarmParticles.SPRINKLER_DROP, pos.getX() + 0.5, y, pos.getZ() + 0.5, 30, REACH * 0.5, 0.3, REACH * 0.5, 0.0);
        if (burst == 1) {
            level.playSound(null, pos, OceanFarmSounds.SPRINKLER_MIST, SoundSource.BLOCKS, 1f, 0.9f + random.nextFloat() * 0.2f);
            level.gameEvent(null, GameEvent.BLOCK_ACTIVATE, pos);
        }
        AABB box = area(pos);
        for (Entity e : level.getEntitiesOfClass(Entity.class, box, Entity::isOnFire)) {
            e.clearFire();
        }
        BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
        for (int dy = -BELOW; dy <= 0; dy++) {
            for (int dx = -REACH; dx <= REACH; dx++) {
                for (int dz = -REACH; dz <= REACH; dz++) {
                    m.set(pos.getX() + dx, pos.getY() + dy, pos.getZ() + dz);
                    BlockState s = level.getBlockState(m);
                    if (s.isAir()) {
                        continue;
                    }
                    if (s.is(BlockTags.FIRE)) {
                        level.removeBlock(m, false);
                        level.levelEvent(null, 1009, m, 0);   // the fizz
                    } else if (s.getBlock() instanceof FarmBlock && s.getValue(FarmBlock.MOISTURE) < FarmBlock.MAX_MOISTURE) {
                        level.setBlock(m, s.setValue(FarmBlock.MOISTURE, FarmBlock.MAX_MOISTURE), Block.UPDATE_CLIENTS);
                    } else if (burst == 3 && s.is(BlockTags.CROPS) && s.isRandomlyTicking() && random.nextInt(GROWTH_CHANCE) == 0) {
                        s.randomTick(level, m.immutable(), random);
                    }
                }
            }
        }
    }

    /** Now and then a droplet falls from the nozzle; while misting, a little spray. */
    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource r) {
        boolean hanging = state.getValue(HANGING);
        double y = pos.getY() + (hanging ? 0.15 : 0.65);
        if (r.nextInt(3) == 0) {
            level.addParticle(OceanFarmParticles.SPRINKLER_DROP, pos.getX() + 0.5 + (r.nextDouble() - 0.5) * 0.4, y,
                    pos.getZ() + 0.5 + (r.nextDouble() - 0.5) * 0.4, (r.nextDouble() - 0.5) * 0.08, 0.02, (r.nextDouble() - 0.5) * 0.08);
        }
        int m = state.getValue(MIST);
        if (m >= 1 && m <= 3) {
            for (int i = 0; i < 6; i++) {
                level.addParticle(OceanFarmParticles.SPRINKLER_MIST, pos.getX() + 0.5, y, pos.getZ() + 0.5, (r.nextDouble() - 0.5) * 0.3,
                        0.05 + r.nextDouble() * 0.05, (r.nextDouble() - 0.5) * 0.3);
            }
        }
    }
}
