package dev.lowpix.winterworks.client.nether;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.dagger.FangDaggerItem;
import dev.lowpix.winterworks.nether.Javelin;
import dev.lowpix.winterworks.nether.JavelinPayloads;
import dev.lowpix.winterworks.nether.JavelinPose;
import dev.lowpix.winterworks.nether.SoulHeat;
import dev.lowpix.winterworks.nether.ThrownJavelin;
import dev.lowpix.winterworks.nether.WitheredJavelinItem;
import dev.lowpix.winterworks.registry.WWEntities;
import dev.lowpix.winterworks.registry.WWItems;
import dev.lowpix.winterworks.registry.WWSounds;
import java.util.List;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.item.ItemProperties;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;

/**
 * Client side of the Withered Javelin (docs/FIXES_0_4.md "The Withered Javelin"): its item and flight renderers, the
 * Soul Heat pips on the HUD, the inputs vanilla has no packet for (sneak-use with an empty hand recalls, sneak-jump
 * vaults: JavelinPayloads), the local player's pull during a plunge and a vault (player movement is the client's),
 * and the poses: third person (mixin.client.JavelinPoseMixin: the jab, the throw's follow-through, the plunge, the
 * recall's outstretched arm, the catch, the vault) and the empty hand in first person (mixin.client.JavelinHandMixin).
 * The poses read the synced Javelin.POSE attachment, so everyone sees them.
 */
public final class JavelinClient {
    private static int recallCooldown, vaultTarget = -1, vaultTicks, chargeTicks;
    private static boolean wasOnGround = true;
    private static long caughtAt = Long.MIN_VALUE;
    private static int lastPoseKind;

    private JavelinClient() {}

    public static void init() {
        BuiltinItemRendererRegistry.INSTANCE.register(WWItems.WITHERED_JAVELIN, new WitheredJavelinRenderer());
        EntityRendererRegistry.register(WWEntities.THROWN_JAVELIN, ThrownJavelinRenderer::new);
        ItemProperties.register(WWItems.WITHERED_JAVELIN, Winterworks.id("throwing"),
                (stack, level, entity, seed) -> entity != null && entity.isUsingItem() && entity.getUseItem() == stack ? 1f : 0f);
        HudRenderCallback.EVENT.register(JavelinClient::hud);
        ClientTickEvents.END_CLIENT_TICK.register(JavelinClient::tick);
    }

    // ------------------------------------------------------------------------------------------------ inputs

    /** Sneak-use with an empty main hand and a javelin of yours out there: recall it (and nothing else happens). */
    public static boolean tryRecall(LocalPlayer p) {
        if (!p.isShiftKeyDown() || !p.getMainHandItem().isEmpty() || recallCooldown > 0
                || !ClientPlayNetworking.canSend(JavelinPayloads.Recall.TYPE)) {
            return false;
        }
        List<ThrownJavelin> mine = p.clientLevel.getEntitiesOfClass(ThrownJavelin.class, p.getBoundingBox().inflate(ThrownJavelin.RECALL_RANGE),
                j -> j.isThrownBy(p) && !j.recalling());
        if (mine.isEmpty()) {
            return false;
        }
        ClientPlayNetworking.send(new JavelinPayloads.Recall());
        p.swing(InteractionHand.MAIN_HAND);
        recallCooldown = 10;
        return true;
    }

