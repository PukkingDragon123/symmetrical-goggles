package dev.lowpix.winterworks.client.whale;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.registry.OceanBlocks;
import dev.lowpix.winterworks.registry.OceanItems;
import dev.lowpix.winterworks.whale.Whale;
import dev.lowpix.winterworks.whale.WhaleDeck;
import dev.lowpix.winterworks.whale.WhaleFrame;
import dev.lowpix.winterworks.whale.WhalePart;
import dev.lowpix.winterworks.whale.WhalePayloads;
import java.util.List;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderContext;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.BarrelBlock;
import net.minecraft.world.level.block.ChestBlock;
import net.minecraft.world.level.block.CraftingTableBlock;
import net.minecraft.world.level.block.FenceGateBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jetbrains.annotations.Nullable;

/**
 * The client half of whale decks: picking the deck cell under the crosshair (mixin GameRenderer.pick), mining it
 * (timed here like vanilla's block breaking, then WhalePayloads.DeckBreak), using it (WhalePayloads.DeckUse), the
 * outline round the picked cell, and carrying the local player along when the whale moves under them (the server
 * carries everything else).
 */
public final class WhaleDeckClient {
    /** The deck cell under the crosshair this frame, or null. */
    @Nullable
    static Target target;
    @Nullable
    private static Mining mining;
    private static int delay;

    record Target(Whale whale, WhaleDeck.Hit hit) {}

    /** A cell being mined: its whale, cell, progress, and the crack stage drawn (0-9). */
    record Mining(Whale whale, int x, int y, int z, float progress, int stage) {}

    private WhaleDeckClient() {}

    public static boolean active() {
        return target != null;
    }

    @Nullable
    static Mining mining(Whale w) {
        return mining != null && mining.whale == w ? mining : null;
    }

    // ------------------------------------------------------------------------------------------ picking

    /** After vanilla's pick: a deck cell nearer than what it found takes over the crosshair. */
    public static void pick(Minecraft mc, float partial) {
        target = null;
        Entity cam = mc.getCameraEntity();
        if (cam == null || mc.level == null || mc.player == null || WhalePart.LIVE.isEmpty() || mc.player.isSpectator()) {
            return;
        }
        Vec3 eye = cam.getEyePosition(partial);
        double reach = mc.player.blockInteractionRange();
        Vec3 to = eye.add(cam.getViewVector(partial).scale(reach));
        WhaleDeck.Hit best = null;
        Whale bw = null;
        for (Whale w : WhalePart.LIVE) {
            if (w.level() != mc.level || w.isCalf() || w.isRemoved() || w.distanceToSqr(eye) > 60 * 60) {
                continue;
            }
            WhaleDeck.Hit h = w.deck.raycast(w.frame(partial), eye, to);
            if (h != null && (best == null || h.distance() < best.distance())) {
                best = h;
                bw = w;
            }
        }
        if (best == null) {
            return;
        }
        HitResult v = mc.hitResult;
        double vd = v == null || v.getType() == HitResult.Type.MISS ? Double.MAX_VALUE : v.getLocation().distanceTo(eye);
        if (best.distance() <= vd + 0.05) {
            target = new Target(bw, best);
            Vec3 at = bw.frame(partial).toWorld(best.local());
            mc.hitResult = BlockHitResult.miss(at, net.minecraft.core.Direction.UP, BlockPos.containing(at));
            mc.crosshairPickEntity = null;
        }
    }

    // ------------------------------------------------------------------------------------------ mining

    /** Minecraft.startAttack on a deck cell. */
    public static boolean startAttack(Minecraft mc) {
        LocalPlayer p = mc.player;
        Target t = target;
        if (t == null || p == null) {
            return false;
        }
        p.swing(InteractionHand.MAIN_HAND);
        WhaleDeck.Hit h = t.hit;
        if (h.plate()) {
            return false;
        }
        BlockState s = t.whale.deck.get(h.x(), h.y(), h.z());
        if (s == null || delay > 0) {
            return false;
        }
        mining = new Mining(t.whale, h.x(), h.y(), h.z(), 0f, 0);
        if (p.getAbilities().instabuild) {
            finish(mc);
            delay = 5;
            return true;
        }
        progress(mc, s);
        return false;
    }

