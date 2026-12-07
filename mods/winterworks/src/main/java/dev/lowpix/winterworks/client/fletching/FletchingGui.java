package dev.lowpix.winterworks.client.fletching;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.fletching.FletchingTableMenu;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.resources.ResourceLocation;

/**
 * THE REGION MAP of the Fletching Table screen. It follows the sheet textures/gui/fletching_table.png (256 x 256),
 * drawn by examples/src/winterworks_fletching_gui.py, whose top docstring is the same map. "at" is where the screen
 * draws a sprite, relative to the GUI's top-left; sprites are (u, v, w, h) on the sheet.
 */
final class FletchingGui {
    static final ResourceLocation TEXTURE = Winterworks.id("textures/gui/fletching_table.png");
    static final int W = 176, H = 190;

    record Rect(int x, int y, int w, int h) {
        boolean contains(double mx, double my) {
            return mx >= x && my >= y && mx < x + w && my < y + h;
        }

        int cx() {
            return x + w / 2;
        }

        int cy() {
            return y + h / 2;
        }
    }

    record Sprite(int u, int v, int w, int h) {}

    // ---- where things are on screen
    static final int TITLE_X = 8, TITLE_Y = 6, INV_LABEL_X = 8, INV_LABEL_Y = 96;
    static final int LABEL_COLOR = 0x4A3A2C;
    static final Rect FEATHER_POCKET = pocket(FletchingTableMenu.FEATHER_X, FletchingTableMenu.FEATHER_Y);
    static final Rect HEAD_POCKET = pocket(FletchingTableMenu.HEAD_X, FletchingTableMenu.HEAD_Y);
    static final Rect COAT_POCKET = pocket(FletchingTableMenu.COAT_X, FletchingTableMenu.COAT_Y);
    static final Rect OUTPUT = new Rect(112, 61, 26, 26);
    static final Rect QUILLS = new Rect(11, 39, 18, 5);
    static final int PIP_X = 12, PIP_Y = 40, PIP_STEP = 6, MAX_PIPS = 3;
    static final Rect BUTTON = new Rect(10, 67, 20, 20);
    static final Rect RACK = new Rect(32, 25, 108, 25);
    static final Rect CARD = new Rect(34, 59, 74, 31);
    static final int CARD_ICON_X = 37, CARD_ICON_Y = 63, STAT_X = 58, STAT_Y = 62, STAT_STEP = 9;
    static final int SHAFT_X = 38, SHAFT_Y = 34, VANES_X = 41, VANES_Y = 29, HEAD_X = 114, HEAD_Y = 29;
    /** The middle of the arrow on the rack, where the finished arrow lifts off. */
    static final int ARROW_CX = 86, ARROW_CY = 37;
    static final Rect VIAL = new Rect(148, 15, 16, 52);
    static final int GLASS_X = 148, GLASS_Y = 17, LIQUID_X = 151, LIQUID_BOTTOM = 58, LIQUID_W = 10;
    static final int NOZZLE_X = 124, NOZZLE_Y = 27, DRIP_LAND_Y = 32;
    /** The siphon's inside, from the vial to the nozzle (the screen fills it with the potion's colour). */
    static final int[][] TUBE = tube();

    // ---- the sheet
    static final Sprite PANEL = new Sprite(0, 0, W, H);
    static final Sprite SHAFT = new Sprite(0, 190, 82, 7);
    static final Sprite SHAFT_GILDED = new Sprite(82, 190, 82, 7);
    static final int HEAD_U = 0, COAT_U = 88, HEAD_V = 197, HEAD_W = 22, HEAD_H = 17;
    static final int VANE_U = 0, VANE_V = 214, VANE_W = 30, VANE_H = 17;
    static final Sprite VIAL_GLASS = new Sprite(176, 0, 16, 50);
    static final Sprite VIAL_LIQUID = new Sprite(192, 0, 10, 34);
    static final int BUTTON_U = 228, BUTTON_V = 0;
    static final int B_NORMAL = 0, B_HOVER = 1, B_RUNNING = 2, B_STOP = 3, B_DISABLED = 4;
    static final int GHOST_U = 176, GHOST_V = 100;
    static final int G_FEATHER = 0, G_HEAD = 1, G_POTION = 2;
    static final int STAT_U = 176, STAT_V = 120;
    static final int S_DAMAGE = 0, S_SPEED = 1, S_DRAW = 2, S_TRAIT = 3, S_COUNT = 4;
    static final Sprite PIP = new Sprite(176, 130, 5, 4);
    static final Sprite DROP = new Sprite(182, 130, 3, 4);
    static final Sprite SPLASH = new Sprite(186, 130, 5, 2);
    static final int SPARKLE_U = 192, SPARKLE_V = 130;

    // ---- colours
    static final int INK = 0x4A3424, INK_SOFT = 0x7D5C40, INK_BAD = 0xA3342A, PULSE = 0xE0452A;

    private FletchingGui() {}

    private static Rect pocket(int itemX, int itemY) {
        return new Rect(itemX - 1, itemY - 1, 18, 18);
    }

    private static int[][] tube() {
        java.util.List<int[]> out = new java.util.ArrayList<>();
        for (int x = 147; x >= 142; x--) {
            out.add(new int[]{x, 50});
        }
        for (int y = 50; y >= 20; y--) {
            out.add(new int[]{141, y});
        }
        for (int x = 140; x >= 125; x--) {
            out.add(new int[]{x, 20});
        }
        for (int y = 21; y <= 24; y++) {
            out.add(new int[]{125, y});
        }
        return out.toArray(new int[0][]);
    }

    static Sprite head(int i) {
        return new Sprite(HEAD_U + HEAD_W * i, HEAD_V, HEAD_W, HEAD_H);
    }

    static Sprite coat(int i) {
        return new Sprite(COAT_U + HEAD_W * i, HEAD_V, HEAD_W, HEAD_H);
    }

    static Sprite vanes(int i) {
        return new Sprite(VANE_U + VANE_W * i, VANE_V, VANE_W, VANE_H);
    }

    static Sprite button(int state) {
        return new Sprite(BUTTON_U, BUTTON_V + 20 * state, 20, 20);
    }

    static Sprite ghost(int i) {
        return new Sprite(GHOST_U + 16 * i, GHOST_V, 16, 16);
    }

    static Sprite stat(int i) {
        return new Sprite(STAT_U + 8 * i, STAT_V, 8, 8);
    }

    static Sprite sparkle(int frame) {
        return new Sprite(SPARKLE_U + 5 * (frame & 1), SPARKLE_V, 5, 5);
    }

    static void blit(GuiGraphics g, int x, int y, Sprite s) {
        g.blit(TEXTURE, x, y, s.u(), s.v(), s.w(), s.h());
    }

    /** Part of a sprite: (du, dv) into it, w x h. */
    static void blit(GuiGraphics g, int x, int y, Sprite s, int du, int dv, int w, int h) {
        if (w > 0 && h > 0) {
            g.blit(TEXTURE, x, y, s.u() + du, s.v() + dv, w, h);
        }
    }
}
