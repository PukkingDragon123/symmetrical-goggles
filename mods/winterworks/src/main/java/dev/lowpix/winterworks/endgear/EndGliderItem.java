package dev.lowpix.winterworks.endgear;

import dev.lowpix.winterworks.registry.EndSounds;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.Util;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundSource;
import dev.lowpix.winterworks.registry.EndItems;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.SlotAccess;
import net.minecraft.world.inventory.ClickAction;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.UseAnim;
import net.minecraft.world.level.Level;

/**
 * The End Glider, the asteroid glider (docs/ROUND_2.md section 3.3; the flight, charge and heat are endgear.EndGlider).
 * Hold use in the air to glide (alone), or press it while flying on an Elytra for a wing beat. No durability: it runs
 * on End Power (endgear.EndPower, the glowing purple bar) that flight drains and the End (fast under an eclipse) or an
 * End Bulb refills; run flat, it is Depleted until repaired with Enderfly Wings. The server keeps its charge and heat
 * here, in {@link #inventoryTick}, every {@link EndGlider#STEP} ticks.
 */
public class EndGliderItem extends Item implements EndPowered {
    /** Each Enderfly Wing restores this share of a full charge. */
    public static final float WING_REPAIR = 0.25f;

    public EndGliderItem(Properties p) {
        super(p);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (EndGlider.freeFlight(player)) {
            // a wing beat: a push along the look, then the wings need a moment (the cooldown) before the next
            player.setDeltaMovement(EndGlider.beat(player.getDeltaMovement(), player.getLookAngle()));
            player.getCooldowns().addCooldown(this, EndGlider.BEAT_COOLDOWN);
            player.startUsingItem(hand);
            if (!level.isClientSide) {
                EndGlider.spendBeat(player, stack);
                level.playSound(null, player.getX(), player.getY(), player.getZ(), EndSounds.GLIDER_BOOST, SoundSource.PLAYERS,
                        0.8f, 0.95f + level.random.nextFloat() * 0.1f);
            }
            return InteractionResultHolder.consume(stack);
        }
        if (!EndGlider.canHangGlide(player)) {
            // on the ground: nothing (holding use keeps trying till you're airborne); flat or overheated: a dull fizz
            if (!level.isClientSide && !player.onGround() && !EndGlider.ready(stack)) {
                level.playSound(null, player.getX(), player.getY(), player.getZ(), EndSounds.GLIDER_EMPTY, SoundSource.PLAYERS, 0.5f,
                        1.3f);
                player.getCooldowns().addCooldown(this, 10);
            }
            return InteractionResultHolder.pass(stack);
        }
        player.startUsingItem(hand);
        if (!level.isClientSide) {
            level.playSound(null, player.getX(), player.getY(), player.getZ(), EndSounds.GLIDER_FLAP, SoundSource.PLAYERS, 1.0f,
                    0.95f + level.random.nextFloat() * 0.1f);
        }
        return InteractionResultHolder.consume(stack);
    }

    @Override
    public void onUseTick(Level level, LivingEntity user, ItemStack stack, int remaining) {
        if (!(user instanceof Player p)) {
            return;
        }
        boolean flight = EndGlider.freeFlight(p);
        if (!flight && !EndGlider.canHangGlide(p)) {
            user.releaseUsingItem();   // landed (or in water, grabbed a ladder, ran flat, overheated): the glide ends
        } else if (flight && getUseDuration(stack, user) - remaining >= EndGlider.BEAT_SHOW) {
            user.releaseUsingItem();   // the beat's stroke is done
        }
    }

    /** Server: drain or recharge, warm or cool, every {@link EndGlider#STEP} ticks. */
    @Override
    public void inventoryTick(ItemStack stack, Level level, Entity entity, int slot, boolean selected) {
        if (level.isClientSide || !(entity instanceof Player p) || level.getGameTime() % EndGlider.STEP != 0) {
            return;
        }
        EndGlider.update(p, stack, level, EndGlider.STEP, EndGlider.speed(p));
    }

    @Override
    public UseAnim getUseAnimation(ItemStack stack) {
        return UseAnim.NONE;
    }

    @Override
    public int getUseDuration(ItemStack stack, LivingEntity user) {
        return 72000;
    }

    // ------------------------------------------------------------------------------------------------ End Power

    @Override
    public float repairFraction(ItemStack material) {
        return material.is(EndItems.ENDERFLY_WING) ? WING_REPAIR : 0f;
    }

    /** Click Enderfly Wings onto it (right click) to repair it. */
    @Override
    public boolean overrideOtherStackedOnMe(ItemStack stack, ItemStack other, Slot slot, ClickAction action, Player player,
                                            SlotAccess access) {
        return EndPower.clickRepair(stack, other, action, player);
    }

    @Override
    public boolean isBarVisible(ItemStack stack) {
        return true;
    }

    @Override
    public int getBarWidth(ItemStack stack) {
        return EndPower.barWidth(stack);
    }

    /** A glowing purple that pulses (quicker and dimmer when low; a sullen ember while overheated; dull when Depleted). */
    @Override
    public int getBarColor(ItemStack stack) {
        if (EndGlider.overheated(stack) && !EndPower.depleted(stack)) {
            float pulse = 0.5f + 0.5f * (float) Math.sin(Util.getMillis() / 1000.0 * 9.0);
            return EndPower.mix(0xB0302A, 0xFF8A3A, pulse);
        }
        return EndPower.barColor(stack);
    }

    /** Charge and heat change all the time: no re-equip bob in hand when the server sends the new numbers. */
    @Override
    public boolean allowComponentsUpdateAnimation(Player player, InteractionHand hand, ItemStack oldStack, ItemStack newStack) {
        return !(oldStack.is(this) && newStack.is(this));
    }

    @Override
    public boolean allowContinuingBlockBreaking(Player player, ItemStack oldStack, ItemStack newStack) {
        return oldStack.is(this) && newStack.is(this) || ItemStack.isSameItemSameComponents(oldStack, newStack);
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> lines, TooltipFlag flag) {
        EndPower.tooltip(stack, lines);
        if (EndGlider.overheated(stack)) {
            lines.add(Component.translatable("item.winterworks.end_glider.overheated").withStyle(ChatFormatting.RED));
        } else if (EndGlider.heat(stack) > 0.05f) {
            lines.add(Component.translatable("item.winterworks.end_glider.heat", Math.round(100f * EndGlider.heat(stack)))
                    .withStyle(ChatFormatting.GOLD));
        }
        lines.add(Component.translatable("item.winterworks.end_glider.tip").withStyle(ChatFormatting.GRAY));
        lines.add(Component.translatable("item.winterworks.end_glider.tip2").withStyle(ChatFormatting.GRAY));
        lines.add(Component.translatable("item.winterworks.end_glider.tip4").withStyle(ChatFormatting.DARK_GRAY));
    }
}
