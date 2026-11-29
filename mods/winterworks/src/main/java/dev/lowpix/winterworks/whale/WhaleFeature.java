package dev.lowpix.winterworks.whale;

import dev.lowpix.winterworks.registry.OceanBlocks;
import java.util.ArrayList;
import java.util.List;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.player.PlayerBlockBreakEvents;
import net.fabricmc.fabric.api.event.player.UseItemCallback;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.core.Direction;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.item.Instrument;
import net.minecraft.world.item.Instruments;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.phys.Vec3;

/**
 * Wiring for the whale (docs/OCEAN_UPDATE.md sections 8, 9): spawns, the deck's client-to-server actions, goat horns
 * heard by singing whales (their cooldown shortened while answering a song, so the rhythm can be kept), flesh mined in
 * a belly, and the belly dimension's own tick.
 */
public final class WhaleFeature {
    /** The 8 goat horns in note order (the whale sings these). */
    @SuppressWarnings("unchecked")
    static final ResourceKey<Instrument>[] HORNS = new ResourceKey[]{Instruments.PONDER_GOAT_HORN, Instruments.SING_GOAT_HORN,
            Instruments.SEEK_GOAT_HORN, Instruments.FEEL_GOAT_HORN, Instruments.ADMIRE_GOAT_HORN, Instruments.CALL_GOAT_HORN,
            Instruments.YEARN_GOAT_HORN, Instruments.DREAM_GOAT_HORN};
    /** The horn's cooldown while answering a song (vanilla's is 7 s, longer than a beat). */
    public static final int SONG_HORN_COOLDOWN = 24;
    private static final List<ServerPlayer> SHORTEN = new ArrayList<>();

    private WhaleFeature() {}

    public static void init() {
        WhaleSpawns.init();
        PayloadTypeRegistry.playC2S().register(WhalePayloads.DeckUse.TYPE, WhalePayloads.DeckUse.CODEC);
        PayloadTypeRegistry.playC2S().register(WhalePayloads.DeckBreak.TYPE, WhalePayloads.DeckBreak.CODEC);
        ServerPlayNetworking.registerGlobalReceiver(WhalePayloads.DeckUse.TYPE, (p, ctx) -> {
            if (ctx.player().level().getEntity(p.whale()) instanceof Whale w) {
                WhaleDeckActions.use(ctx.player(), w, p.x(), p.y(), p.z(), Direction.from3DDataValue(p.face()), new Vec3(p.hx(), p.hy(), p.hz()),
                        p.offhand() ? InteractionHand.OFF_HAND : InteractionHand.MAIN_HAND);
            }
        });
        ServerPlayNetworking.registerGlobalReceiver(WhalePayloads.DeckBreak.TYPE, (p, ctx) -> {
            if (ctx.player().level().getEntity(p.whale()) instanceof Whale w) {
                WhaleDeckActions.breakCell(ctx.player(), w, p.x(), p.y(), p.z());
            }
        });
        UseItemCallback.EVENT.register((player, level, hand) -> {
            ItemStack s = player.getItemInHand(hand);
            if (!level.isClientSide && s.is(Items.GOAT_HORN) && player instanceof ServerPlayer sp && !player.getCooldowns().isOnCooldown(Items.GOAT_HORN)) {
                hornBlown(sp, s);
            }
            return InteractionResultHolder.pass(s);
        });
        PlayerBlockBreakEvents.AFTER.register((level, player, pos, state, be) -> {
            if (level instanceof ServerLevel sl && sl.dimension() == WhaleBelly.LEVEL && state.is(OceanBlocks.WHALE_FLESH)) {
                WhaleBelly.onFleshMined(sl, player, pos);
            }
        });
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            if (!SHORTEN.isEmpty()) {
                for (ServerPlayer p : SHORTEN) {
                    p.getCooldowns().removeCooldown(Items.GOAT_HORN);
                    p.getCooldowns().addCooldown(Items.GOAT_HORN, SONG_HORN_COOLDOWN);
                }
                SHORTEN.clear();
            }
            WhaleBelly.serverTick(server);
        });
    }

    /** The note (0-7) a goat horn plays, or -1. */
    public static int note(ItemStack horn) {
        Holder<Instrument> i = horn.get(DataComponents.INSTRUMENT);
        if (i == null) {
            return -1;
        }
        for (int k = 0; k < HORNS.length; k++) {
            if (i.is(HORNS[k])) {
                return k;
            }
        }
        return -1;
    }

    /** A goat horn sounded: singing whales within 40 blocks hear the note. */
    public static void hornBlown(ServerPlayer p, ItemStack horn) {
        int note = note(horn);
        if (note < 0) {
            return;
        }
        boolean heard = false;
        for (Whale w : WhalePart.LIVE) {
            if (w.level() == p.level() && w.song() != null && w.distanceToSqr(p) < 40 * 40) {
                w.hearHorn(p, note);
                heard = true;
            }
        }
        if (heard) {
            SHORTEN.add(p);
        }
    }
}
