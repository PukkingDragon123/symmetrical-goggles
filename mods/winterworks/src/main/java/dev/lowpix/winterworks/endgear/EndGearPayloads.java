package dev.lowpix.winterworks.endgear;

import dev.lowpix.winterworks.Winterworks;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.world.phys.Vec3;

/** The gear's network messages. */
public final class EndGearPayloads {
    private EndGearPayloads() {}

    static final StreamCodec<RegistryFriendlyByteBuf, Vec3> VEC3 = StreamCodec.composite(
            ByteBufCodecs.DOUBLE, Vec3::x, ByteBufCodecs.DOUBLE, Vec3::y, ByteBufCodecs.DOUBLE, Vec3::z, Vec3::new);

    /**
     * Server -> client: a Monolith Wand held by entity `shooter` fired from `from` to `to` (drawn as a fading beam with a
     * particle line; the wand's serpents lunge).
     */
    public record WandBeam(int shooter, Vec3 from, Vec3 to, boolean resisted) implements CustomPacketPayload {
        public static final Type<WandBeam> TYPE = new Type<>(Winterworks.id("wand_beam"));
        public static final StreamCodec<RegistryFriendlyByteBuf, WandBeam> CODEC = StreamCodec.composite(
                ByteBufCodecs.VAR_INT, WandBeam::shooter, VEC3, WandBeam::from, VEC3, WandBeam::to, ByteBufCodecs.BOOL,
                WandBeam::resisted, WandBeam::new);

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }
    }

    /**
     * Server -> client: entity `caster` released a fully charged Monolith Wand and summoned a meteor onto `target`, which
     * lands in `eta` ticks (the targeting ring of runes, the release flash and the call to the sky).
     */
    public record WandSummon(int caster, Vec3 target, int eta) implements CustomPacketPayload {
        public static final Type<WandSummon> TYPE = new Type<>(Winterworks.id("wand_summon"));
        public static final StreamCodec<RegistryFriendlyByteBuf, WandSummon> CODEC = StreamCodec.composite(
                ByteBufCodecs.VAR_INT, WandSummon::caster, VEC3, WandSummon::target, ByteBufCodecs.VAR_INT, WandSummon::eta,
                WandSummon::new);

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }
    }

    /** Server -> client: entity `caster` let go of a Monolith Wand's charge too early (or had nothing to strike): it fizzles. */
    public record WandFizzle(int caster) implements CustomPacketPayload {
        public static final Type<WandFizzle> TYPE = new Type<>(Winterworks.id("wand_fizzle"));
        public static final StreamCodec<RegistryFriendlyByteBuf, WandFizzle> CODEC = StreamCodec.composite(
                ByteBufCodecs.VAR_INT, WandFizzle::caster, WandFizzle::new);

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }
    }

    /** Client -> server: the rider pressed the dragon breath key (key.winterworks.dragon_breath). */
    public record DragonBreath() implements CustomPacketPayload {
        public static final Type<DragonBreath> TYPE = new Type<>(Winterworks.id("dragon_breath"));
        public static final StreamCodec<RegistryFriendlyByteBuf, DragonBreath> CODEC = StreamCodec.unit(new DragonBreath());

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }
    }
}