    private static void tick(Minecraft mc) {
        LocalPlayer p = mc.player;
        if (p == null || mc.level == null) {
            vaultTarget = -1;
            return;
        }
        if (recallCooldown > 0) {
            recallCooldown--;
        }
        // a full charge rings once
        boolean charging = p.isUsingItem() && p.getUseItem().is(WWItems.WITHERED_JAVELIN);
        chargeTicks = charging ? chargeTicks + 1 : 0;
        if (charging && p.getTicksUsingItem() == WitheredJavelinItem.FULL_CHARGE) {
            mc.level.playLocalSound(p.getX(), p.getY(), p.getZ(), WWSounds.JAVELIN_CHARGE, SoundSource.PLAYERS, 0.7f,
                    1f + 0.1f * Javelin.heat(p.getUseItem(), mc.level), false);
        }
        JavelinPose pose = p.getAttached(Javelin.POSE);
        int kind = pose == null ? 0 : pose.kind();
        if (kind == JavelinPose.CATCH && lastPoseKind != JavelinPose.CATCH) {
            caughtAt = mc.level.getGameTime();
        }
        lastPoseKind = kind;
        // the plunge: dragged down after the javelin
        if (kind == JavelinPose.PLUNGE && !p.onGround() && !p.getAbilities().flying) {
            Vec3 m = p.getDeltaMovement();
            p.setDeltaMovement(m.x * 0.6, Math.max(-2.8, Math.min(m.y, -0.4) - 0.16), m.z * 0.6);
        }
        // the vault: sneak-jump toward a stuck javelin with Vault
        boolean jumped = wasOnGround && !p.onGround() && p.getDeltaMovement().y > 0.2 && p.input != null && p.input.jumping;
        if (jumped && p.isShiftKeyDown() && vaultTarget < 0 && !FangDaggerItem.dualWielding(p)
                && ClientPlayNetworking.canSend(JavelinPayloads.Vault.TYPE)) {
            ThrownJavelin target = vaultTarget(p);
            if (target != null) {
                vaultTarget = target.getId();
                vaultTicks = 0;
                ClientPlayNetworking.send(new JavelinPayloads.Vault(target.getId()));
                mc.level.playLocalSound(p.getX(), p.getY(), p.getZ(), WWSounds.JAVELIN_VAULT, SoundSource.PLAYERS, 1f, 1.1f, false);
            }
        }
        if (vaultTarget >= 0) {
            tickVault(mc, p);
        }
        wasOnGround = p.onGround();
    }

    /** Your nearest stuck javelin with Vault within its reach, if any. */
    private static ThrownJavelin vaultTarget(LocalPlayer p) {
        ThrownJavelin best = null;
        double bestD = Double.MAX_VALUE;
        for (ThrownJavelin j : p.clientLevel.getEntitiesOfClass(ThrownJavelin.class, p.getBoundingBox().inflate(Javelin.VAULT_RANGE[2]),
                j -> j.isThrownBy(p) && j.stuck())) {
            int v = Math.min(2, Javelin.level(p.level(), Javelin.VAULT, j.syncedStack()));
            double d = p.distanceTo(j);
            if (v > 0 && d <= Javelin.VAULT_RANGE[v] && d < bestD) {
                best = j;
                bestD = d;
            }
        }
        return best;
    }

    private static void tickVault(Minecraft mc, LocalPlayer p) {
        if (!(mc.level.getEntity(vaultTarget) instanceof ThrownJavelin j) || ++vaultTicks > 40) {
            vaultTarget = -1;
            return;
        }
        int v = Math.max(1, Math.min(2, Javelin.level(p.level(), Javelin.VAULT, j.syncedStack())));
        Vec3 to = j.position().add(0, 0.6, 0).subtract(p.position());
        double d = to.length();
        if (d < 1.6) {
            p.setDeltaMovement(p.getDeltaMovement().scale(0.3));
            vaultTarget = -1;
            return;
        }
        double speed = Math.min(Javelin.VAULT_SPEED[v], 0.35 + d * 0.3);
        p.setDeltaMovement(to.scale(speed / d).add(0, 0.04, 0));
        if (vaultTicks % 2 == 0) {
            mc.level.addParticle(ParticleTypes.SOUL_FIRE_FLAME, p.getX(), p.getY() + 0.4, p.getZ(), 0, 0.01, 0);
        }
    }

