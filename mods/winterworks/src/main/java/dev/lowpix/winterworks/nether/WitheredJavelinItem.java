package dev.lowpix.winterworks.nether;

import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.EquipmentSlotGroup;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.UseAnim;
import net.minecraft.world.item.component.ItemAttributeModifiers;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;

/**
 * The Withered Javelin (docs/FIXES_0_4.md "The Withered Javelin"): a throwing weapon crafted from the Withered
 * Commander's spearhead, a Gilded Binding from a bastion and a blaze rod. Hold use to charge, let go to throw (a
 * ThrownJavelin flies fast and flat on a soul-fire trail and sticks where it lands); a melee jab works too. Hits within
 * the Soul Heat window build up to three stacks that a fully charged throw spends (Javelin#throwJavelin); thrown
 * straight down while falling it is the Plunge. All the mechanics live in {@link Javelin}.
 */
public class WitheredJavelinItem extends Item {
    /** The jab: 7.7 damage (a trident's 9, less 15%), slow. */
    public static final double DAMAGE = 6.7, SPEED = -2.9;
    /** Ticks of charge: a throw needs MIN_CHARGE, a full (spending) throw FULL_CHARGE. */
    public static final int MIN_CHARGE = 6, FULL_CHARGE = 16;

    public WitheredJavelinItem(Properties properties) {
        super(properties);
    }

    public static ItemAttributeModifiers createAttributes() {
        return ItemAttributeModifiers.builder()
                .add(Attributes.ATTACK_DAMAGE, new AttributeModifier(BASE_ATTACK_DAMAGE_ID, DAMAGE, AttributeModifier.Operation.ADD_VALUE),
                        EquipmentSlotGroup.MAINHAND)
                .add(Attributes.ATTACK_SPEED, new AttributeModifier(BASE_ATTACK_SPEED_ID, SPEED, AttributeModifier.Operation.ADD_VALUE),
                        EquipmentSlotGroup.MAINHAND)
                .build();
    }

    /** How much of a full charge `ticks` of use is (0 below a throw, 0.5 at the first throw, 1 at a full charge). */
    public static float power(int ticks) {
        if (ticks < MIN_CHARGE) {
            return 0f;
        }
        return Math.min(1f, 0.5f + 0.5f * (ticks - MIN_CHARGE) / (float) (FULL_CHARGE - MIN_CHARGE));
    }

    @Override
    public boolean canAttackBlock(BlockState state, Level level, BlockPos pos, Player player) {
        return !player.isCreative();
    }

    @Override
    public int getEnchantmentValue() {
        return 12;
    }

    @Override
    public boolean isValidRepairItem(ItemStack stack, ItemStack repair) {
        return repair.is(Items.BLAZE_ROD);
    }

    @Override
    public UseAnim getUseAnimation(ItemStack stack) {
        return UseAnim.SPEAR;
    }

    @Override
    public int getUseDuration(ItemStack stack, LivingEntity entity) {
        return 72000;
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (stack.getDamageValue() >= stack.getMaxDamage() - 1) {
            return InteractionResultHolder.fail(stack);
        }
        player.startUsingItem(hand);
        return InteractionResultHolder.consume(stack);
    }

    @Override
    public void releaseUsing(ItemStack stack, Level level, LivingEntity user, int left) {
        if (user instanceof Player player) {
            int ticks = getUseDuration(stack, user) - left;
            if (ticks >= MIN_CHARGE) {
                Javelin.throwJavelin(level, player, stack, power(ticks), ticks >= FULL_CHARGE);
            }
        }
    }

    // ---- the jab: a strong hit (near a full attack charge) builds Soul Heat

    @Override
    public float getAttackDamageBonus(Entity target, float damage, DamageSource source) {
        if (source.getEntity() instanceof Player p && !p.level().isClientSide) {
            Javelin.noteJab(p, damage >= 0.8f * p.getAttributeValue(Attributes.ATTACK_DAMAGE));
        }
        return 0f;
    }

    @Override
    public boolean hurtEnemy(ItemStack stack, LivingEntity target, LivingEntity attacker) {
        return true;
    }

    @Override
    public void postHurtEnemy(ItemStack stack, LivingEntity target, LivingEntity attacker) {
        stack.hurtAndBreak(1, attacker, EquipmentSlot.MAINHAND);
        if (attacker instanceof Player p && Javelin.takeJab(p)) {
            Javelin.addHeat(stack, attacker.level(), p);
        }
    }

    @Override
    public void inventoryTick(ItemStack stack, Level level, Entity entity, int slot, boolean selected) {
        if (!level.isClientSide) {
            SoulHeat heat = stack.get(Javelin.SOUL_HEAT);
            if (heat != null && heat.at(level.getGameTime()) == 0) {
                stack.remove(Javelin.SOUL_HEAT);   // burnt out
            }
        }
    }

    @Override
    public boolean allowComponentsUpdateAnimation(Player player, InteractionHand hand, ItemStack oldStack, ItemStack newStack) {
        return false;   // heat and wear change the stack often: no re-equip bob
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, java.util.List<Component> lines, TooltipFlag flag) {
        lines.add(Component.translatable("item.winterworks.withered_javelin.tip").withStyle(net.minecraft.ChatFormatting.GRAY));
        lines.add(Component.translatable("item.winterworks.withered_javelin.tip2").withStyle(net.minecraft.ChatFormatting.DARK_AQUA));
    }
}
