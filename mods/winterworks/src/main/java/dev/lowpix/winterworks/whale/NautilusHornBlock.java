package dev.lowpix.winterworks.whale;

import com.mojang.serialization.MapCodec;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/** The Nautilus Horn as a decorative block (it keeps its binding: NautilusHornBlockEntity). */
public class NautilusHornBlock extends BaseEntityBlock {
    public static final MapCodec<NautilusHornBlock> CODEC = simpleCodec(NautilusHornBlock::new);
    private static final VoxelShape SHAPE = Block.box(1, 0, 5, 15, 15, 11);

    public NautilusHornBlock(Properties p) {
        super(p);
    }

    @Override
    protected MapCodec<? extends BaseEntityBlock> codec() {
        return CODEC;
    }

    @Override
    protected RenderShape getRenderShape(BlockState state) {
        return RenderShape.MODEL;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
        return SHAPE;
    }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new NautilusHornBlockEntity(pos, state);
    }
}
