package dev.lowpix.winterworks.eagle;

import com.mojang.serialization.MapCodec;
import org.jetbrains.annotations.Nullable;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.pathfinder.PathComputationType;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Eagle eggs on the ground, 1-4 to a block like turtle eggs (each placed egg joins the block). They only hatch in an
 * eagle nest (place one in a nest with the egg item). Mining breaks an egg and drops nothing (the loot table is empty):
 * the only way to collect one is to brush it off (EagleEggs, mixin.eagle.BrushItemEagleMixin).
 */
public class EagleEggBlock extends Block {
    public static final MapCodec<EagleEggBlock> CODEC = simpleCodec(EagleEggBlock::new);
    public static final IntegerProperty EGGS = BlockStateProperties.EGGS;
    private static final VoxelShape ONE = Block.box(5.5, 0, 5.5, 10.5, 6, 10.5);
    private static final VoxelShape MANY = Block.box(2.5, 0, 2.5, 13.5, 6, 13.5);

    public EagleEggBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(EGGS, 1));
    }

    @Override
    protected MapCodec<? extends Block> codec() {
        return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
        b.add(EGGS);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
        return state.getValue(EGGS) > 1 ? MANY : ONE;
    }

    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        return level.getBlockState(pos.below()).isFaceSturdy(level, pos.below(), net.minecraft.core.Direction.UP);
    }

    @Override
    protected BlockState updateShape(BlockState state, net.minecraft.core.Direction dir, BlockState other,
                                     net.minecraft.world.level.LevelAccessor level, BlockPos pos, BlockPos otherPos) {
        return dir == net.minecraft.core.Direction.DOWN && !canSurvive(state, level, pos)
                ? net.minecraft.world.level.block.Blocks.AIR.defaultBlockState() : super.updateShape(state, dir, other, level, pos, otherPos);
    }

    @Override
    protected boolean canBeReplaced(BlockState state, BlockPlaceContext ctx) {
        return !ctx.isSecondaryUseActive() && ctx.getItemInHand().is(asItem()) && state.getValue(EGGS) < 4 || super.canBeReplaced(state, ctx);
    }

    @Nullable
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext ctx) {
        BlockState here = ctx.getLevel().getBlockState(ctx.getClickedPos());
        return here.is(this) ? here.setValue(EGGS, Math.min(4, here.getValue(EGGS) + 1)) : super.getStateForPlacement(ctx);
    }

    /** Mined: one egg breaks (nothing drops), the others stay, like turtle eggs. */
    @Override
    public void playerDestroy(Level level, Player player, BlockPos pos, BlockState state, @Nullable BlockEntity be, ItemStack tool) {
        super.playerDestroy(level, player, pos, state, be, tool);
        if (level instanceof ServerLevel sl) {
            EagleEggs.smash(sl, pos, 1);
            int eggs = state.getValue(EGGS);
            if (eggs > 1) {
                level.setBlock(pos, state.setValue(EGGS, eggs - 1), Block.UPDATE_ALL);
            }
        }
    }

    @Override
    protected boolean isPathfindable(BlockState state, PathComputationType type) {
        return false;
    }

    /** Yolk and shell bits where an egg broke. */
    static void breakParticles(ServerLevel level, BlockPos pos, double y, int eggs) {
        level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Eagles.EAGLE_EGG_BLOCK.defaultBlockState()),
                pos.getX() + 0.5, pos.getY() + y, pos.getZ() + 0.5, 10 * eggs, 0.2, 0.1, 0.2, 0.05);
        level.playSound(null, pos, Eagles.EGG_BREAK, SoundSource.BLOCKS, 0.8f, 0.9f + level.random.nextFloat() * 0.2f);
    }
}
