package dev.lowpix.winterworks.whale;

import com.mojang.serialization.MapCodec;
import net.minecraft.core.BlockPos;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jetbrains.annotations.Nullable;

/**
 * The cannon (docs/OCEAN_UPDATE.md section 9): use with an empty hand to aim it where you look, use gunpowder to load
 * it (up to 4 shots); a redstone pulse or a sneaking use with an empty hand fires a cannonball. Mined with a pickaxe it
 * drops itself (to move it). Drawn by client.whale.CannonRenderer; on a whale's deck it is a deck cell instead
 * (WhaleDeckActions).
 */
public class CannonBlock extends BaseEntityBlock {
    public static final MapCodec<CannonBlock> CODEC = simpleCodec(CannonBlock::new);
    private static final VoxelShape SHAPE = Block.box(1, 0, 1, 15, 13, 15);

    public CannonBlock(Properties p) {
        super(p);
    }

    @Override
    protected MapCodec<? extends BaseEntityBlock> codec() {
        return CODEC;
    }

    @Override
    protected RenderShape getRenderShape(BlockState state) {
        return RenderShape.ENTITYBLOCK_ANIMATED;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
        return SHAPE;
    }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new CannonBlockEntity(pos, state);
    }

    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState state, @Nullable LivingEntity by, ItemStack stack) {
        super.setPlacedBy(level, pos, state, by, stack);
        if (by != null && level.getBlockEntity(pos) instanceof CannonBlockEntity be) {
            be.yaw = net.minecraft.util.Mth.wrapDegrees(by.getYRot());
        }
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack held, BlockState state, Level level, BlockPos pos, Player p, InteractionHand hand, BlockHitResult hit) {
        if (!held.is(Items.GUNPOWDER)) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        if (!level.isClientSide && level.getBlockEntity(pos) instanceof CannonBlockEntity be && be.load() && !p.getAbilities().instabuild) {
            held.shrink(1);
        }
        return ItemInteractionResult.sidedSuccess(level.isClientSide);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player p, BlockHitResult hit) {
        if (!level.isClientSide && level.getBlockEntity(pos) instanceof CannonBlockEntity be) {
            if (p.isSecondaryUseActive()) {
                be.fire(p);
            } else {
                be.aim(p);
            }
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }

    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block from, BlockPos fromPos, boolean moving) {
        if (!level.isClientSide && level.getBlockEntity(pos) instanceof CannonBlockEntity be) {
            boolean on = level.hasNeighborSignal(pos);
            if (on && !be.powered) {
                be.fire(null);
            }
            be.powered = on;
        }
    }
}
