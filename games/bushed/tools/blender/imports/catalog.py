# r12-props: per-model prep options for prep.py (filled from a --probe pass). Keys:
#   faces: triangle budget (game LOD0)   h / L / s: real height (m) / real longest side (m) / plain scale
#   rot: [x, y, z] degrees (Blender, Z up) applied before sizing   drop: regex of object names to remove
#   tex: texture cap (px)   alpha: keep PNG alpha   skip: not shipped (looked at, not used)
CAT = {
    # ---- Poly Haven (metric already)
    'plastic_monobloc_chair_01': {'faces': 1500}, 'modified_thermos': {'faces': 900}, 'plastic_thermos': {'faces': 800},
    'boombox': {'faces': 1800}, 'Ukulele_01': {'faces': 1200}, 'pastic_torch_6v': {'faces': 900}, 'small_plastic_torch': {'faces': 700},
    'portable_searchlight': {'faces': 1200}, 'vintage_binocular': {'faces': 1400}, 'trashbag': {'faces': 900}, 'lifebuoy': {'faces': 1200},
    'metal_detector': {'faces': 1500}, 'Camera_01': {'faces': 1600}, 'portable_cassette_player': {'faces': 1000},
    'hamburger_buns': {'faces': 900}, 'food_apple_01': {'faces': 300}, 'metal_jerrycan_green': {'faces': 1200}, 'plastic_jerrycan': {'faces': 1000},
    'plastic_crate_01': {'faces': 1600}, 'plastic_crate_02': {'faces': 1500}, 'plastic_crate_03': {'faces': 1600}, 'plastic_container': {'faces': 1200},
    'industrial_pastic_container': {'faces': 1200}, 'old_military_crate': {'faces': 1500}, 'cement_bag': {'faces': 844},
    'compost_bags': {'faces': 2400}, 'compost_bag_02': {'faces': 1000}, 'hand_truck': {'faces': 2000}, 'tool_cart': {'faces': 3000},
    'metal_tool_chest': {'faces': 2000}, 'metal_toolbox': {'faces': 1600}, 'bench_vice_01': {'faces': 1500}, 'pipe_wrench': {'faces': 900},
    'adjustable_wrench': {'faces': 700}, 'cross_pein_hammer': {'faces': 600}, 'vintage_hand_drill': {'faces': 1200}, 'trowel_01': {'faces': 600},
    'propane_torch': {'faces': 800}, 'spray_paint_bottles': {'faces': 1000}, 'ladder_sectioned_01': {'faces': 2000}, 'wooden_ladder_02': {'faces': 1800},
    'plastic_broom': {'faces': 1400}, 'steel_frame_shelves_02': {'faces': 2400}, 'planter_box_01': {'faces': 1500}, 'planter_pot_clay': {'faces': 800},
    'garden_gnome': {'faces': 1500}, 'concrete_cat_statue': {'faces': 1200}, 'garden_hose_wall_mounted_01': {'faces': 1800},
    'garden_sprinkler_01': {'faces': 1000}, 'seeding_tray_01': {'faces': 1000}, 'painted_wooden_chair_02': {'faces': 1246},
    'painted_wooden_table': {'faces': 600}, 'painted_wooden_sofa': {'faces': 2400}, 'painted_wooden_stool': {'faces': 676},
    'round_wooden_table_01': {'faces': 1800}, 'metal_stool_01': {'faces': 1200}, 'outdoor_table_chair_set_01': {'faces': 2400},
    'Television_01': {'faces': 1918}, 'vintage_microwave': {'faces': 1600}, 'electric_stove': {'faces': 2000}, 'exterior_aircon_unit': {'faces': 2400},
    'rusted_wheel_rim_01': {'faces': 1400}, 'vintage_electric_kettle': {'faces': 1400}, 'bleach_bottle': {'faces': 700}, 'baseball_bat': {'faces': 600},
    'dirty_football': {'faces': 800}, 'rubber_duck_toy': {'faces': 900}, 'fire_hydrant': {'faces': 2000}, 'concrete_road_barrier': {'faces': 1200},
    'power_box_01': {'faces': 1500}, 'root_cluster_01': {'faces': 3000}, 'pine_roots': {'faces': 2400},
    'wooden_barrels_01': {'skip': True},
    # ---- Sketchfab (sized to the real thing)
    'canoe_green': {'faces': 3000, 'L': 4.9}, 'canoe_red': {'faces': 3000, 'L': 4.6}, 'canoe_paddle': {'skip': True},
    'old_rowboat': {'faces': 3000, 'L': 3.8}, 'boat_oar': {'faces': 204, 'L': 2.1}, 'wooden_kayak': {'faces': 2000, 'L': 4.0},
    'cooler_blue': {'faces': 1500}, 'foam_cooler': {'faces': 1201}, 'cooler_box': {'faces': 1800, 'L': 0.7},
    'old_lantern_green': {'faces': 1400, 'h': 0.36}, 'camp_oil_lantern': {'faces': 1400, 'h': 0.38},
    'gas_camp_stove': {'faces': 1500, 'h': 0.26}, 'military_stove': {'faces': 1500, 'h': 0.32},
    'dome_tent': {'faces': 2400, 'L': 2.1}, 'tent_green': {'faces': 553}, 'camp_chair': {'faces': 2000, 'h': 0.9},
    'wheelbarrow_rusty': {'faces': 2000, 'L': 1.45}, 'wheelbarrow_wood': {'faces': 1492, 'L': 1.6},
    'sawhorse': {'faces': 552}, 'sawhorse_log': {'faces': 2000},
    'firewood_pile': {'faces': 2400}, 'firewood_scan': {'faces': 2400},
}
