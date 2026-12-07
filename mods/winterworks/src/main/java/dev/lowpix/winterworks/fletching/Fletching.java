package dev.lowpix.winterworks.fletching;

import com.mojang.serialization.Codec;
import dev.lowpix.winterworks.Winterworks;
import io.netty.buffer.ByteBuf;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.tags.TagKey;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.DyedItemColor;

/**
 * The fletching: the feathers bound to the back of the arrow (docs/feathers/FLETCHING.md "Stats"). Each kind scales the
 * launch speed, the hit damage, the drop (gravity), the draw time and the air drag, and has a trail.
 *
 * <ul>
 * <li>FEATHER, a plain feather: the standard arrow, slightly faster (+5 %; the vanilla arrow included).</li>
 * <li>PARROT: curves in flight (the side you were turning to when you let go) and trails motes in the feather's colour,
 * which is the feather's {@code minecraft:dyed_color}.</li>
 * <li>GOLDEN: very fast and strong, mild homing on the nearest hostile ahead, golden sparkles.</li>
 * <li>EAGLE: bullet-like: twice the speed, almost no drop, little drag (long range), more damage.</li>
 * </ul>
 * The feathers are found by item tag ({@code #winterworks:fletching/...}), so other areas' feather items join by tag.
 */
public enum Fletching implements StringRepresentable {
    //              name       speed  damage gravity draw  drag    default trail
    FEATHER("feather", 1.05f, 1.00f, 1.00f, 1.00f, 0.990f, 0xF3EFE6),
    PARROT("parrot", 1.00f, 1.00f, 0.90f, 1.00f, 0.990f, 0xE23A2E),
    GOLDEN("golden", 1.60f, 1.60f, 0.60f, 0.90f, 0.993f, 0xFFD040),
    EAGLE("eagle", 2.00f, 1.40f, 0.12f, 1.10f, 0.997f, 0xEDEAE2);

    public static final Codec<Fletching> CODEC = StringRepresentable.fromEnum(Fletching::values);
    public static final StreamCodec<ByteBuf, Fletching> STREAM_CODEC = ByteBufCodecs.idMapper(i -> values()[i], Enum::ordinal);

    public static final TagKey<Item> FEATHERS = tag("feathers");
    public static final TagKey<Item> PARROT_FEATHERS = tag("parrot_feathers");
    public static final TagKey<Item> GOLDEN_FEATHERS = tag("golden_feathers");
    public static final TagKey<Item> EAGLE_FEATHERS = tag("eagle_feathers");

    /** A parrot fletching steers this many degrees a tick, for this many ticks of flight. */
    public static final float CURVE_DEGREES = 1.15f;
    public static final int CURVE_TICKS = 36;
    /** Golden homing: the cone (half-angle, degrees), the reach and the most it turns a tick (degrees). */
    public static final float HOMING_CONE = 32f, HOMING_RANGE = 20f, HOMING_TURN = 3.5f;
    /** An eagle arrow flies flat for this many ticks, then drops like any arrow. */
    public static final int EAGLE_FLAT_TICKS = 80;

    private final String name;
    public final float speed, damage, gravity, draw, drag;
    public final int defaultTrail;

    Fletching(String name, float speed, float damage, float gravity, float draw, float drag, int defaultTrail) {
        this.name = name;
        this.speed = speed;
        this.damage = damage;
        this.gravity = gravity;
        this.draw = draw;
        this.drag = drag;
        this.defaultTrail = defaultTrail;
    }

    private static TagKey<Item> tag(String path) {
        return TagKey.create(Registries.ITEM, Winterworks.id("fletching/" + path));
    }

    @Override
    public String getSerializedName() {
        return name;
    }

    public TagKey<Item> tag() {
        return switch (this) {
            case FEATHER -> FEATHERS;
            case PARROT -> PARROT_FEATHERS;
            case GOLDEN -> GOLDEN_FEATHERS;
            case EAGLE -> EAGLE_FEATHERS;
        };
    }

    /** The fletching a feather item makes (by tag), or null if it is no feather. */
    public static Fletching of(ItemStack stack) {
        if (stack.isEmpty()) {
            return null;
        }
        for (Fletching f : new Fletching[]{PARROT, GOLDEN, EAGLE, FEATHER}) {   // the special tags first
            if (stack.is(f.tag())) {
                return f;
            }
        }
        return null;
    }

    /** The trail colour a feather gives: its dyed colour (parrot feathers), else this fletching's default. */
    public int trailOf(ItemStack feather) {
        if (this == PARROT) {
            DyedItemColor dyed = feather.get(DataComponents.DYED_COLOR);
            if (dyed != null) {
                return dyed.rgb() & 0xFFFFFF;
            }
        }
        return defaultTrail;
    }

    /** Does this fletching keep a colour of its own (so arrows with other colours don't stack)? */
    public boolean coloured() {
        return this == PARROT;
    }

    public static Fletching byId(int id) {
        return id >= 0 && id < values().length ? values()[id] : FEATHER;
    }
}