    /** Minecraft.continueAttack (the attack key held) on a deck cell. */
    public static void continueAttack(Minecraft mc, boolean down) {
        if (delay > 0) {
            delay--;
        }
        Target t = target;
        if (!down || t == null || t.hit.plate() || mc.player == null || mc.player.isUsingItem()) {
            mining = null;
            return;
        }
        WhaleDeck.Hit h = t.hit;
        BlockState s = t.whale.deck.get(h.x(), h.y(), h.z());
        if (s == null) {
            mining = null;
            return;
        }
        if (mining == null || mining.whale != t.whale || mining.x != h.x() || mining.y != h.y() || mining.z != h.z()) {
            if (delay > 0) {
                return;
            }
            mining = new Mining(t.whale, h.x(), h.y(), h.z(), 0f, 0);
            if (mc.player.getAbilities().instabuild) {
                finish(mc);
                delay = 5;
                return;
            }
        }
        progress(mc, s);
    }

    private static void progress(Minecraft mc, BlockState s) {
        Mining m = mining;
        LocalPlayer p = mc.player;
        float step = s.getDestroyProgress(p, m.whale.deck.view(), new BlockPos(m.x, m.y, m.z));
        float now = m.progress + step;
        mining = new Mining(m.whale, m.x, m.y, m.z, now, Math.min(9, (int) (now * 10)));
        p.swing(InteractionHand.MAIN_HAND);
        Vec3 c = m.whale.deck.cellCentre(m.whale.frame(), m.x, m.y, m.z);
        if (p.tickCount % 4 == 0) {
            var sound = s.getSoundType();
            mc.level.playLocalSound(c.x, c.y, c.z, sound.getHitSound(), SoundSource.BLOCKS, (sound.getVolume() + 1) / 8f, sound.getPitch() * 0.5f, false);
        }
        mc.level.addParticle(new BlockParticleOption(ParticleTypes.BLOCK, s), c.x + (p.getRandom().nextDouble() - 0.5), c.y + 0.5,
                c.z + (p.getRandom().nextDouble() - 0.5), 0, 0, 0);
        if (now >= 1f) {
            finish(mc);
            delay = 5;
        }
    }

    private static void finish(Minecraft mc) {
        Mining m = mining;
        mining = null;
        if (m != null) {
            ClientPlayNetworking.send(new WhalePayloads.DeckBreak(m.whale.getId(), m.x, m.y, m.z));
        }
    }

    // ------------------------------------------------------------------------------------------ using

    /**
     * Minecraft.startUseItem on a deck cell: placing a block, binding a horn, or using a deck block (a chest, a
     * cannon...) goes to the server; anything else (eating, blowing a horn) is left to vanilla.
     */
    public static boolean use(Minecraft mc) {
        Target t = target;
        LocalPlayer p = mc.player;
        if (t == null || p == null) {
            return false;
        }
        WhaleDeck.Hit h = t.hit;
        BlockState s = h.plate() ? null : t.whale.deck.get(h.x(), h.y(), h.z());
        boolean sneak = p.isSecondaryUseActive();
        for (InteractionHand hand : InteractionHand.values()) {
            ItemStack held = p.getItemInHand(hand);
            boolean usable = s != null && interactive(s) && (!sneak || p.getMainHandItem().isEmpty() && p.getOffhandItem().isEmpty()
                    || WhaleDeck.kind(s) == 2);
            boolean place = held.getItem() instanceof BlockItem && !held.is(OceanItems.NAUTILUS_HORN) || held.is(OceanItems.NAUTILUS_HORN) && sneak;
            boolean bind = held.is(OceanItems.NAUTILUS_HORN) && !sneak;
            if (hand == InteractionHand.MAIN_HAND && usable || place || bind) {
                ClientPlayNetworking.send(new WhalePayloads.DeckUse(t.whale.getId(), h.x(), h.y(), h.z(), h.face().get3DDataValue(),
                        (float) h.local().x, (float) h.local().y, (float) h.local().z, hand == InteractionHand.OFF_HAND));
                p.swing(hand);
                return true;
            }
        }
        return false;
    }

