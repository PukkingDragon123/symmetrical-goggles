package dev.lowpix.winterworks.endgear;

import dev.lowpix.winterworks.registry.EndBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.SimpleWaterloggedBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * A flash of real light (docs/END_UPDATE.md section 17): the Monolith Wand's meteor lights up the ground where it lands,
 * and a well-charged wand lights its holder. An invisible, replaceable block like vanilla's light block (and End Glow's,
 * endmob.GlowLightBlock), set in air or still water, that dims itself by {@link #STEP} every {@link #EVERY} ticks and is
 * gone at 0: a scheduled tick, saved with the chunk, so it never outlives its flash.
 */
public class ImpactLightBlock extends Block implements SimpleWaterloggedBlock {
    public static final IntegerProperty LEVEL = BlockStateProperties.LEVEL;
    public static final BooleanProperty WATERLOGGED = BlockStateProperties.WATERLOGGED;
    public static final int EVERY = 3, STEP = 3;
    /** Clients only, no neighbour or shape updates (observers don't see it pass). */
    private static final int FLAGS = Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE;

    public ImpactLightBlock(Properties p) {
        super(p);
        registerDefaultState(stateDefinition.any().setValue(LEVEL, 15).setValue(WATERLOGGED, false));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
        b.add(LEVEL, WATERLOGGED);
    }

    /**
     * Lights `pos` at `light` (1..15) if it is air or still water (or brightens a flash already there); it fades by
     * itself. Returns true if lit.
     */
    public static boolean flash(ServerLevel level, BlockPos pos, int light) {
        BlockState s = level.getBlockState(pos);
        Block b = EndBlocks.IMPACT_LIGHT;
        light = Math.max(1, Math.min(15, light));
        BlockState lit;
        if (s.is(b)) {
            if (s.getValue(LEVEL) >= light) {
                return true;
            }
            lit = s.setValue(LEVEL, light);
        } else if (s.isAir()) {
            lit = b.defaultBlockState().setValue(LEVEL, light);
        } else if (s.is(Blocks.WATER) && s.getFluidState().isSource()) {
            lit = b.defaultBlockState().setValue(LEVEL, light).setValue(WATERLOGGED, true);
        } else {
            return false;
        }
        level.setBlock(pos, lit, FLAGS);
        if (!level.getBlockTicks().hasScheduledTick(pos, b)) {
            level.scheduleTick(pos, b, EVERY);
        }
        return true;
    }

    @Override
    protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        int next = state.getValue(LEVEL) - STEP;
        if (next <= 0) {
            level.setBlock(pos, state.getValue(WATERLOGGED) ? Blocks.WATER.defaultBlockState() : Blocks.AIR.defaultBlockState(), FLAGS);
        } else {
            level.setBlock(pos, state.setValue(LEVEL, next), FLAGS);
            level.scheduleTick(pos, this, EVERY);
        }
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
        return Shapes.empty();
    }

    @Override
    protected RenderShape getRenderShape(BlockState state) {
        return RenderShape.INVISIBLE;
    }

    @Override
    protected boolean propagatesSkylightDown(BlockState state, BlockGetter level, BlockPos pos) {
        return state.getFluidState().isEmpty();
    }

    @Override
    protected FluidState getFluidState(BlockState state) {
        return state.getValue(WATERLOGGED) ? Fluids.WATER.getSource(false) : super.getFluidState(state);
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction dir, BlockState other, LevelAccessor level, BlockPos pos, BlockPos otherPos) {
        if (state.getValue(WATERLOGGED)) {
            level.scheduleTick(pos, Fluids.WATER, Fluids.WATER.getTickDelay(level));
        }
        return state;
    }
}
