package dev.lowpix.winterworks.nether;

import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;

/**
 * What a player is doing with a Withered Javelin, for the poses everyone sees (synced to every client as the
 * attachment {@link Javelin#POSE}): `kind` (one of the constants), since game tick `since`, and the javelin's entity
 * id where it matters (the recall and the vault aim at it; -1 otherwise).
 */
public record JavelinPose(byte kind, long since, int javelin) {
    public static final byte THROW = 1, PLUNGE = 2, RECALL = 3, VAULT = 4, CATCH = 5;
    public static final StreamCodec<ByteBuf, JavelinPose> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.BYTE, JavelinPose::kind,
            ByteBufCodecs.VAR_LONG, JavelinPose::since,
            ByteBufCodecs.VAR_INT, JavelinPose::javelin,
            JavelinPose::new);
}
