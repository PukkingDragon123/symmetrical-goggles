package dev.lowpix.winterworks.eagle;

import com.mojang.serialization.MapCodec;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.pathfinder.PathComputationType;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jetbrains.annotations.Nullable;

/**
 * The eagle nest: a woven bowl of sticks (its model is wider than its block). It holds 0-4 eggs ({@link #EGGS}), which
 * crack in two stages ({@link #HATCH}) and hatch into chicks: the only place eagle eggs hatch. Its block entity keeps
 * how far the eggs are and who put them in (the chicks' "raised by", so that player can tame them when grown), and
 * whether the nest is a wild one (worldgen).
 *
 * <p>Crafted from three eagle feathers over three sticks. Breaking it drops a few sticks and feathers, destroys the
 * eggs and enrages the mother. Eggs come out unbroken only with a brush (EagleEggs).
 */
public class EagleNestBlock extends BaseEntityBlock {
    public static final MapCodec<EagleNestBlock> CODEC = simpleCodec(EagleNestBlock::new);
    public static final IntegerProperty EGGS = IntegerProperty.create("eggs", 0, 4);
    public static final IntegerProperty HATCH = IntegerProperty.create("hatch", 0, 2);
    /** Each crack stage, then the hatch: three stages, about ten minutes in all (half that with the mother sitting). */
    public static final int STAGE_TICKS = 4000, CHECK_TICKS = 100;
    /** The nest floor, where eggs, chicks and a sitting mother rest (blocks above the block's bottom). */
    public static final double FLOOR = 2.0 / 16.0;
    private static final VoxelShape OUTLINE = Block.box(0, 0, 0, 16, 7, 16);
    private static final VoxelShape COLLISION = Shapes.or(Block.box(0, 0, 0, 16, 2, 16), Block.box(0, 0, 0, 16, 6, 2),
            Block.box(0, 0, 14, 16, 6, 16), Block.box(0, 0, 0, 2, 6, 16), Block.box(14, 0, 0, 16, 6, 16));

