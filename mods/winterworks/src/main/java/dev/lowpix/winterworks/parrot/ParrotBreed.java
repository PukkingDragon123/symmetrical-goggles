package dev.lowpix.winterworks.parrot;

import dev.lowpix.winterworks.Winterworks;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.animal.Parrot;
import org.jetbrains.annotations.Nullable;

/**
 * Every parrot colour: vanilla's five, then the rare breeds (docs/feathers/PARROTS.md). A rare parrot keeps vanilla's
 * variant set to the nearest vanilla colour (`base`) and its breed in our own synced field (mixin.parrot.ParrotMixin), so
 * vanilla code that only knows its five variants still sees a sensible parrot. `feather` is the colour of the feathers
 * it drops (the `minecraft:dyed_color` of winterworks:parrot_feather); golden parrots drop golden feathers instead.
 */
public enum ParrotBreed {
    RED_BLUE("red_blue", Parrot.Variant.RED_BLUE, 0xE8221C, false),
    BLUE("blue", Parrot.Variant.BLUE, 0x1F3FD6, false),
    GREEN("green", Parrot.Variant.GREEN, 0x86C514, false),
    YELLOW_BLUE("yellow_blue", Parrot.Variant.YELLOW_BLUE, 0x1FB8F2, false),
    GRAY("gray", Parrot.Variant.GRAY, 0xA3A3A3, false),
    ALBINO("albino", Parrot.Variant.GRAY, 0xF2F0EA, true),
    LUTINO("lutino", Parrot.Variant.YELLOW_BLUE, 0xF7D93A, true),
    HYACINTH("hyacinth", Parrot.Variant.BLUE, 0x2E3BA6, true),
    SCARLET("scarlet", Parrot.Variant.RED_BLUE, 0xC8142E, true),
    GOLDEN("golden", Parrot.Variant.YELLOW_BLUE, 0xF2B428, true);

    /** The rare colours a mutation (or a jungle spawn) can give; golden has its own odds. */
    public static final ParrotBreed[] RARE_COLOURS = {ALBINO, LUTINO, HYACINTH, SCARLET};

    public final String id;
    public final Parrot.Variant base;
    public final int feather;
    public final boolean rare;
    @Nullable
    private final ResourceLocation texture;

    ParrotBreed(String id, Parrot.Variant base, int feather, boolean rare) {
        this.id = id;
        this.base = base;
        this.feather = feather;
        this.rare = rare;
        this.texture = rare ? Winterworks.id("textures/entity/parrot/parrot_" + id + ".png") : null;
    }

    /** Our texture, or null for vanilla's own colours (vanilla's renderer picks those). */
    @Nullable
    public ResourceLocation texture() {
        return texture;
    }

    public String translationKey() {
        return "parrot.winterworks.breed." + id;
    }

    /** Stored as a byte: 0 is "no rare breed" (vanilla's variant decides), 1.. are the rare breeds. */
    public int rareIndex() {
        return rare ? ordinal() - ALBINO.ordinal() + 1 : 0;
    }

    @Nullable
    public static ParrotBreed fromRareIndex(int i) {
        int o = ALBINO.ordinal() + i - 1;
        return i <= 0 || o >= values().length ? null : values()[o];
    }

    public static ParrotBreed ofVanilla(Parrot.Variant v) {
        return values()[v.getId()];
    }

    public static ParrotBreed byId(String id) {
        for (ParrotBreed b : values()) {
            if (b.id.equals(id)) {
                return b;
            }
        }
        return RED_BLUE;
    }

    /** The breed whose feathers have exactly this colour, or null (feathers dyed some other way). */
    @Nullable
    public static ParrotBreed byFeather(int rgb) {
        for (ParrotBreed b : values()) {
            if (b.feather == (rgb & 0xFFFFFF)) {
                return b;
            }
        }
        return null;
    }

    public static ParrotBreed randomRareColour(RandomSource r) {
        return RARE_COLOURS[r.nextInt(RARE_COLOURS.length)];
    }
}