    /** 0 right at a catch, rising to 1 over 7 ticks (the catch's spin in the hand). */
    public static float caughtProgress(float partial) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) {
            return 1f;
        }
        float age = mc.level.getGameTime() - caughtAt + partial;
        return Mth.clamp(age / 7f, 0f, 1f);
    }

    // ------------------------------------------------------------------------------------------------ the HUD pips

    /**
     * Soul Heat pips under the crosshair while the javelin is in hand and hot (or charging): three small diamonds,
     * lit soul-fire teal per stack, pulsing white-hot when a full charge is ready to spend them, blinking in the window's
     * last second. Drawn pixel by pixel (no black: the empty ones are dark netherite).
     */
    private static void hud(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer p = mc.player;
        if (p == null || mc.level == null || mc.options.hideGui || p.isSpectator()) {
            return;
        }
        ItemStack stack = p.getMainHandItem().is(WWItems.WITHERED_JAVELIN) ? p.getMainHandItem()
                : p.getOffhandItem().is(WWItems.WITHERED_JAVELIN) ? p.getOffhandItem() : ItemStack.EMPTY;
        if (stack.isEmpty()) {
            return;
        }
        long now = mc.level.getGameTime();
        int heat = Javelin.heat(stack, mc.level);
        boolean charging = p.isUsingItem() && p.getUseItem() == stack;
        boolean full = charging && p.getTicksUsingItem() >= WitheredJavelinItem.FULL_CHARGE;
        if (heat == 0 && !charging) {
            return;
        }
        SoulHeat h = stack.get(Javelin.SOUL_HEAT);
        long left = h == null ? 0 : h.until() - now;
        float t = now + delta.getGameTimeDeltaPartialTick(false);
        boolean blink = heat > 0 && left < 20 && ((int) (t / 2)) % 2 == 0;
        int x0 = g.guiWidth() / 2 - 8, y0 = g.guiHeight() / 2 + 18;
        for (int i = 0; i < Javelin.MAX_HEAT; i++) {
            boolean lit = i < heat && !blink;
            int core, fill, edge;
            if (lit) {
                float pulse = full ? 0.5f + 0.5f * Mth.sin(t * 0.8f) : 0f;
                core = mix(0xFF7AF2EA, 0xFFF2FFFB, 0.4f + 0.6f * pulse);
                fill = mix(0xFF2FB3BE, 0xFF7AF2EA, pulse);
                edge = 0xFF1D6A74;
            } else {
                core = 0xB0443A3F;
                fill = 0xB03E3238;
                edge = 0xB02B2228;
            }
            diamond(g, x0 + i * 6, y0, edge, fill, core);
        }
    }

    /** A 5 x 5 diamond: a 1 px rim, a fill, a 1 px core. */
    private static void diamond(GuiGraphics g, int x, int y, int edge, int fill, int core) {
        g.fill(x + 2, y, x + 3, y + 1, edge);
        g.fill(x + 1, y + 1, x + 4, y + 2, edge);
        g.fill(x, y + 2, x + 5, y + 3, edge);
        g.fill(x + 1, y + 3, x + 4, y + 4, edge);
        g.fill(x + 2, y + 4, x + 3, y + 5, edge);
        g.fill(x + 2, y + 1, x + 3, y + 2, fill);
        g.fill(x + 1, y + 2, x + 4, y + 3, fill);
        g.fill(x + 2, y + 3, x + 3, y + 4, fill);
        g.fill(x + 2, y + 2, x + 3, y + 3, core);
    }

    private static int mix(int a, int b, float k) {
        int out = 0;
        for (int s = 0; s <= 24; s += 8) {
            int ca = a >>> s & 0xFF, cb = b >>> s & 0xFF;
            out |= Math.round(ca + (cb - ca) * k) << s;
        }
        return out;
    }

    // ------------------------------------------------------------------------------------------------ poses

    private static float partial() {
        return Minecraft.getInstance().getTimer().getGameTimeDeltaPartialTick(false);
    }

    private static float ease(float t) {
        t = Mth.clamp(t, 0f, 1f);
        return t * t * (3f - 2f * t);
    }

    /**
     * Third person (HumanoidModel#setupAnim, at its end): the jab (the arm drives straight out, the body turns into it),
     * the throw's follow-through, the plunge (the throwing arm reaching down after the javelin, the other flung up), the
     * recall (the arm held out at the javelin, trembling with the pull), the catch (the arm snapped back) and the vault
     * (both arms reaching ahead).
     */
    public static void pose(HumanoidModel<?> model, LivingEntity entity, float age) {
        if (!(entity instanceof Player p)) {
            return;
        }
        boolean right = p.getMainArm() == HumanoidArm.RIGHT;
        ModelPart arm = right ? model.rightArm : model.leftArm, other = right ? model.leftArm : model.rightArm;
        float s = right ? 1f : -1f;
        if (model.attackTime > 0f && p.getMainHandItem().is(WWItems.WITHERED_JAVELIN) && !p.isUsingItem()) {
            float k = Mth.sin(model.attackTime * Mth.PI);
            arm.xRot = -Mth.HALF_PI + model.head.xRot * 0.6f - 0.1f * k;
            arm.yRot = model.head.yRot * 0.5f - s * 0.08f;
            arm.zRot = 0f;
            arm.z = -2.5f * k;
            model.body.yRot = -s * 0.3f * k;
            other.xRot = -0.4f * k;
            return;
        }
        JavelinPose jp = p.getAttached(Javelin.POSE);
        if (jp == null) {
            return;
        }
        float since = p.level().getGameTime() + partial() - jp.since();
        switch (jp.kind()) {
            case JavelinPose.THROW -> {
                if (since < 8f) {
                    float t = ease(since / 8f);
                    arm.xRot = Mth.lerp(t, -2.9f, -0.55f);
                    arm.yRot = 0f;
                    arm.zRot = s * 0.12f * (1f - t);
                    model.body.yRot = -s * Mth.lerp(t, -0.35f, 0.25f);
                    other.xRot = Mth.lerp(t, 0.4f, -0.2f);
                }
            }
            case JavelinPose.PLUNGE -> {
                arm.xRot = -0.25f + 0.05f * Mth.sin(age * 0.9f);
                arm.zRot = s * 0.18f;
                other.xRot = -2.85f + 0.08f * Mth.sin(age * 0.7f);
                other.zRot = -s * 0.45f;
                model.rightLeg.xRot = -0.25f;
                model.leftLeg.xRot = 0.2f;
            }
            case JavelinPose.RECALL -> {
                arm.xRot = -Mth.HALF_PI + model.head.xRot + 0.04f * Mth.sin(age * 2.3f);
                arm.yRot = model.head.yRot;
                arm.zRot = s * 0.03f * Mth.sin(age * 3.1f);
                other.xRot = 0.25f;
                model.body.yRot = -s * 0.15f;
            }
            case JavelinPose.CATCH -> {
                if (since < 8f) {
                    float t = ease(since / 8f);
                    arm.xRot = Mth.lerp(t, -1.7f, arm.xRot);
                    arm.z = Mth.lerp(t, 1.5f, arm.z);
                }
            }
            case JavelinPose.VAULT -> {
                if (since < 30f) {
                    arm.xRot = -2.3f + model.head.xRot * 0.3f;
                    other.xRot = -2.1f + model.head.xRot * 0.3f;
                    model.rightLeg.xRot = 0.35f;
                    model.leftLeg.xRot = 0.15f;
                }
            }
            default -> { }
        }
    }

    /**
     * First person, the empty hand (ItemInHandRenderer#renderPlayerArm): reaching after the plunging javelin, held out
     * trembling while it is recalled, thrown forward on a vault.
     */
    public static void firstPersonArm(PoseStack pose, HumanoidArm side) {
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer p = mc.player;
        if (p == null || mc.level == null || side != p.getMainArm()) {
            return;
        }
        JavelinPose jp = p.getAttached(Javelin.POSE);
        if (jp == null) {
            return;
        }
        float partial = partial();
        float age = p.tickCount + partial;
        float since = mc.level.getGameTime() + partial - jp.since();
        float s = side == HumanoidArm.RIGHT ? 1f : -1f;
        switch (jp.kind()) {
            case JavelinPose.RECALL -> {   // held out at the javelin, fingers open, shaking with the pull
                float in = ease(since / 4f);
                pose.translate(-s * 0.18f * in, 0.22f * in + 0.012f * Mth.sin(age * 2.7f), -0.25f * in);
                pose.mulPose(Axis.XP.rotationDegrees(-25f * in));
                pose.mulPose(Axis.ZP.rotationDegrees(s * 2f * Mth.sin(age * 3.3f)));
            }
            case JavelinPose.PLUNGE -> {   // reaching down after it (the view looks down: the hand pushes in)
                float in = ease(since / 3f);
                pose.translate(-s * 0.12f * in, 0.15f * in, -0.35f * in);
                pose.mulPose(Axis.XP.rotationDegrees(-15f * in));
            }
            case JavelinPose.VAULT -> {
                if (since < 20f) {
                    float in = ease(since / 3f) * (1f - ease((since - 14f) / 6f));
                    pose.translate(-s * 0.1f * in, 0.25f * in, -0.3f * in);
                    pose.mulPose(Axis.XP.rotationDegrees(-30f * in));
                }
            }
            default -> { }
        }
    }
}
