package dev.lowpix.winterworks.oceanfarm;

import com.mojang.serialization.MapCodec;
import dev.lowpix.winterworks.registry.OceanFarmBlocks;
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
 * An oyster cluster (docs/OCEAN_UPDATE.md section 13): a clump of rough pearl oysters on the sea floor. Underwater on a
 * bed (sand, red sand, gravel or ash sand: {@code #winterworks:oyster_beds}) it slowly grows a pearl in four visible
 * stages ({@link #PEARL} 0-3, a random tick has a 1 in {@link #GROW_CHANCE} chance to move it on: about 17 minutes from
 * shut to ripe). Shears open a ripe one for a pearl (sometimes two) and it starts again. A ripe pearl also sinks
 * through the bed into a hopper or dropper right under it ({@link #deposit}), so a row of oysters on sand over hoppers
 * is a pearl farm. It filters the water round it (OysterFilter). Everything runs on random ticks: no block entity.
 */
public class OysterClusterBlock extends Block implements SimpleWaterloggedBlock {
    public static final MapCodec<OysterClusterBlock> CODEC = simpleCodec(OysterClusterBlock::new);
    public static final IntegerProperty PEARL = IntegerProperty.create("pearl", 0, 3);
    public static final BooleanProperty WATERLOGGED = BlockStateProperties.WATERLOGGED;
    public static final int RIPE = 3;
    /** A random tick moves a growing pearl on one stage with this chance (1 in n). */
    public static final int GROW_CHANCE = 5;
    /** One shearing in this many gives two pearls. */
    public static final int TWO_PEARLS = 8;
    private static final VoxelShape SHAPE = box(1, 0, 1, 15, 7, 15);

    public OysterClusterBlock(Properties p) {
        super(p);
        registerDefaultState(stateDefinition.any().setValue(PEARL, 0).setValue(WATERLOGGED, true));
    }

    @Override
    protected MapCodec<? extends Block> codec() {
        return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
        b.add(PEARL, WATERLOGGED);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext ctx) {
        return defaultBlockState().setValue(WATERLOGGED, ctx.getLevel().getFluidState(ctx.getClickedPos()).getType() == Fluids.WATER);
    }

    @Override
    protected FluidState getFluidState(BlockState state) {
        return state.getValue(WATERLOGGED) ? Fluids.WATER.getSource(false) : super.getFluidState(state);
    }

    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        BlockPos below = pos.below();
        return level.getBlockState(below).isFaceSturdy(level, below, Direction.UP);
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
        return SHAPE;
    }

    /** Underwater on a bed: it grows its pearl, and a ripe one sinks into a collector. */
    public static boolean onBed(LevelReader level, BlockPos pos) {
        return level.getBlockState(pos.below()).is(OceanFarmBlocks.OYSTER_BEDS);
    }

    @Override
    protected boolean isRandomlyTicking(BlockState state) {
        return state.getValue(WATERLOGGED);
    }

    @Override
    protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        grow(state, level, pos, random, false);
    }

    /** One growth step (a random tick, or `force` for the tests): grows the pearl, or hands a ripe one to a collector. */
    public static void grow(BlockState state, ServerLevel level, BlockPos pos, RandomSource random, boolean force) {
        if (!state.getValue(WATERLOGGED) || !onBed(level, pos)) {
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

    /** The collector of a bed oyster: a hopper or dropper right under its bed block, or null. */
    public static Container collector(Level level, BlockPos pos) {
        BlockEntity be = level.getBlockEntity(pos.below(2));
        return be instanceof HopperBlockEntity || be instanceof DispenserBlockEntity ? (Container) be : null;
    }

    /** A ripe pearl sinks through the bed into the collector under it (if it has room); the oyster starts a new one. */
    public static boolean deposit(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        if (state.getValue(PEARL) < RIPE || !onBed(level, pos)) {
            return false;
        }
        Container c = collector(level, pos);
        if (c == null) {
            return false;
        }
        ItemStack pearls = new ItemStack(OceanFarmItems.PEARL, random.nextInt(TWO_PEARLS) == 0 ? 2 : 1);
        ItemStack left = HopperBlockEntity.addItem(null, c, pearls.copy(), Direction.UP);
        if (left.getCount() == pearls.getCount()) {
            return false;
        }
        c.setChanged();
        if (!left.isEmpty()) {   // the second pearl didn't fit: it floats up out of the oyster
            Block.popResourceFromFace(level, pos, Direction.UP, left);
        }
        level.setBlock(pos, state.setValue(PEARL, 0), Block.UPDATE_CLIENTS);
        level.playSound(null, pos, OceanFarmSounds.OYSTER_DEPOSIT, SoundSource.BLOCKS, 0.5f, 1.0f + random.nextFloat() * 0.2f);
        return true;
    }

    /** Shears open a ripe oyster: a pearl (one time in eight two), then it starts growing a new one. */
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

    /** Opens a ripe oyster (shears): pops its pearl(s) out of the top and resets it. */
    public static void shear(BlockState state, Level level, BlockPos pos, Player player) {
        int n = level.random.nextInt(TWO_PEARLS) == 0 ? 2 : 1;
        Block.popResourceFromFace(level, pos, Direction.UP, new ItemStack(OceanFarmItems.PEARL, n));
        level.setBlock(pos, state.setValue(PEARL, 0), Block.UPDATE_ALL);
        level.playSound(null, pos, OceanFarmSounds.OYSTER_OPEN, SoundSource.BLOCKS, 1f, 0.9f + level.random.nextFloat() * 0.2f);
        level.gameEvent(player, GameEvent.SHEAR, pos);
    }

    /** Filtered water: a few clear glints drift round it; a ripe pearl glimmers. */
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
            level.addParticle(OceanFarmParticles.FILTERED_WATER, pos.getX() + 0.5 + (r.nextDouble() - 0.5) * 0.3, pos.getY() + 0.35,
                    pos.getZ() + 0.5 + (r.nextDouble() - 0.5) * 0.3, 0, 0.01, 0);
        }
    }

    @Override
    protected boolean isPathfindable(BlockState state, net.minecraft.world.level.pathfinder.PathComputationType type) {
        return false;
    }
}