    public EagleNestBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(EGGS, 0).setValue(HATCH, 0));
    }

    @Override
    protected MapCodec<? extends BaseEntityBlock> codec() {
        return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
        b.add(EGGS, HATCH);
    }

    @Override
    protected RenderShape getRenderShape(BlockState state) {
        return RenderShape.MODEL;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
        return OUTLINE;
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
        return COLLISION;
    }

    @Override
    protected boolean isPathfindable(BlockState state, PathComputationType type) {
        return false;
    }

    @Nullable
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new NestBlockEntity(pos, state);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext ctx) {
        return defaultBlockState();
    }

    // --------------------------------------------------------------------------------------- eggs and hatching

    /** Puts an egg in (by `player`, or null): true if there was room. */
    public static boolean addEgg(Level level, BlockPos pos, @Nullable Player player) {
        BlockState s = level.getBlockState(pos);
        if (!(s.getBlock() instanceof EagleNestBlock) || s.getValue(EGGS) >= 4) {
            return false;
        }
        level.setBlock(pos, s.setValue(EGGS, s.getValue(EGGS) + 1), Block.UPDATE_ALL);
        if (level.getBlockEntity(pos) instanceof NestBlockEntity be && player != null) {
            be.incubator = player.getUUID();
            be.setChanged();
        }
        if (!level.isClientSide) {
            level.scheduleTick(pos, s.getBlock(), CHECK_TICKS);
        }
        return true;
    }

    /** Takes an egg out (brushed): true if there was one. The eggs left keep their stage. */
    public static boolean takeEgg(Level level, BlockPos pos) {
        BlockState s = level.getBlockState(pos);
        if (!(s.getBlock() instanceof EagleNestBlock) || s.getValue(EGGS) == 0) {
            return false;
        }
        int left = s.getValue(EGGS) - 1;
        level.setBlock(pos, s.setValue(EGGS, left).setValue(HATCH, left == 0 ? 0 : s.getValue(HATCH)), Block.UPDATE_ALL);
        if (left == 0 && level.getBlockEntity(pos) instanceof NestBlockEntity be) {
            be.progress = 0;
            be.setChanged();
        }
        return true;
    }

    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moved) {
        if (!level.isClientSide && state.getValue(EGGS) > 0) {
            level.scheduleTick(pos, this, CHECK_TICKS);
        }
    }

    @Override
    protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        develop(level, pos, CHECK_TICKS);
        if (level.getBlockState(pos).is(this) && level.getBlockState(pos).getValue(EGGS) > 0) {
            level.scheduleTick(pos, this, CHECK_TICKS);
        }
    }

    /**
     * Lets `ticks` of incubation pass (twice as fast while an adult eagle sits on the eggs). Cracks the eggs a stage or
     * hatches them when the stage is done. Returns true when something changed.
     */
    public static boolean develop(ServerLevel level, BlockPos pos, int ticks) {
        BlockState s = level.getBlockState(pos);
        if (!(s.getBlock() instanceof EagleNestBlock) || s.getValue(EGGS) == 0 || !(level.getBlockEntity(pos) instanceof NestBlockEntity be)) {
            return false;
        }
        boolean brooded = !level.getEntitiesOfClass(EagleEntity.class, new net.minecraft.world.phys.AABB(pos).inflate(0.5),
                e -> !e.isBaby() && e.isSittingInNest()).isEmpty();
        be.progress += brooded ? ticks * 2 : ticks;
        be.setChanged();
        if (be.progress < STAGE_TICKS) {
            return false;
        }
        be.progress = 0;
        int hatch = s.getValue(HATCH);
        if (hatch < 2) {
            level.playSound(null, pos, Eagles.EGG_CRACK, SoundSource.BLOCKS, 0.7f, 0.9f + level.random.nextFloat() * 0.2f);
            level.setBlock(pos, s.setValue(HATCH, hatch + 1), Block.UPDATE_CLIENTS);
            return true;
        }
        hatch(level, pos);
        return true;
    }

    /** The eggs hatch: one chick each, in the nest; they belong to whoever put the eggs in (wild eggs: nobody). */
    public static java.util.List<EagleEntity> hatch(ServerLevel level, BlockPos pos) {
        BlockState s = level.getBlockState(pos);
        java.util.List<EagleEntity> out = new java.util.ArrayList<>();
        if (!(s.getBlock() instanceof EagleNestBlock)) {
            return out;
        }
        int eggs = s.getValue(EGGS);
        UUID by = level.getBlockEntity(pos) instanceof NestBlockEntity be ? be.incubator : null;
        level.setBlock(pos, s.setValue(EGGS, 0).setValue(HATCH, 0), Block.UPDATE_ALL);
        level.playSound(null, pos, Eagles.EGG_HATCH, SoundSource.BLOCKS, 0.9f, 1.0f);
        for (int i = 0; i < eggs; i++) {
            EagleEntity chick = Eagles.EAGLE.create(level);
            if (chick == null) {
                continue;
            }
            Vec3 c = Vec3.atBottomCenterOf(pos).add((i % 2 - 0.5) * 0.3, FLOOR, (i / 2 - 0.5) * 0.3);
            chick.moveTo(c.x, c.y, c.z, Mth.wrapDegrees(level.random.nextFloat() * 360f), 0f);
            chick.hatchIn(pos, by);
            level.addFreshEntity(chick);
            out.add(chick);
        }
        level.sendParticles(ParticleTypes.POOF, pos.getX() + 0.5, pos.getY() + 0.3, pos.getZ() + 0.5, 6 * eggs, 0.25, 0.1, 0.25, 0.01);
        return out;
    }

    // --------------------------------------------------------------------------------------- breaking

    /** Broken by a player: the eggs smash, and the mother is enraged at whoever did it. */
    @Override
    public BlockState playerWillDestroy(Level level, BlockPos pos, BlockState state, Player player) {
        if (level instanceof ServerLevel sl) {
            int eggs = state.getValue(EGGS);
            if (eggs > 0) {
                EagleEggs.smash(sl, pos, eggs);
            }
            if (!player.isCreative() || eggs > 0) {
                EagleEntity.enrage(sl, pos, player);
            }
        }
        return super.playerWillDestroy(level, pos, state, player);
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState now, boolean moved) {
        if (!now.is(this) && level instanceof ServerLevel sl) {
            EagleEntity.nestGone(sl, pos);
        }
        super.onRemove(state, level, pos, now, moved);
    }

    /** Wild-nest status, the incubating player and the egg's progress through its stage. */
    public static class NestBlockEntity extends BlockEntity {
        int progress;
        @Nullable UUID incubator;
        boolean wild;

        public NestBlockEntity(BlockPos pos, BlockState state) {
            super(Eagles.EAGLE_NEST_BE, pos, state);
        }

        public int progress() {
            return progress;
        }

        public boolean wild() {
            return wild;
        }

        public void setWild(boolean wild) {
            this.wild = wild;
            setChanged();
        }

        @Nullable
        public UUID incubator() {
            return incubator;
        }

        @Override
        protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
            super.saveAdditional(tag, registries);
            tag.putInt("Progress", progress);
            tag.putBoolean("Wild", wild);
            if (incubator != null) {
                tag.putUUID("Incubator", incubator);
            }
        }

        @Override
        protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
            super.loadAdditional(tag, registries);
            progress = tag.getInt("Progress");
            wild = tag.getBoolean("Wild");
            incubator = tag.hasUUID("Incubator") ? tag.getUUID("Incubator") : null;
        }
    }
}
