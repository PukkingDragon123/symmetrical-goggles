package dev.lowpix.winterworks.client.weapons;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.lowpix.LowpixGeometry;
import dev.lowpix.winterworks.registry.OceanItems;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityModelLayerRegistry;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;

/**
 * Client side of the weapons (docs/ROUND_2.md section 2): every Winterworks weapon is a 3D lowpix model in the hands,
 * on the ground, in item frames and in slots (WeaponIcons#gui, a three-quarter view filling the slot). The older weapons keep their
 * renderers in their own areas (client.dagger.FangDaggerRenderer, client.nether.WitheredJavelinRenderer,
 * client.endgear.MonolithWandRenderer and ObsidianShieldRenderer, client.render.LauncherItemRenderer); this registers
 * the icons, the Lionfish Dart (in hand and in flight: OceanGearClient registers its projectile renderer) and the
 * dev-only screenshot harness (WeaponShots).
 */
public final class WeaponsClient {
    public static final ModelLayerLocation LIONFISH_DART = new ModelLayerLocation(Winterworks.id("lionfish_dart"), "main");

    private WeaponsClient() {}

    public static void init() {
        layer(LIONFISH_DART, "lionfish_dart");
        WeaponIcons.init();
        BuiltinItemRendererRegistry.INSTANCE.register(OceanItems.LIONFISH_DART, new LionfishDartRenderer());
        WeaponShots.init();
    }

    /** A lowpix model layer; a missing export draws nothing instead of crashing (as client.WWLayers does). */
    private static void layer(ModelLayerLocation layer, String name) {
        EntityModelLayerRegistry.registerModelLayer(layer, () -> {
            try {
                return LowpixGeometry.layer(Winterworks.MOD_ID, name);
            } catch (RuntimeException e) {
                Winterworks.LOG.error("model {} is missing: {}", name, e.getMessage());
                return LayerDefinition.create(new MeshDefinition(), 16, 16);
            }
        });
    }
}
