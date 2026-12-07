package dev.lowpix.winterworks.oceanfarm;

import com.mojang.serialization.MapCodec;
import dev.lowpix.winterworks.registry.OceanFarmItems;
import dev.lowpix.winterworks.registry.OceanFarmParticles;
import dev.lowpix.winterworks.registry.OceanFarmSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Container;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.SimpleWaterloggedBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.DispenserBlockEntity;
import net.minecraft.world.level.block.entity.HopperBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Pearl oysters (docs/OCEAN_UPDATE.md section 13), placed like sea pickles or candles: 1 to 4 oysters to a block
 * ({@link #OYSTERS}; use an oyster on one to add another), each its own little model, sitting straight on whatever is
 * under them (no bed). Waterlogged they glow softly like sea pickles ({@link #light}: 6, 9, 12, 15) and grow a pearl
 * together in four visible stages ({@link #PEARL} 0-3; a random tick has a 1 in {@link #GROW_CHANCE} chance to move it
 * on: about 17 minutes from shut to ripe). Shears open ripe oysters for a Raw Oyster each (one in eight gives two) and
 * they start again; ripe ones also drop a Raw Oyster each into a hopper or dropper right under them ({@link #deposit}), so
 * a row of oysters on hoppers is an oyster farm. They filter the water round them (OysterFilter). Everything runs on random
 * ticks: no block entity.
 */
public class OysterClusterBlock extends Block implements SimpleWaterloggedBlock {
    public static final MapCodec<OysterClusterBlock> CODEC = simpleCodec(OysterClusterBlock::new);
    public static final int MAX_OYSTERS = 4;
    public static final IntegerProperty OYSTERS = IntegerProperty.create("oysters", 1, MAX_OYSTERS);
    public static final IntegerProperty PEARL = IntegerProperty.create("pearl", 0, 3);
    public static final BooleanProperty WATERLOGGED = BlockStateProperties.WATERLOGGED;
    public static final int RIPE = 3;
    /** A random tick moves a growing pearl on one stage with this chance (1 in n). */
    public static final int GROW_CHANCE = 5;
    /** One harvest in this many comes out as two Raw Oysters. */
    public static final int TWO_OYSTERS = 8;
    private static final VoxelShape[] SHAPES = {box(5, 0, 5, 11, 4, 11), box(2, 0, 3, 14, 4, 13), box(2, 0, 2, 14, 4, 14),
            box(2, 0, 2, 14, 5, 14)};

    public OysterClusterBlock(Properties p) {
        super(p);
        registerDefaultState(stateDefinition.any().setValue(OYSTERS, 1).setValue(PEARL, 0).setValue(WATERLOGGED, true));
    }

    /** The glow of a block of oysters: soft under water, brighter the more there are (like sea pickles); none dry. */
    public static int light(BlockState s) {
        return s.getValue(WATERLOGGED) ? 3 + 3 * s.getValue(OYSTERS) : 0;
    }

    @Override
    protected MapCodec<? extends Block> codec() {
        return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
        b.add(OYSTERS, PEARL, WATERLOGGED);
    }

    /** One more oyster on a block of them (up to 4), or a new one. */
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext ctx) {
        BlockState here = ctx.getLevel().getBlockState(ctx.getClickedPos());
        if (here.is(this)) {
            return here.setValue(OYSTERS, Math.min(MAX_OYSTERS, here.getValue(OYSTERS) + 1));
        }
        return defaultBlockState().setValue(WATERLOGGED, ctx.getLevel().getFluidState(ctx.getClickedPos()).getType() == Fluids.WATER);
    }

    @Override
    protected boolean canBeReplaced(BlockState state, BlockPlaceContext ctx) {
        return !ctx.isSecondaryUseActive() && ctx.getItemInHand().is(asItem()) && state.getValue(OYSTERS) < MAX_OYSTERS
                || super.canBeReplaced(state, ctx);
    }

    @Override
    protected FluidState getFluidState(BlockState state) {
        return state.getValue(WATERLOGGED) ? Fluids.WATER.getSource(false) : super.getFluidState(state);
    }

    /** Like a sea pickle: on any block with a top to sit on (a hopper's rim too). */
    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        BlockPos below = pos.below();
        BlockState b = level.getBlockState(below);
        return !b.getCollisionShape(level, below).getFaceShape(Direction.UP).isEmpty() || b.isFaceSturdy(level, below, Direction.UP);
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction dir, BlockState other, LevelAccessor level, BlockPos pos, BlockPos otherPos) {
        if (!state.canSurvive(level, pos)) {
            return state.getValue(WATERLOGGED) ? Blocks.WATER.defaultBlockState() : Blocks.AIR.defaultBlockState();
        }
        if (state.getValue(WATERLOGGED)) {
            level.scheduleTick(pos, Fluids.WATER, Fluids.WATER.getTickDelay(level));
        }
        return super.updateShape(state, dir, other, level, pos, otherPos);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
        return SHAPES[state.getValue(OYSTERS) - 1];
    }

    @Override
    protected boolean isRandomlyTicking(BlockState state) {
        return state.getValue(WATERLOGGED);
    }

    @Override
    protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        grow(state, level, pos, random, false);
    }

    /** One growth step (a random tick, or `force` for the tests): grows the pearl, or hands ripe ones to a collector. */
    public static void grow(BlockState state, ServerLevel level, BlockPos pos, RandomSource random, boolean force) {
        if (!state.getValue(WATERLOGGED)) {
            return;
        }
        int p = state.getValue(PEARL);
        if (p < RIPE) {
            if (force || random.nextInt(GROW_CHANCE) == 0) {
                BlockState next = state.setValue(PEARL, p + 1);
                level.setBlock(pos, next, Block.UPDATE_CLIENTS);
                if (p + 1 == RIPE) {
                    level.playSound(null, pos, OceanFarmSounds.OYSTER_RIPEN, SoundSource.BLOCKS, 0.6f, 0.9f + random.nextFloat() * 0.3f);
                    deposit(next, level, pos, random);
                }
            }
        } else {
            deposit(state, level, pos, random);
        }
    }

    /** The oysters' collector: a hopper or dropper right under them, or null. */
    public static Container collector(Level level, BlockPos pos) {
        BlockEntity be = level.getBlockEntity(pos.below());
        return be instanceof HopperBlockEntity || be instanceof DispenserBlockEntity ? (Container) be : null;
    }

    /** The Raw Oysters a block of ripe oysters gives: one an oyster, one in eight of them two. */
    public static int harvest(BlockState state, RandomSource random) {
        int n = 0;
        for (int i = 0; i < state.getValue(OYSTERS); i++) {
            n += random.nextInt(TWO_OYSTERS) == 0 ? 2 : 1;
        }
        return n;
    }

    /** Ripe oysters drop their Raw Oysters into the collector under them (if it has room) and start again. */
    public static boolean deposit(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        if (state.getValue(PEARL) < RIPE) {
            return false;
        }
        Container c = collector(level, pos);
        if (c == null) {
            return false;
        }
        ItemStack crop = new ItemStack(OceanFarmItems.RAW_OYSTER, harvest(state, random));
        ItemStack left = HopperBlockEntity.addItem(null, c, crop.copy(), Direction.UP);
        if (left.getCount() == crop.getCount()) {
            return false;
        }
        c.setChanged();
        if (!left.isEmpty()) {   // what didn't fit floats up out of the oysters
            Block.popResourceFromFace(level, pos, Direction.UP, left);
        }
        level.setBlock(pos, state.setValue(PEARL, 0), Block.UPDATE_CLIENTS);
        level.playSound(null, pos, OceanFarmSounds.OYSTER_DEPOSIT, SoundSource.BLOCKS, 0.5f, 1.0f + random.nextFloat() * 0.2f);
        return true;
    }

    /** Shears open ripe oysters: a Raw Oyster each (one in eight two), then they start again. */
    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand,
                                              BlockHitResult hit) {
        if (!stack.is(Items.SHEARS)) {
            return super.useItemOn(stack, state, level, pos, player, hand, hit);
        }
        if (state.getValue(PEARL) < RIPE) {
            return ItemInteractionResult.SKIP_DEFAULT_BLOCK_INTERACTION;
        }
        if (!level.isClientSide) {
            shear(state, level, pos, player);
            stack.hurtAndBreak(1, player, LivingEntity.getSlotForHand(hand));
        }
        return ItemInteractionResult.sidedSuccess(level.isClientSide);
    }

    /** Opens ripe oysters (shears): pops their Raw Oysters out of the top and resets them. */
    public static void shear(BlockState state, Level level, BlockPos pos, Player player) {
        Block.popResourceFromFace(level, pos, Direction.UP, new ItemStack(OceanFarmItems.RAW_OYSTER, harvest(state, level.random)));
        level.setBlock(pos, state.setValue(PEARL, 0), Block.UPDATE_ALL);
        level.playSound(null, pos, OceanFarmSounds.OYSTER_OPEN, SoundSource.BLOCKS, 1f, 0.9f + level.random.nextFloat() * 0.2f);
        level.gameEvent(player, GameEvent.SHEAR, pos);
    }

    /** Filtered water: a few clear glints drift round them; ripe ones glimmer. */
    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource r) {
        if (!state.getValue(WATERLOGGED)) {
            return;
        }
        for (int i = 0; i < 2; i++) {
            double x = pos.getX() + 0.5 + (r.nextDouble() - 0.5) * 7, y = pos.getY() + 0.3 + r.nextDouble() * 3,
                    z = pos.getZ() + 0.5 + (r.nextDouble() - 0.5) * 7;
            if (level.getFluidState(BlockPos.containing(x, y, z)).is(FluidTags.WATER)) {
                level.addParticle(OceanFarmParticles.FILTERED_WATER, x, y, z, 0, 0.006, 0);
            }
        }
        if (state.getValue(PEARL) == RIPE && r.nextInt(3) == 0) {
            level.addParticle(OceanFarmParticles.FILTERED_WATER, pos.getX() + 0.5 + (r.nextDouble() - 0.5) * 0.6, pos.getY() + 0.3,
                    pos.getZ() + 0.5 + (r.nextDouble() - 0.5) * 0.6, 0, 0.01, 0);
        }
    }

    @Override
    protected boolean isPathfindable(BlockState state, net.minecraft.world.level.pathfinder.PathComputationType type) {
        return false;
    }
}
