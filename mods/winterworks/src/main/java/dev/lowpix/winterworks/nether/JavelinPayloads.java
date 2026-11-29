package dev.lowpix.winterworks.nether;

import dev.lowpix.winterworks.Winterworks;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/** Client -> server inputs of the Withered Javelin that vanilla has no packet for (player input is client-side). */
public final class JavelinPayloads {
    private JavelinPayloads() {}

    /** Sneak + use with an empty main hand: pull your javelins back along their soul-fire chains. */
    public record Recall() implements CustomPacketPayload {
        public static final Type<Recall> TYPE = new Type<>(Winterworks.id("javelin_recall"));
        public static final StreamCodec<RegistryFriendlyByteBuf, Recall> CODEC = StreamCodec.unit(new Recall());

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }
    }

    /** Sneak + jump with a Vault javelin stuck somewhere: dash to the javelin with entity id `javelin`. */
    public record Vault(int javelin) implements CustomPacketPayload {
        public static final Type<Vault> TYPE = new Type<>(Winterworks.id("javelin_vault"));
        public static final StreamCodec<RegistryFriendlyByteBuf, Vault> CODEC = StreamCodec.composite(
                ByteBufCodecs.VAR_INT, Vault::javelin, Vault::new);

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }
    }
}
