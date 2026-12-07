package dev.lowpix.winterworks.fletching;

import com.mojang.serialization.Codec;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * The arrowhead (docs/feathers/FLETCHING.md "Stats"). Each head scales the arrow's launch speed, its hit damage (as a
 * multiple of the vanilla arrow's), the bow's draw time (and the crossbow's charge time) and the arrow's drop.
 * Flint is the vanilla arrow and the strong all-rounder; gold is fast and weak; iron hits hard but flies and draws
 * slowly; gunpowder is slow to draw and explodes on impact.
 */
public enum Head implements StringRepresentable {
    //            name         speed  damage draw  gravity
    FLINT("flint", 1.00f, 1.00f, 1.00f, 1.00f),
    IRON("iron", 0.82f, 1.35f, 1.30f, 1.10f),
    GOLD("gold", 1.30f, 0.70f, 0.70f, 0.90f),
    GUNPOWDER("gunpowder", 0.75f, 0.50f, 1.60f, 1.20f);

    public static final Codec<Head> CODEC = StringRepresentable.fromEnum(Head::values);
    public static final StreamCodec<ByteBuf, Head> STREAM_CODEC = ByteBufCodecs.idMapper(i -> values()[i], Enum::ordinal);

    private final String name;
    public final float speed, damage, draw, gravity;

    Head(String name, float speed, float damage, float draw, float gravity) {
        this.name = name;
        this.speed = speed;
        this.damage = damage;
        this.draw = draw;
        this.gravity = gravity;
    }

    @Override
    public String getSerializedName() {
        return name;
    }

    /** The arrowhead item that makes this head. */
    public Item item() {
        return switch (this) {
            case FLINT -> FletchingItems.FLINT_ARROWHEAD;
            case IRON -> FletchingItems.IRON_ARROWHEAD;
            case GOLD -> FletchingItems.GOLDEN_ARROWHEAD;
            case GUNPOWDER -> FletchingItems.GUNPOWDER_ARROWHEAD;
        };
    }

    /** The head an arrowhead item makes, or null. */
    public static Head of(ItemStack stack) {
        for (Head h : values()) {
            if (stack.is(h.item())) {
                return h;
            }
        }
        return null;
    }

    public static Head byId(int id) {
        return id >= 0 && id < values().length ? values()[id] : FLINT;
    }
}