    /** Deck blocks that do something when used. */
    static boolean interactive(BlockState s) {
        return s.getBlock() instanceof ChestBlock || s.getBlock() instanceof BarrelBlock || s.is(OceanBlocks.CANNON)
                || s.getBlock() instanceof CraftingTableBlock || s.getBlock() instanceof FenceGateBlock
                || s.is(net.minecraft.tags.BlockTags.WOODEN_TRAPDOORS);
    }

    // ------------------------------------------------------------------------------------------ the outline

    static void outline(WorldRenderContext ctx) {
        Target t = target;
        if (t == null || ctx.consumers() == null || t.hit.plate()) {
            return;
        }
        BlockState s = t.whale.deck.get(t.hit.x(), t.hit.y(), t.hit.z());
        if (s == null) {
            return;
        }
        float partial = ctx.tickCounter().getGameTimeDeltaPartialTick(false);
        WhaleFrame f = t.whale.frame(partial);
        Camera cam = ctx.camera();
        PoseStack pose = ctx.matrixStack();
        pose.pushPose();
        pose.translate(f.x() - cam.getPosition().x, f.y() - cam.getPosition().y, f.z() - cam.getPosition().z);
        pose.mulPose(Axis.YP.rotationDegrees(-f.yawDeg()));
        if (f.pitchDeg() != 0) {
            pose.translate(0, f.pivotY(), f.pivotZ());
            pose.mulPose(Axis.XP.rotationDegrees(f.pitchDeg()));
            pose.translate(0, -f.pivotY(), -f.pivotZ());
        }
        pose.translate(t.whale.deck.x0 + t.hit.x(), t.whale.deck.y0 + t.hit.y(), t.whale.deck.z0 + t.hit.z());
        VertexConsumer vc = ctx.consumers().getBuffer(RenderType.lines());
        VoxelShape shape = s.getShape(t.whale.deck.view(), new BlockPos(t.hit.x(), t.hit.y(), t.hit.z()));
        List<AABB> boxes = shape.isEmpty() ? List.of(new AABB(0, 0, 0, 1, 1, 1)) : shape.toAabbs();
        for (AABB b : boxes) {
            LevelRenderer.renderLineBox(pose, vc, b.inflate(0.002), 0f, 0f, 0f, 0.4f);
        }
        pose.popPose();
    }

    // ------------------------------------------------------------------------------------------ carrying the local player

    /** End of each client tick: the whale under the local player moved (and maybe turned); move them with it. */
    static void carry(Minecraft mc) {
        LocalPlayer p = mc.player;
        if (p == null || mc.level == null || WhalePart.LIVE.isEmpty() || p.isPassenger() || p.isSpectator() || p.getAbilities().flying) {
            return;
        }
        for (Whale w : WhalePart.LIVE) {
            if (w.level() != mc.level || w.isRemoved() || w.distanceToSqr(p) > 40 * 40) {
                continue;
            }
            WhaleFrame before = w.prevFrame(), now = w.frame();
            if (before.x() == now.x() && before.y() == now.y() && before.z() == now.z() && before.yawDeg() == now.yawDeg()
                    && before.pitchDeg() == now.pitchDeg()) {
                continue;
            }
            if (w.standsOn(p, now) || w.standsOn(p, before)) {
                Whale.carry(List.of(p), before, now);
                return;
            }
        }
    }
}
