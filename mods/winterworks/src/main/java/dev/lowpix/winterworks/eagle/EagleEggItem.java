package dev.lowpix.winterworks.eagle;

import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;

/**
 * The eagle egg item: used on an eagle nest it goes into the nest (up to four, where it can hatch); anywhere else it is
 * placed on the ground like a turtle egg (up to four to a block).
 */
public class EagleEggItem extends BlockItem {
    public EagleEggItem(Block block, Properties properties) {
        super(block, properties);
    }

    @Override
    public InteractionResult useOn(UseOnContext ctx) {
        Level level = ctx.getLevel();
        BlockPos pos = ctx.getClickedPos();
        if (level.getBlockState(pos).getBlock() instanceof EagleNestBlock) {
            Player player = ctx.getPlayer();
            if (!EagleNestBlock.addEgg(level, pos, player)) {
                return InteractionResult.FAIL;
            }
            level.playSound(null, pos, SoundEvents.TURTLE_LAY_EGG, SoundSource.BLOCKS, 0.7f, 1.2f);
            if (player == null || !player.getAbilities().instabuild) {
                ctx.getItemInHand().shrink(1);
            }
            return InteractionResult.sidedSuccess(level.isClientSide);
        }
        return super.useOn(ctx);
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext ctx, java.util.List<Component> lines, TooltipFlag flag) {
        lines.add(Component.translatable("item.winterworks.eagle_egg.tip").withStyle(net.minecraft.ChatFormatting.GRAY));
    }
}
