package dev.lowpix.winterworks.fletching;

import java.util.List;
import java.util.Optional;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionContents;

/**
 * What the Fletching Table makes from what is in it (docs/feathers/FLETCHING.md "The table"). Pure logic, shared by the
 * menu (server) and the screen's preview (client).
 *
 * <ul>
 * <li>Assembling: one arrowhead and one quill make one arrow. A feather splits into {@link #QUILLS_PER_FEATHER} quills,
 * so a feather fletches four arrows, like vanilla's 1 feather -> 4 arrows. Quills left in the table's quill holder are
 * used first.</li>
 * <li>Coating: the table's vial holds {@link #VIAL_SIZE} doses. A potion bottle fills it (16 tipped arrows a bottle);
 * a glowstone dust gives {@link #GLOW_DOSES} doses (spectral arrows). What is in the vial is used first.</li>
 * <li>Tipping: finished, uncoated arrows in the arrowhead slot are coated one by one, with no feathers needed.</li>
 * </ul>
 */
public final class FletchingRecipes {
    public static final int QUILLS_PER_FEATHER = 4;
    public static final int VIAL_SIZE = 16;
    public static final int GLOW_DOSES = 4;
    /** Potion bottles stack this high in the table's potion slot. */
    public static final int POTION_STACK = 16;
    /** Glowstone on one of our arrows: a spectral arrow's Glowing (10 s). */
    public static final PotionContents GLOW_COAT = new PotionContents(Optional.empty(), Optional.of(0xFFE9B83D),
            List.of(new MobEffectInstance(MobEffects.GLOWING, 200, 0)));

    // what keeps the table from working (synced to the screen)
    public static final int OK = 0, EMPTY = 1, NO_FEATHER = 2, NO_HEAD = 3, NO_COAT = 4, NOT_TIPPABLE = 5;

    public enum Coat { NONE, POTION, GLOW }

    public enum Mode { ASSEMBLE, TIP }

    /** The next arrow: what it is, how it is made, and what stops it (OK when it can be made). */
    public record Plan(ItemStack result, Mode mode, ArrowSpec spec, Coat coat, int problem) {
        public boolean ok() {
            return problem == OK;
        }

        static Plan fail(int problem) {
            return new Plan(ItemStack.EMPTY, Mode.ASSEMBLE, ArrowSpec.PLAIN, Coat.NONE, problem);
        }
    }

    private FletchingRecipes() {}

    /** A potion bottle the table can pour (a potion, splash or lingering potion with an effect). */
    public static boolean isPotion(ItemStack stack) {
        if (!(stack.is(Items.POTION) || stack.is(Items.SPLASH_POTION) || stack.is(Items.LINGERING_POTION))) {
            return false;
        }
        PotionContents p = stack.getOrDefault(DataComponents.POTION_CONTENTS, PotionContents.EMPTY);
        return p.hasEffects();
    }

    public static boolean isCoating(ItemStack stack) {
        return isPotion(stack) || stack.is(Items.GLOWSTONE_DUST);
    }

    /** A finished arrow without a coat yet (it can be tipped in the table). */
    public static boolean isTippable(ItemStack stack) {
        if (stack.is(Items.ARROW)) {
            return true;
        }
        return (stack.is(FletchingItems.FLETCHED_ARROW) || stack.is(FletchingItems.GOLDEN_ARROW))
                && !stack.has(DataComponents.POTION_CONTENTS);
    }

    public static boolean isGlowCoat(PotionContents p) {
        return p != null && p.potion().isEmpty() && p.customEffects().size() == 1
                && p.customEffects().get(0).getEffect().equals(MobEffects.GLOWING);
    }

    /** What the next arrow will be, given the three slots and what the table holds. */
    public static Plan plan(ItemStack feather, ItemStack head, ItemStack coating, TableStore.Reservoir held) {
        Coat coat;
        PotionContents potion = PotionContents.EMPTY;
        if (held.charges > 0 && held.coat != Coat.NONE) {
            coat = held.coat;
            potion = held.potion;
        } else if (isPotion(coating)) {
            coat = Coat.POTION;
            potion = coating.getOrDefault(DataComponents.POTION_CONTENTS, PotionContents.EMPTY);
        } else if (coating.is(Items.GLOWSTONE_DUST)) {
            coat = Coat.GLOW;
        } else {
            coat = Coat.NONE;
        }

        Head h = Head.of(head);
        if (h != null) {
            Fletching f;
            int trail;
            if (held.quills > 0) {
                f = held.quillType;
                trail = held.quillTrail;
            } else {
                f = Fletching.of(feather);
                if (f == null) {
                    return Plan.fail(NO_FEATHER);
                }
                trail = f.trailOf(feather);
            }
            ArrowSpec spec = new ArrowSpec(h, f, trail);
            return new Plan(make(spec, null, coat, potion), Mode.ASSEMBLE, spec, coat, OK);
        }
        if (head.isEmpty()) {
            return Plan.fail(feather.isEmpty() && held.quills == 0 ? EMPTY : NO_HEAD);
        }
        if (!isTippable(head)) {
            return Plan.fail(NOT_TIPPABLE);
        }
        if (coat == Coat.NONE) {
            return Plan.fail(NO_COAT);
        }
        ArrowSpec spec = ArrowSpec.of(head);
        return new Plan(make(spec, head, coat, potion), Mode.TIP, spec, coat, OK);
    }

    /** One arrow of `spec` with `coat`; when tipping, a copy of `original` keeps its other data (a custom name). */
    static ItemStack make(ArrowSpec spec, ItemStack original, Coat coat, PotionContents potion) {
        if (coat == Coat.NONE) {
            return FletchingItems.arrow(spec, 1);
        }
        if (spec.plain()) {
            return coat == Coat.GLOW ? new ItemStack(Items.SPECTRAL_ARROW) : FletchingItems.tipped(spec, potion, 1);
        }
        ItemStack out = original != null ? original.copyWithCount(1) : FletchingItems.arrow(spec, 1);
        out.set(DataComponents.POTION_CONTENTS, coat == Coat.GLOW ? GLOW_COAT : potion);
        return out;
    }
}
