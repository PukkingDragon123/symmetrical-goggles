package dev.lowpix.winterworks.whale;

import net.minecraft.util.RandomSource;

/**
 * The two whales, one gameplay (docs/OCEAN_UPDATE.md section 8): the blue whale ({@code whale} / {@code whale_calf}
 * exports, four colour variants) of the open deep oceans, and the sperm whale ({@code sperm_whale} /
 * {@code sperm_whale_calf}, its own texture only) of the deeper water. Same bones, clips and locators (deck, spout,
 * mouth); each species' body shape and points are read from its own export (WhaleShape).
 */
public enum WhaleSpecies {
    BLUE("blue", "whale", "whale_calf", true),
    SPERM("sperm", "sperm_whale", "sperm_whale_calf", false);

    public final String id, model, calfModel;
    /** Has colour variants (slate, blue, dusk, white); else one texture. */
    public final boolean variants;

    WhaleSpecies(String id, String model, String calfModel, boolean variants) {
        this.id = id;
        this.model = model;
        this.calfModel = calfModel;
        this.variants = variants;
    }

    public static WhaleSpecies byIndex(int i) {
        return i == 1 ? SPERM : BLUE;
    }

    public static WhaleSpecies byId(String id) {
        return SPERM.id.equals(id) ? SPERM : BLUE;
    }

    public WhaleShape shape(boolean calf) {
        return WhaleShape.of(this, calf);
    }

    /**
     * The species for a spawn over water `depth` blocks deep (surface to floor): sperm whales hunt the deep (mostly
     * where it is 50 blocks or more, and in the abyssal trench), blue whales the open ocean above.
     */
    public static WhaleSpecies forDepth(double depth, boolean trench, RandomSource r) {
        if (trench || depth >= 50) {
            return r.nextFloat() < 0.75f ? SPERM : BLUE;
        }
        return r.nextFloat() < 0.15f ? SPERM : BLUE;
    }
}
