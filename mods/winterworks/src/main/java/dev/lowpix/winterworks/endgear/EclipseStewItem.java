package dev.lowpix.winterworks.endgear;

import dev.lowpix.winterworks.end.Eclipse;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;

/**
 * The Stew of Eclipse (docs/ROUND_2.md section 3.4): End Pollen, chorus fruit and a bowl. Eaten while an End Eclipse is on
 * ({@link Eclipse#isActive}) it is a boss-fight feast: Strength II, Resistance II, Regeneration II, Speed II, Jump Boost
 * II, Absorption IV and Fire Resistance for 3 minutes. Any other time it is just a weak stew (6 hunger, Regeneration I
 * for 5 s). Always edible; the bowl comes back (FoodProperties.usingConvertsTo).
 */
public class EclipseStewItem extends Item {
    /** The feast's length (ticks): 3 minutes. */
    public static final int FEAST = 3 * 60 * 20;
    /** The plain stew's Regeneration I (ticks). */
    public static final int PLAIN = 5 * 20;

    public EclipseStewItem(Properties p) {
        super(p);
    }

    /** The eclipse feast's effects: (effect, amplifier). */
    public static List<MobEffectInstance> feast() {
        return List.of(eff(MobEffects.DAMAGE_BOOST, 1), eff(MobEffects.DAMAGE_RESISTANCE, 1), eff(MobEffects.REGENERATION, 1),
                eff(MobEffects.MOVEMENT_SPEED, 1), eff(MobEffects.JUMP, 1), eff(MobEffects.ABSORPTION, 3),
                eff(MobEffects.FIRE_RESISTANCE, 0));
    }

    private static MobEffectInstance eff(Holder<MobEffect> e, int amp) {
        return new MobEffectInstance(e, FEAST, amp);
    }

    @Override
    public ItemStack finishUsingItem(ItemStack stack, Level level, LivingEntity user) {
        if (!level.isClientSide) {
            if (Eclipse.isActive(level)) {
                feast().forEach(user::addEffect);
                level.playSound(null, user.getX(), user.getY(), user.getZ(), SoundEvents.BEACON_POWER_SELECT, SoundSource.PLAYERS, 0.8f, 0.7f);
                if (level instanceof ServerLevel sl) {
                    sl.sendParticles(ParticleTypes.REVERSE_PORTAL, user.getX(), user.getY() + 1.0, user.getZ(), 40, 0.5, 0.8, 0.5, 0.05);
                    sl.sendParticles(ParticleTypes.END_ROD, user.getX(), user.getY() + 1.0, user.getZ(), 12, 0.4, 0.6, 0.4, 0.03);
                }
            } else {
                user.addEffect(new MobEffectInstance(MobEffects.REGENERATION, PLAIN, 0));
            }
        }
        return super.finishUsingItem(stack, level, user);
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> lines, TooltipFlag flag) {
        lines.add(Component.translatable("item.winterworks.stew_of_eclipse.tip").withStyle(ChatFormatting.DARK_PURPLE));
        lines.add(Component.translatable("item.winterworks.stew_of_eclipse.tip2").withStyle(ChatFormatting.GRAY));
    }
}
