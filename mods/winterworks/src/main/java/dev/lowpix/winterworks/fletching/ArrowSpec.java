package dev.lowpix.winterworks.fletching;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.util.Mth;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import org.jetbrains.annotations.Nullable;

/**
 * What an arrow is made of: its head, its fletching and its trail colour (the {@code winterworks:arrow} data component
 * on fletched and golden arrows; vanilla arrows are {@link #PLAIN}). All of an arrow's numbers come from here.
 */
public record ArrowSpec(Head head, Fletching fletching, int trail) {
    /** The vanilla arrow: a flint head and plain feathers. */
    public static final ArrowSpec PLAIN = new ArrowSpec(Head.FLINT, Fletching.FEATHER, Fletching.FEATHER.defaultTrail);

    public static final Codec<ArrowSpec> CODEC = RecordCodecBuilder.create(i -> i.group(
            Head.CODEC.fieldOf("head").forGetter(ArrowSpec::head),
            Fletching.CODEC.fieldOf("fletching").forGetter(ArrowSpec::fletching),
            Codec.INT.optionalFieldOf("trail", -1).forGetter(ArrowSpec::trail)
    ).apply(i, ArrowSpec::new));
    public static final StreamCodec<ByteBuf, ArrowSpec> STREAM_CODEC = StreamCodec.composite(
            Head.STREAM_CODEC, ArrowSpec::head, Fletching.STREAM_CODEC, ArrowSpec::fletching, ByteBufCodecs.INT, ArrowSpec::trail,
            ArrowSpec::new);

    public ArrowSpec {
        trail = trail < 0 ? fletching.defaultTrail : trail & 0xFFFFFF;
        if (!fletching.coloured()) {
            trail = fletching.defaultTrail;   // only parrot fletchings keep a colour of their own
        }
    }

    public ArrowSpec(Head head, Fletching fletching) {
        this(head, fletching, -1);
    }

    /** The vanilla arrow (flint and plain feathers)? */
    public boolean plain() {
        return head == Head.FLINT && fletching == Fletching.FEATHER;
    }

    /** Launch speed, as a multiple of the vanilla bow's (or crossbow's, or dispenser's). */
    public float speed() {
        return head.speed * fletching.speed;
    }

    /** Damage at full speed, as a multiple of the vanilla arrow's. */
    public float damage() {
        return head.damage * fletching.damage;
    }

    /**
     * The arrow's base damage (vanilla 2.0). An arrow hits for ceil(speed x base), so the base is divided by the speed
     * multiplier: a fast head hits as hard as its damage says, not harder.
     */
    public double baseDamage() {
        return 2.0 * damage() / speed();
    }

    /** Full-power hit damage from a bow (vanilla 6; crits add more). */
    public int bowDamage() {
        return Mth.ceil(3.0 * speed() * baseDamage() - 1e-4);
    }

    /** Ticks a bow takes to draw fully with this arrow (vanilla 20). The crossbow's charge scales the same way. */
    public int drawTicks() {
        return Math.max(6, Math.round(20f * head.draw * fletching.draw));
    }

    /** The draw time relative to vanilla. */
    public float drawScale() {
        return drawTicks() / 20f;
    }

    /** Gravity a tick (vanilla 0.05). */
    public double gravity() {
        return 0.05 * head.gravity * fletching.gravity;
    }

    /** The spec of an arrow item: from the component, or {@link #PLAIN} for vanilla arrows; null for anything else. */
    @Nullable
    public static ArrowSpec of(ItemStack stack) {
        if (stack.isEmpty()) {
            return null;
        }
        ArrowSpec spec = stack.get(FletchingItems.ARROW_SPEC);
        if (spec != null) {
            return spec;
        }
        if (stack.is(FletchingItems.GOLDEN_ARROW)) {
            return new ArrowSpec(Head.FLINT, Fletching.GOLDEN);
        }
        if (stack.is(FletchingItems.FLETCHED_ARROW)) {
            return new ArrowSpec(Head.IRON, Fletching.FEATHER);
        }
        if (stack.is(Items.ARROW) || stack.is(Items.TIPPED_ARROW) || stack.is(Items.SPECTRAL_ARROW)) {
            return PLAIN;
        }
        return null;
    }
}
