package dev.lowpix.winterworks.whale;

import dev.lowpix.winterworks.Winterworks;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/** Client to server: what a player did to a whale's deck (the client picks the cell; WhaleDeckActions checks it). */
public final class WhalePayloads {
    private WhalePayloads() {}

    /** Right-click on cell (x, y, z) (y -1: the plate), face (deck-local, Direction 3D value), at local point (hx, hy, hz). */
    public record DeckUse(int whale, int x, int y, int z, int face, float hx, float hy, float hz, boolean offhand) implements CustomPacketPayload {
        public static final Type<DeckUse> TYPE = new Type<>(Winterworks.id("whale_deck_use"));
        public static final StreamCodec<ByteBuf, DeckUse> CODEC = new StreamCodec<>() {
            @Override
            public DeckUse decode(ByteBuf b) {
                return new DeckUse(ByteBufCodecs.VAR_INT.decode(b), b.readByte(), b.readByte(), b.readByte(), b.readByte(), b.readFloat(), b.readFloat(),
                        b.readFloat(), b.readBoolean());
            }

            @Override
            public void encode(ByteBuf b, DeckUse p) {
                ByteBufCodecs.VAR_INT.encode(b, p.whale);
                b.writeByte(p.x);
                b.writeByte(p.y);
                b.writeByte(p.z);
                b.writeByte(p.face);
                b.writeFloat(p.hx);
                b.writeFloat(p.hy);
                b.writeFloat(p.hz);
                b.writeBoolean(p.offhand);
            }
        };

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }
    }

    /** The client finished mining cell (x, y, z). */
    public record DeckBreak(int whale, int x, int y, int z) implements CustomPacketPayload {
        public static final Type<DeckBreak> TYPE = new Type<>(Winterworks.id("whale_deck_break"));
        public static final StreamCodec<RegistryFriendlyByteBuf, DeckBreak> CODEC = StreamCodec.composite(
                ByteBufCodecs.VAR_INT, DeckBreak::whale, ByteBufCodecs.VAR_INT, DeckBreak::x, ByteBufCodecs.VAR_INT, DeckBreak::y,
                ByteBufCodecs.VAR_INT, DeckBreak::z, DeckBreak::new);

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }
    }
}
