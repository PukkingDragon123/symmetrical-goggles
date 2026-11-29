package dev.lowpix.winterworks.nether;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;

/**
 * Soul Heat on a Withered Javelin (docs/FIXES_0_4.md "The Withered Javelin"): `stacks` (1-3) built by consecutive
 * hits, good until game tick `until`; each hit inside the window adds one and opens the window again. Kept on the
 * item stack (the data component {@link Javelin#SOUL_HEAT}), so it travels with a thrown javelin and shows on the item
 * (its glow and its icon) and on the HUD pips.
 */
public record SoulHeat(int stacks, long until) {
    public static final Codec<SoulHeat> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.INT.fieldOf("stacks").forGetter(SoulHeat::stacks),
            Codec.LONG.fieldOf("until").forGetter(SoulHeat::until)).apply(i, SoulHeat::new));
    public static final StreamCodec<ByteBuf, SoulHeat> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.VAR_INT, SoulHeat::stacks,
            ByteBufCodecs.VAR_LONG, SoulHeat::until,
            SoulHeat::new);

    /** The stacks still burning at game tick `now` (0 once the window has passed). */
    public int at(long now) {
        return now < until ? stacks : 0;
    }
}
