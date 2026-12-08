package dev.lowpix.winterworks.client.weapons;

/**
 * Client side of the weapons (docs/ROUND_2.md section 2): every Winterworks weapon is a 3D lowpix model in the hands,
 * on the ground, in item frames and in slots (WeaponIcons#gui, a three-quarter view filling the slot). The weapons keep their
 * renderers in their own areas (client.dagger.FangDaggerRenderer, client.nether.WitheredJavelinRenderer,
 * client.endgear.MonolithWandRenderer and MonolithBulwarkRenderer, client.render.LauncherItemRenderer); this registers
 * the icons and the dev-only screenshot harness (WeaponShots).
 */
public final class WeaponsClient {
    private WeaponsClient() {}

    public static void init() {
        WeaponIcons.init();
        WeaponShots.init();
    }
}
