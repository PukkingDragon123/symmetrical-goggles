package dev.lowpix.winterworks.parrot;

/**
 * The parrot feather icon's four tinted tones from its `dyed_color` (examples/src/winterworks_parrot_art.py `ramp`,
 * number for number): warm lights, cool shadows, and an edge that never goes near-black (docs/ICON_STYLE.md). The item
 * model stacks white masks of each tone (layer0 mid, layer1 shade, layer2 light, layer3 rim) and the ivory quill.
 */
public final class ParrotFeatherColors {
    /** Tint indexes of the feather model's layers. */
    public static final int MID = 0, SHADE = 1, LIGHT = 2, RIM = 3;
    static final double RIM_LUMA = 50;

    private ParrotFeatherColors() {}

    /** The ARGB colour of tint layer `tint` for a feather dyed `rgb` (-1, no tint, for the quill). */
    public static int tint(int rgb, int tint) {
        double r = ((rgb >> 16) & 255) / 255.0, g = ((rgb >> 8) & 255) / 255.0, b = (rgb & 255) / 255.0;
        double max = Math.max(r, Math.max(g, b)), min = Math.min(r, Math.min(g, b));
        double h = 0, s = 0, v = max;
        if (max != min) {
            s = (max - min) / max;
            double rc = (max - r) / (max - min), gc = (max - g) / (max - min), bc = (max - b) / (max - min);
            h = r == max ? bc - gc : g == max ? 2.0 + rc - bc : 4.0 + gc - rc;
            h = frac(h / 6.0);
        }
        double warm = 1 / 6.0, cool = 0.70;
        boolean pale = s < 0.15;
        return switch (tint) {
            case MID -> mk(h, s, v, 0);
            case SHADE -> pale ? mk(cool, 0.10, v * 0.80, 0) : mk(shiftHue(h, cool, 0.035), s * 1.08 + 0.05, v * 0.76, RIM_LUMA + 22);
            case LIGHT -> pale ? mk(warm, s * 0.6 + 0.04, v + (1 - v) * 0.7 + 0.04, 0)
                    : mk(shiftHue(h, warm, 0.045), s * 0.72, v + (1 - v) * 0.55 + 0.06, 0);
            case RIM -> pale ? mk(cool, 0.20, Math.max(0.30, v * 0.52), RIM_LUMA)
                    : mk(shiftHue(h, cool, 0.07), s * 1.1 + 0.08, Math.max(0.28, v * 0.50), RIM_LUMA);
            default -> -1;
        };
    }

    private static double frac(double x) {
        return x - Math.floor(x);
    }

    private static double shiftHue(double h, double target, double amount) {
        double d = frac(target - h + 0.5) - 0.5;
        return frac(h + Math.max(-amount, Math.min(amount, d)));
    }

    private static double clamp(double x) {
        return Math.max(0.0, Math.min(1.0, x));
    }

    private static int mk(double h, double s, double v, double floor) {
        s = clamp(s);
        v = clamp(v);
        while (true) {
            int[] c = hsv(frac(h), s, v);
            if (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2] >= floor || (v >= 1.0 && s <= 0.0)) {
                return 0xFF000000 | c[0] << 16 | c[1] << 8 | c[2];
            }
            if (v < 1.0) {
                v = Math.min(1.0, v + 0.02);
            } else {
                s = Math.max(0.0, s - 0.04);
            }
        }
    }

    /** Python's colorsys.hsv_to_rgb, rounded half up to 0..255. */
    private static int[] hsv(double h, double s, double v) {
        double r, g, b;
        if (s == 0.0) {
            r = g = b = v;
        } else {
            int i = (int) (h * 6.0);
            double f = h * 6.0 - i, p = v * (1.0 - s), q = v * (1.0 - s * f), t = v * (1.0 - s * (1.0 - f));
            switch (i % 6) {
                case 0 -> { r = v; g = t; b = p; }
                case 1 -> { r = q; g = v; b = p; }
                case 2 -> { r = p; g = v; b = t; }
                case 3 -> { r = p; g = q; b = v; }
                case 4 -> { r = t; g = p; b = v; }
                default -> { r = v; g = p; b = q; }
            }
        }
        return new int[] {(int) (r * 255 + 0.5), (int) (g * 255 + 0.5), (int) (b * 255 + 0.5)};
    }
}
