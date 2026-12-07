package dev.lowpix.winterworks.endmob;

import dev.lowpix.winterworks.endgear.EndGlider;
import dev.lowpix.winterworks.registry.EndSounds;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;

/**
 * The End Bulb (docs/END_UPDATE.md section 6): food that gives {@code end_glow}. Its pollen-charged seeds also top up the
 * End Power of every End item you carry by a quarter (sections 12 and 19; not a Depleted one), wherever you eat it.
 */
public class EndBulbItem extends Item {
    public static final float GLIDER_RESTORE = 0.25f;

    public EndBulbItem(Properties p) {
        super(p);
    }

    @Override
    public ItemStack finishUsingItem(ItemStack stack, Level level, LivingEntity user) {
        if (!level.isClientSide && user instanceof Player p && EndGlider.restore(p, GLIDER_RESTORE) > 0) {
            level.playSound(null, p.getX(), p.getY(), p.getZ(), EndSounds.GLIDER_RECHARGE, SoundSource.PLAYERS, 0.7f, 1.0f);
        }
        return super.finishUsingItem(stack, level, user);
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> lines, TooltipFlag flag) {
        lines.add(Component.translatable("item.winterworks.end_bulb.tip2").withStyle(ChatFormatting.DARK_PURPLE));
    }
}
