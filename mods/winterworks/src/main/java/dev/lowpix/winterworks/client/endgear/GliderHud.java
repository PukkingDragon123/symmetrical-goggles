package dev.lowpix.winterworks.client.endgear;

import dev.lowpix.winterworks.endgear.EndGlider;
import net.minecraft.Util;
import net.minecraft.client.AttackIndicatorStatus;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemStack;

/**
 * The End Glider's heat gauge (docs/ROUND_2.md section 3.3): a small upright thermometer beside the hotbar, on the side
 * away from the off-hand slot, shown while the glider you hold is warm (and while it cools off an overheat). Pixel-drawn
 * fills, no texture: a dark frame, a column that runs from ember red through orange to white-hot as it climbs, a
 * notch at the 40% line an overheated glider must cool to, and a pulsing red frame with an "!" while overheated. The
 * shown level eases toward the synced heat, so the server's 4-tick steps read as a smooth rise.
 */
public final class GliderHud {
    private static float shown, fade;
    private static long last;

    private GliderHud() {}

    public static void render(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer p = mc.player;
        if (p == null || mc.options.hideGui || p.isSpectator()) {
            return;
        }
        ItemStack stack = EndGlider.held(p);
        float heat = stack.isEmpty() ? 0f : EndGlider.heat(stack);
        boolean over = !stack.isEmpty() && EndGlider.overheated(stack);
        long now = Util.getMillis();
        float dt = Mth.clamp((now - last) / 1000f, 0f, 0.25f);   // eased by real time, whatever the frame rate
        last = now;
        shown += (heat - shown) * (1f - (float) Math.exp(-dt * 6f));
        boolean want = !stack.isEmpty() && (heat > 0.01f || over);
        fade = Mth.clamp(fade + (want ? dt * 4f : -dt * 2f), 0f, 1f);
        if (fade <= 0f) {
            shown = heat;
            return;
        }
        int w = g.guiWidth(), h = g.guiHeight();
        boolean leftMain = p.getMainArm() == HumanoidArm.LEFT;
        int x = leftMain ? w / 2 - 91 - 12 : w / 2 + 91 + 6;
        if (!leftMain && mc.options.attackIndicator().get() == AttackIndicatorStatus.HOTBAR) {
            x += 22;
        }
        int bottom = h - 2, top = h - 24, inner = bottom - top - 4;
        int a = (int) (fade * 255f) << 24;
        double t = Util.getMillis() / 1000.0;
        float pulse = over ? 0.5f + 0.5f * (float) Math.sin(t * 9.0) : 0f;
        int frame = over ? lerp(0x401010, 0xFF3020, pulse) : 0x1A1020;
        // frame and glass
        g.fill(x, top, x + 7, bottom, a | frame);
        g.fill(x + 1, top + 1, x + 6, bottom - 1, a | 0x0A0610);
        g.fill(x + 1, bottom - 4, x + 6, bottom - 1, a | 0x2A0C08);   // the bulb at the foot
        // the column
        int fill = Math.round(Mth.clamp(shown, 0f, 1f) * inner);
        for (int i = 0; i < fill; i++) {
            float k = (i + 1) / (float) inner;
            int c = k < 0.4f ? lerp(0x7A1608, 0xD8461A, k / 0.4f) : k < 0.8f ? lerp(0xD8461A, 0xFFA646, (k - 0.4f) / 0.4f)
                    : lerp(0xFFA646, 0xFFF3C8, (k - 0.8f) / 0.2f);
            int y = bottom - 3 - i;
            g.fill(x + 2, y - 1, x + 5, y, a | c);
            g.fill(x + 2, y - 1, x + 3, y, a | lerp(c, 0xFFFFFF, 0.35f));   // a lit left edge
        }
        if (shown > 0.02f) {
            g.fill(x + 2, bottom - 4, x + 5, bottom - 1, a | lerp(0xD8461A, 0xFFD27A, shown));
        }
        // the 40% line an overheated glider must cool to
        int notch = bottom - 3 - Math.round(EndGlider.COOLED * inner);
        g.fill(x, notch, x + 2, notch + 1, a | 0x9A8AA8);
        if (over) {
            int c = a | lerp(0xFFD27A, 0xFFFFFF, pulse);
            g.fill(x + 3, top - 7, x + 4, top - 3, c);   // "!"
            g.fill(x + 3, top - 2, x + 4, top - 1, c);
        }
    }

    private static int lerp(int a, int b, float t) {
        t = Mth.clamp(t, 0f, 1f);
        int r = (int) Mth.lerp(t, (a >> 16) & 255, (b >> 16) & 255);
        int gg = (int) Mth.lerp(t, (a >> 8) & 255, (b >> 8) & 255);
        int bl = (int) Mth.lerp(t, a & 255, b & 255);
        return (r << 16) | (gg << 8) | bl;
    }
}
