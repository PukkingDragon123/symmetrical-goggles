package dev.lowpix.winterworks.client.icons;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.mixin.client.icons.CreativeScreenAccessor;
import dev.lowpix.winterworks.registry.EndEffects;
import dev.lowpix.winterworks.registry.EndItems;
import dev.lowpix.winterworks.registry.OceanItems;
import dev.lowpix.winterworks.registry.WWItems;
import java.util.ArrayList;
import java.util.List;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.inventory.CreativeModeInventoryScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Dev-only screenshots of our 2D icons in game (docs/ROUND_2.md section 1): with -Dwinterworks.modiconshots=true (in
 * JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run; add -Dwinterworks.ocean=true for the ocean tab) the client
 * makes a flat creative world, shoots every page of every Winterworks creative tab, then opens chests holding each of our
 * icons beside its vanilla counterpart (ours, vanilla, ours, vanilla ...; the inventory below continues the pairs),
 * shoots the Amberwood door, trapdoor and blooms where they stand, saves screenshots/winterworks_modicons_*.png and quits.
 * Does nothing in normal play.
 */
public final class ModIconShots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.modiconshots");
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    private static final BlockPos CHEST = new BlockPos(0, -60, 2);
    /** Ours, then vanilla's counterpart ("+n" after an id: that many egg cracks). */
    private static final String[][] PAIRS = {
            {"amberwood_boat", "oak_boat"}, {"amberwood_chest_boat", "oak_chest_boat"}, {"amberwood_sign", "oak_sign"},
            {"amberwood_hanging_sign", "oak_hanging_sign"}, {"amberwood_door", "oak_door"}, {"amberwood_trapdoor", "oak_trapdoor"},
            {"amberwood_bloom", "cherry_sapling"}, {"amber_shard", "amethyst_shard"}, {"icicle", "pointed_dripstone"},
            {"frost_crystal", "prismarine_crystals"}, {"icebreaker_horn", "goat_horn"}, {"heavy_shears", "shears"},
            {"cobble_ball", "fire_charge"}, {"polar_bear_fur", "leather"}, {"fur_hood", "leather_helmet"},
            {"fur_coat", "leather_chestplate"}, {"fur_leggings", "leather_leggings"}, {"fur_boots", "leather_boots"},
            {"mauler_fang", "pointed_dripstone"}, {"wither_bone", "bone"}, {"obsidian_shard", "echo_shard"}, {"void_rod", "breeze_rod"},
            {"monolith_eye", "ender_eye"}, {"enderfly_wing", "phantom_membrane"}, {"gucker_meat", "beef"},
            {"cooked_gucker_meat", "cooked_beef"}, {"gucker_gland", "ink_sac"}, {"end_pollen", "glowstone_dust"},
            {"end_bulb", "chorus_fruit"}, {"stew_of_eclipse", "beetroot_soup"}, {"harvester_egg", "turtle_egg"},
            {"dry_end_bush", "dead_bush"}, {"end_grass", "short_grass"}, {"tall_end_grass", "tall_grass"},
            {"end_bloom", "allium"}, {"soul_tank", "soul_lantern"}, {"elixir_jar", "lantern"}, {"hex_core", "heart_of_the_sea"},
            {"hexing_table", "enchanting_table"}, {"tube_worms", "candle"},
            {"minecraft:dragon_egg+1", "dragon_egg"}, {"minecraft:dragon_egg+2", "dragon_egg"},
            {"elixir_bottle", "glass_bottle"}, {"soul_elixir", "honey_bottle"}, {"elixir_of_greed", "honey_bottle"},
            {"cursed_elixir", "potion"},
            {"angler_lure", "spider_eye"}, {"raw_anglerfish", "cod"},
            {"cooked_anglerfish", "cooked_cod"}, {"anglerfish_bucket", "cod_bucket"}, {"lionfish", "tropical_fish"},
            {"cooked_lionfish", "cooked_cod"}, {"elder_guardian_eye", "ender_eye"},
            {"guardian_scale", "armadillo_scute"}, {"turtle_shell_shard", "turtle_scute"},
            {"turtle_shell_chestplate", "turtle_helmet"}, {"turtle_shell_leggings", "iron_leggings"},
            {"turtle_shell_boots", "iron_boots"}, {"nautilus_horn", "nautilus_shell"},
    };
    private static boolean created;
    private static int ticks, step;

    private ModIconShots() {}

    public static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(ModIconShots::tick);
        int t = 40;
        at(t, () -> {
            Minecraft mc = Minecraft.getInstance();
            org.lwjgl.glfw.GLFW.glfwSetWindowSize(mc.getWindow().getWindow(), 1280, 720);   // the xvfb screen's size
        });
        at(t += 10, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.options.guiScale().set(3);
            mc.resizeDisplay();
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "time set 6000",
                    "weather clear", "tp @s 0.5 -60 0.5 0 10"}) {
                cmd(c);
            }
        });
        t = tab(t, WWItems.TAB, "main");
        t = tab(t, EndItems.TAB, "end");
        if (OceanItems.READY) {
            t = tab(t, OceanItems.TAB, "ocean");
        }
        // our icons beside vanilla's: a chest (4 pairs a row) and the inventory below it (4 pairs a row)
        List<String[]> pairs = new ArrayList<>();
        for (String[] p : PAIRS) {
            if (BuiltInRegistries.ITEM.containsKey(id(p[0].split("\\+")[0]))) {
                pairs.add(p);
            }
        }
        for (int page = 0, from = 0; from < pairs.size(); page++, from += 28) {
            final List<String[]> chunk = pairs.subList(from, Math.min(pairs.size(), from + 28));
            final int n = page;
            at(t += 5, () -> Minecraft.getInstance().setScreen(null));
            at(t += 10, () -> server((level, player) -> {
                level.setBlock(CHEST, Blocks.CHEST.defaultBlockState(), 3);
                player.getInventory().clearContent();
                if (level.getBlockEntity(CHEST) instanceof ChestBlockEntity chest) {
                    chest.clearContent();
                    for (int i = 0; i < chunk.size(); i++) {
                        int row = i / 4, col = (i % 4) * 2;
                        for (int k = 0; k < 2; k++) {
                            ItemStack s = stack(chunk.get(i)[k], k == 0);
                            int slot = row * 9 + col + k;
                            if (row < 3) {
                                chest.setItem(slot, s);
                            } else {
                                int inv = slot - 27;              // inventory rows 1-3 (slots 9-35), then the hotbar
                                player.getInventory().setItem(inv < 27 ? inv + 9 : inv - 27, s);
                            }
                        }
                    }
                }
            }));
            at(t += 10, () -> {
                Minecraft mc = Minecraft.getInstance();
                mc.gameMode.useItemOn(mc.player, InteractionHand.MAIN_HAND,
                        new BlockHitResult(Vec3.atCenterOf(CHEST), Direction.UP, CHEST, false));
            });
            at(t += 40, () -> shot("pairs_" + n));   // time for the chest and inventory to sync, even under load
        }
        // the Amberwood door, trapdoor and blooms where they stand
        at(t += 5, () -> Minecraft.getInstance().setScreen(null));
        at(t += 5, () -> {
            cmd("fill -6 -61 6 6 -61 12 minecraft:sand");
            cmd("setblock -2 -60 8 winterworks:amberwood_door[facing=south,half=lower,hinge=left]");
            cmd("setblock -2 -59 8 winterworks:amberwood_door[facing=south,half=upper,hinge=left]");
            cmd("setblock 0 -60 8 winterworks:amberwood_trapdoor[facing=south,half=bottom,open=false]");
            cmd("setblock 1 -60 8 winterworks:amberwood_trapdoor[facing=south,half=bottom,open=true]");
            cmd("setblock 3 -60 8 winterworks:amberwood_bloom");
            cmd("setblock 4 -60 8 winterworks:potted_amberwood_bloom");
            cmd("setblock -4 -60 8 winterworks:amberwood_bloom");
            cmd("fill -5 -60 9 -3 -60 9 winterworks:amberwood_planks");
        });
        at(t += 5, () -> server((level, player) -> level.registryAccess().registryOrThrow(Registries.CONFIGURED_FEATURE)
                .getHolder(ResourceKey.create(Registries.CONFIGURED_FEATURE, Winterworks.id("amberwood")))
                .ifPresent(f -> {
                    for (int i = 0; i < 6 && !f.value().place(level, level.getChunkSource().getGenerator(),
                            net.minecraft.util.RandomSource.create(5 + i), new BlockPos(6, -60, 13)); i++) {
                        Winterworks.LOG.info("modiconshots: amberwood try {}", i);
                    }
                })));
        at(t += 5, () -> cmd("tp @s 0.5 -59.2 3.5 0 18"));
        at(t += 80, () -> shot("amberwood_blocks"));
        at(t += 5, () -> Minecraft.getInstance().stop());
    }

    /** Open the creative inventory on a tab and shoot each page of it. */
    private static int tab(int t, CreativeModeTab tab, String name) {
        at(t += 5, () -> {
            Minecraft mc = Minecraft.getInstance();
            if (!(mc.screen instanceof CreativeModeInventoryScreen)) {
                mc.setScreen(new CreativeModeInventoryScreen(mc.player, mc.player.connection.enabledFeatures(), true));
            }
        });
        at(t += 5, () -> select(tab, 0));
        at(t += 10, () -> shot("tab_" + name + "_0"));
        for (int page = 1; page < 6; page++) {
            final int p = page;
            at(t += 5, () -> {
                if (rows() > 5 * p) {
                    select(tab, p);
                }
            });
            at(t += 10, () -> {
                if (rows() > 5 * p) {
                    shot("tab_" + name + "_" + p);
                }
            });
        }
        return t;
    }

    private static int rows() {
        return Minecraft.getInstance().screen instanceof CreativeModeInventoryScreen s ? (s.getMenu().items.size() + 8) / 9 : 0;
    }

    private static void select(CreativeModeTab tab, int page) {
        Minecraft mc = Minecraft.getInstance();
        if (!(mc.screen instanceof CreativeModeInventoryScreen screen)) {
            return;
        }
        CreativeScreenAccessor acc = (CreativeScreenAccessor) screen;
        // Fabric pages the tabs (ours are past vanilla's); selecting one on another page needs its page first
        ((net.fabricmc.fabric.api.client.itemgroup.v1.FabricCreativeInventoryScreen) screen).setSelectedItemGroup(tab);
        acc.ww$selectTab(tab);
        int extra = rows() - 5;
        float scroll = extra <= 0 ? 0 : Math.min(1f, 5f * page / extra);
        screen.getMenu().scrollTo(scroll);
        acc.ww$setScrollOffs(scroll);
    }

    private static ResourceLocation id(String s) {
        return s.contains(":") ? ResourceLocation.parse(s) : Winterworks.id(s);
    }

    /** An item stack: ours (default namespace winterworks) or vanilla's. */
    private static ItemStack stack(String s, boolean ours) {
        String[] p = s.split("\\+");
        ResourceLocation key = ours ? id(p[0]) : ResourceLocation.parse(p[0]);
        ItemStack st = new ItemStack(BuiltInRegistries.ITEM.get(key));
        if (p.length > 1) {
            st.set(EndEffects.EGG_CRACKS, Integer.parseInt(p[1]));
        }
        return st;
    }

    private static void at(int tick, Runnable r) {
        AT.add(tick);
        PLAN.add(r);
    }

    /** Run on the integrated server, with its overworld and the player. */
    private static void server(java.util.function.BiConsumer<ServerLevel, ServerPlayer> job) {
        var srv = Minecraft.getInstance().getSingleplayerServer();
        if (srv != null) {
            srv.execute(() -> {
                var players = srv.getPlayerList().getPlayers();
                if (!players.isEmpty()) {
                    job.accept(srv.overworld(), players.get(0));
                }
            });
        }
    }

    /** Run a command as the player on the integrated server (not through chat, so a burst of them isn't throttled). */
    private static void cmd(String c) {
        server((level, player) -> level.getServer().getCommands().performPrefixedCommand(player.createCommandSourceStack(), c));
    }

    /** Park the mouse in the top-left corner, off every slot, so no tooltip covers the icons. */
    private static void parkMouse() {
        Minecraft mc = Minecraft.getInstance();
        try {
            var fx = net.minecraft.client.MouseHandler.class.getDeclaredField("xpos");
            var fy = net.minecraft.client.MouseHandler.class.getDeclaredField("ypos");
            fx.setAccessible(true);
            fy.setAccessible(true);
            fx.setDouble(mc.mouseHandler, 2);
            fy.setDouble(mc.mouseHandler, 2);
        } catch (ReflectiveOperationException e) {
            Winterworks.LOG.warn("modiconshots: can't move the mouse", e);
        }
    }

    private static void shot(String name) {
        Minecraft mc = Minecraft.getInstance();
        Screenshot.grab(mc.gameDirectory, "winterworks_modicons_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
        Winterworks.LOG.info("modiconshots: {}", name);
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_modiconshots", GameType.CREATIVE, false, Difficulty.PEACEFUL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_modiconshots_" + System.currentTimeMillis(), settings,
                    new WorldOptions(11L, false, false),
                    reg -> reg.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions(),
                    mc.screen);
            return;
        }
        if (mc.player == null || mc.level == null || step >= PLAN.size()) {
            return;
        }
        ticks++;
        parkMouse();
        mc.gui.getChat().clearMessages(false);
        mc.getToasts().clear();
        while (step < PLAN.size() && ticks >= AT.get(step)) {
            PLAN.get(step++).run();
        }
    }
}
