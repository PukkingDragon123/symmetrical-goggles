package dev.lowpix.winterworks.eagle;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Collecting eagle eggs: only a brush takes one out whole, from a nest or from eggs on the ground. Brushing plays the
 * vanilla brush animation, dust and sound (any block gets those); every {@link #STROKES}th stroke lifts one egg out
 * (mixin.eagle.BrushItemEagleMixin calls {@link #brushStroke}). Anything else that breaks them smashes them.
 */
public final class EagleEggs {
    /** Brush strokes (one each 10 ticks of brushing) to lift one egg out: 2.5 seconds. */
    public static final int STROKES = 5;

    private EagleEggs() {}

    /** True if this block holds eagle eggs a brush can take. */
    public static boolean hasEggs(BlockState s) {
        return s.getBlock() instanceof EagleNestBlock && s.getValue(EagleNestBlock.EGGS) > 0 || s.getBlock() instanceof EagleEggBlock;
    }

    /**
     * One brush stroke on `pos` (`stroke` counts from 1 while the brush is held on it). Every {@link #STROKES}th stroke
     * one egg comes out: into the player's inventory (or dropped), the brush wears by one, and in a wild nest the chicks
     * cry and the mother is alerted. Returns true when an egg came out.
     */
    public static boolean brushStroke(ServerLevel level, BlockPos pos, Player player, ItemStack brush, InteractionHand hand, int stroke) {
        BlockState s = level.getBlockState(pos);
        if (!hasEggs(s) || stroke <= 0 || stroke % STROKES != 0) {
            return false;
        }
        boolean wild = false;
        if (s.getBlock() instanceof EagleNestBlock) {
            wild = level.getBlockEntity(pos) instanceof EagleNestBlock.NestBlockEntity be && be.wild();
            EagleNestBlock.takeEgg(level, pos);
        } else {
            int eggs = s.getValue(EagleEggBlock.EGGS);
            if (eggs > 1) {
                level.setBlock(pos, s.setValue(EagleEggBlock.EGGS, eggs - 1), Block.UPDATE_ALL);
            } else {
                level.removeBlock(pos, false);
            }
        }
        ItemStack egg = new ItemStack(Eagles.EAGLE_EGG);
        if (!player.getInventory().add(egg)) {
            ItemEntity drop = new ItemEntity(level, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, egg);
            drop.setDefaultPickUpDelay();
            level.addFreshEntity(drop);
        }
        level.playSound(null, pos, Eagles.EGG_COLLECT, SoundSource.BLOCKS, 1.0f, 1.0f);
        brush.hurtAndBreak(1, player, hand == InteractionHand.MAIN_HAND ? EquipmentSlot.MAINHAND : EquipmentSlot.OFFHAND);
        if (wild) {
            EagleEntity.alert(level, pos, player);
        }
        return true;
    }

    /** `eggs` eggs smash at `pos` (shell bits, the break sound); nothing drops. */
    public static void smash(ServerLevel level, BlockPos pos, int eggs) {
        EagleEggBlock.breakParticles(level, pos, level.getBlockState(pos).getBlock() instanceof EagleNestBlock ? 0.3 : 0.2, eggs);
    }
}
