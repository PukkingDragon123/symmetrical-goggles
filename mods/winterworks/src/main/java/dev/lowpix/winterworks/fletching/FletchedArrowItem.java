package dev.lowpix.winterworks.fletching;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.function.Consumer;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Direction;
import net.minecraft.core.Position;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.Style;
import net.minecraft.network.chat.TextColor;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.item.ArrowItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

/**
 * The fletched arrow and the golden arrow (docs/feathers/FLETCHING.md "Items"): an arrow whose head and fletching live in
 * the {@code winterworks:arrow} component, with an optional potion ({@code minecraft:potion_contents}) like a tipped
 * arrow. The name says what it is ("Parrot-Fletched Iron Arrow of Poison"); the tooltip gives its numbers.
 */
public class FletchedArrowItem extends ArrowItem {
    private final boolean golden;

    public FletchedArrowItem(boolean golden, Properties properties) {
        super(properties);
        this.golden = golden;
    }

    public ArrowSpec spec(ItemStack stack) {
        ArrowSpec spec = ArrowSpec.of(stack);
        return spec == null ? ArrowSpec.PLAIN : spec;
    }

    @Override
    public AbstractArrow createArrow(Level level, ItemStack stack, LivingEntity shooter, @Nullable ItemStack weapon) {
        return new FletchedArrow(level, shooter, stack.copyWithCount(1), weapon);
    }

    @Override
    public Projectile asProjectile(Level level, Position pos, ItemStack stack, Direction direction) {
        FletchedArrow arrow = new FletchedArrow(level, pos.x(), pos.y(), pos.z(), stack.copyWithCount(1), null);
        arrow.pickup = AbstractArrow.Pickup.ALLOWED;
        return arrow;
    }

    // ------------------------------------------------------------------------------------------------ name and tooltip

    @Override
    public Component getName(ItemStack stack) {
        ArrowSpec spec = spec(stack);
        MutableComponent name;
        if (golden) {
            name = Component.translatable("item.winterworks.golden_arrow");
        } else {
            name = Component.translatable("item.winterworks.fletched_arrow.head." + spec.head().getSerializedName());
            if (spec.fletching() != Fletching.FEATHER) {
                name = Component.translatable("item.winterworks.fletched_arrow.fletched." + spec.fletching().getSerializedName(), name);
            }
        }
        PotionContents potion = stack.getOrDefault(DataComponents.POTION_CONTENTS, PotionContents.EMPTY);
        if (FletchingRecipes.isGlowCoat(potion)) {
            return Component.translatable("item.winterworks.fletched_arrow.spectral", name);
        }
        Component effect = effectName(potion);
        return effect == null ? name : Component.translatable("item.winterworks.fletched_arrow.tipped", name, effect);
    }

    /** The name of a potion's first effect ("Poison"), or null. */
    @Nullable
    static Component effectName(PotionContents potion) {
        for (MobEffectInstance e : potion.getAllEffects()) {
            return e.getEffect().value().getDisplayName();
        }
        return null;
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, List<Component> lines, TooltipFlag flag) {
        statLines(spec(stack), lines::add);
        PotionContents potion = stack.get(DataComponents.POTION_CONTENTS);
        if (potion != null) {
            potionLines(potion, lines::add, context.tickRate());
        }
    }

    /** The potion an arrow carries, as vanilla's tipped arrows show it (potion effects last 1/8 as long on an arrow). */
    public static void potionLines(PotionContents potion, Consumer<Component> out, float tickRate) {
        if (potion.potion().isPresent()) {
            PotionContents.addPotionTooltip(potion.potion().get().value().getEffects(), out, 0.125f, tickRate);
        }
        if (!potion.customEffects().isEmpty()) {
            PotionContents.addPotionTooltip(potion.customEffects(), out, 1f, tickRate);
        }
    }

    /** An arrow's numbers: head and fletching, damage, speed, draw time and what it does in flight. */
    public static void statLines(ArrowSpec spec, Consumer<Component> out) {
        out.accept(Component.translatable("tooltip.winterworks.arrow.parts",
                Component.translatable("tooltip.winterworks.arrow.head." + spec.head().getSerializedName()),
                Component.translatable("tooltip.winterworks.arrow.fletching." + spec.fletching().getSerializedName()))
                .withStyle(ChatFormatting.GRAY));
        out.accept(Component.translatable("tooltip.winterworks.arrow.stats", spec.bowDamage(),
                String.format(Locale.ROOT, "%d%%", Math.round(spec.speed() * 100)),
                String.format(Locale.ROOT, "%.2f", spec.drawTicks() / 20f)).withStyle(ChatFormatting.DARK_GREEN));
        for (Component trait : traits(spec)) {
            out.accept(trait);
        }
    }

    /** What an arrow does besides flying straight, one coloured line each. */
    public static List<Component> traits(ArrowSpec spec) {
        List<Component> out = new ArrayList<>();
        switch (spec.fletching()) {
            case PARROT -> out.add(Component.translatable("tooltip.winterworks.arrow.trait.parrot")
                    .withStyle(Style.EMPTY.withColor(TextColor.fromRgb(readable(spec.trail())))));
            case GOLDEN -> out.add(Component.translatable("tooltip.winterworks.arrow.trait.golden").withStyle(ChatFormatting.GOLD));
            case EAGLE -> out.add(Component.translatable("tooltip.winterworks.arrow.trait.eagle").withStyle(ChatFormatting.AQUA));
            default -> {
            }
        }
        if (spec.head() == Head.GUNPOWDER) {
            out.add(Component.translatable("tooltip.winterworks.arrow.trait.gunpowder").withStyle(ChatFormatting.RED));
        }
        return out;
    }

    /** A trail colour lifted so dark feathers still read on the tooltip's dark background. */
    static int readable(int rgb) {
        int r = rgb >> 16 & 255, g = rgb >> 8 & 255, b = rgb & 255;
        int max = Math.max(r, Math.max(g, b));
        if (max >= 150) {
            return rgb & 0xFFFFFF;
        }
        float k = max == 0 ? 0 : 150f / max;
        return Math.min(255, Math.round(r * k + 40)) << 16 | Math.min(255, Math.round(g * k + 40)) << 8 | Math.min(255, Math.round(b * k + 40));
    }
}
