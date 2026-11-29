package dev.lowpix.winterworks.endgear;

import dev.lowpix.winterworks.registry.EndItems;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.phys.Vec3;

/**
 * The Monolith Bulwark (docs/END_UPDATE.md section 17): a tower shield made in a smithing table from the Obsidian Shield
 * and Monolith Plates. Everything the Obsidian Shield does (half of every blocked hit thrown back, the sneak-block
 * shockwave, wear, axes knock it down), and more: it covers a wider arc (blows from up to 120 degrees off where you
 * face, the vanilla shield's 90; mixin.endgear.EndGearLivingEntityMixin) and its shockwave is stronger (radius 6, 6
 * damage, a harder shove). Repaired with Monolith Plates.
 */
public class MonolithBulwarkItem extends ObsidianShieldItem {
    public static final double RADIUS = 6.0, STRENGTH = 2.4;
    public static final float DAMAGE = 6f;
    /** Blocks a blow when the direction from its source to you, against where you face, is below this (vanilla: 0). */
    public static final double WIDE = 0.5;

    public MonolithBulwarkItem(Properties p) {
        super(p);
    }

    @Override
    public double shockwaveRadius() {
        return RADIUS;
    }

    @Override
    public float shockwaveDamage() {
        return DAMAGE;
    }

    @Override
    public double shockwaveStrength() {
        return STRENGTH;
    }

    @Override
    public boolean isValidRepairItem(ItemStack stack, ItemStack repair) {
        return repair.is(EndItems.MONOLITH_PLATE);
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> lines, TooltipFlag flag) {
        lines.add(Component.translatable("item.winterworks.monolith_bulwark.tip").withStyle(ChatFormatting.GRAY));
        lines.add(Component.translatable("item.winterworks.obsidian_shield.tip").withStyle(ChatFormatting.GRAY));
        lines.add(Component.translatable("item.winterworks.monolith_bulwark.tip2").withStyle(ChatFormatting.GRAY));
    }

    /** Does a raised Bulwark stop this blow? The vanilla rule with the wider arc. */
    public static boolean blocks(LivingEntity self, DamageSource src) {
        if (src.is(DamageTypeTags.BYPASSES_SHIELD) || src.getDirectEntity() instanceof AbstractArrow a && a.getPierceLevel() > 0) {
            return false;
        }
        Vec3 from = src.getSourcePosition();
        if (from == null) {
            return false;
        }
        Vec3 view = self.calculateViewVector(0f, self.getYHeadRot());
        Vec3 to = from.vectorTo(self.position());
        to = new Vec3(to.x, 0, to.z).normalize();
        return to.dot(view) < WIDE;
    }
}
