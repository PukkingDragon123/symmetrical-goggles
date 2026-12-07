package dev.lowpix.winterworks.client.icons;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.hex.HexComponents;
import dev.lowpix.winterworks.mixin.client.icons.CreativeScreenAccessor;
import dev.lowpix.winterworks.endmob.EndBloomBlock;
import dev.lowpix.winterworks.registry.EndBlocks;
import dev.lowpix.winterworks.registry.EndEffects;
import dev.lowpix.winterworks.registry.EndItems;
import dev.lowpix.winterworks.registry.WWItems;
import java.util.ArrayList;
import java.util.List;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.inventory.CreativeModeInventoryScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.ItemEnchantments;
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
 * JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client
 * makes a flat creative world, shoots every page of every Winterworks creative tab, then opens chests holding each of our
 * icons beside its vanilla counterpart (ours, vanilla, ours, vanilla ...; the inventory below continues the pairs; the
 * weapons, the Bulwark and the elixirs show their 3D models), then the End Bulb close up (in the hand, dropped on End
 * Stone between two End Blooms; shot "end_bulb", unless only some pairs are asked for), saves
 * screenshots/winterworks_modicons_*.png and quits (the committed ones are docs/screenshots/icons_mc_*.png). GUI scale 3 (-Dwinterworks.modiconshots.gui=n), where each
 * 16 x 16 icon pixel is 3 x 3 screen pixels; -Dwinterworks.modiconshots.pairs=ours:vanilla,... (ours=vanilla when the
 * ids carry a namespace) shoots only those pairs. An id may end in "+n" (that many egg cracks), "@enchantment" (stored
 * on a book: a curse or a sin shows our cursed books) or "#sin" / "#hidden" (a hexed book's tier).
 * Does nothing in normal play.
 */
public final class ModIconShots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.modiconshots");
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    private static final BlockPos CHEST = new BlockPos(0, -60, 2);
    /** Ours, then vanilla's counterpart (the suffixes are in the class comment). */
    private static final String[][] PAIRS = {
            // 2D icons (16 x 16) beside vanilla's
            {"stew_of_eclipse", "beetroot_soup"}, {"end_bulb", "chorus_fruit"},
            {"polar_bear_fur", "rabbit_hide"}, {"fur_coat", "leather_chestplate"}, {"fur_hood", "leather_helmet"},
            {"fur_leggings", "leather_leggings"}, {"fur_boots", "leather_boots"},
            {"hexed_book", "enchanted_book"}, {"hexed_book#sin", "enchanted_book"},
            {"hexed_book#hidden", "enchanted_book"}, {"minecraft:enchanted_book@minecraft:binding_curse", "enchanted_book"},
            {"minecraft:enchanted_book@winterworks:greed", "enchanted_book"},
            {"wither_bone", "bone"}, {"mauler_fang", "pointed_dripstone"},
            {"amber_shard", "amethyst_shard"},
            {"obsidian_shard", "echo_shard"}, {"frost_crystal", "prismarine_crystals"}, {"icicle", "pointed_dripstone"},
            {"icebreaker_horn", "goat_horn"}, {"heavy_shears", "shears"}, {"cobble_ball", "fire_charge"},
            {"void_rod", "breeze_rod"}, {"monolith_eye", "ender_eye"}, {"monolith_crest", "heart_of_the_sea"},
            {"monolith_plate", "netherite_scrap"}, {"end_pollen", "glowstone_dust"}, {"enderfly_wing", "phantom_membrane"},
            {"amberwood_bloom", "torchflower"}, {"gilded_binding", "lead"}, {"withered_spearhead", "flint"},
            // 3D in the slot
            {"fang_dagger", "iron_sword"}, {"withered_javelin", "trident"}, {"monolith_wand", "blaze_rod"},
            {"monolith_bulwark", "shield"},
            {"snowball_launcher", "crossbow"}, {"end_glider", "elytra"}, {"soul_elixir", "honey_bottle"},
            {"elixir_of_greed", "potion"},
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
            mc.options.guiScale().set(Integer.getInteger("winterworks.modiconshots.gui", 3));
            mc.resizeDisplay();
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "time set 6000",
                    "weather clear", "tp @s 0.5 -60 0.5 0 10"}) {
                cmd(c);
            }
        });
        // -Dwinterworks.modiconshots.pairs=ours:vanilla,...: only these pairs, no creative tabs (a quick sample)
        String only = System.getProperty("winterworks.modiconshots.pairs", "");
        String[][] wanted = PAIRS;
        if (only.isEmpty()) {
            t = tab(t, WWItems.TAB, "main");
            t = tab(t, EndItems.TAB, "end");
        } else {
            String[] items = only.split(",");
            wanted = new String[items.length][];
            for (int i = 0; i < items.length; i++) {
                wanted[i] = items[i].split(items[i].contains("=") ? "=" : ":");   // ours=vanilla when ids carry a namespace
            }
        }
        // our icons beside vanilla's: a chest (4 pairs a row) and the inventory below it (4 pairs a row)
        List<String[]> pairs = new ArrayList<>();
        for (String[] p : wanted) {
            if (BuiltInRegistries.ITEM.containsKey(id(p[0].split("[+@#]")[0]))) {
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
                            ItemStack s = stack(level, chunk.get(i)[k], k == 0);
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
        at(t += 5, () -> Minecraft.getInstance().setScreen(null));
        if (only.isEmpty() || only.contains("end_bulb")) {
            t = endBulb(t);
        }
        at(t += 5, () -> Minecraft.getInstance().stop());
    }

    /** The End Bulb close up: held, and dropped on End Stone between a closed and an open End Bloom (its plant). */
    private static int endBulb(int t) {
        at(t += 5, () -> {
            cmd("gamerule randomTickSpeed 0");
            server((level, player) -> {
                if (level.getBlockEntity(CHEST) instanceof ChestBlockEntity chest) {
                    chest.clearContent();   // or breaking the chest spills the last pairs over the scene
                }
                level.setBlock(CHEST, Blocks.AIR.defaultBlockState(), 3);
                player.getInventory().clearContent();
                player.getInventory().setItem(0, new ItemStack(EndItems.END_BULB));
                for (int x = -2; x <= 3; x++) {
                    for (int z = 1; z <= 4; z++) {
                        level.setBlock(new BlockPos(x, -61, z), Blocks.END_STONE.defaultBlockState(), 3);
                    }
                }
                level.setBlock(new BlockPos(-1, -60, 2), EndBlocks.END_BLOOM.defaultBlockState(), 3);
                level.setBlock(new BlockPos(1, -60, 2), EndBlocks.END_BLOOM.defaultBlockState().setValue(EndBloomBlock.OPEN, true), 3);
                ItemEntity drop = new ItemEntity(level, 0.5, -60.0, 1.5, new ItemStack(EndItems.END_BULB), 0, 0, 0);
                drop.setPickUpDelay(Short.MAX_VALUE);   // never picked up
                drop.setUnlimitedLifetime();
                level.addFreshEntity(drop);
            });
            cmd("tp @s 0.5 -60 0.3 0 38");
        });
        at(t += 30, () -> Minecraft.getInstance().options.fov().set(50));   // the GUI stays: the hotbar and the hand
        at(t += 10, () -> shot("end_bulb"));
        at(t += 2, () -> Minecraft.getInstance().options.fov().set(70));
        return t;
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

    /**
     * An item stack: ours (default namespace winterworks) or vanilla's. "+n" after an id: that many egg cracks;
     * "@enchantment": a book storing that enchantment (a cursed book); "#sin" or "#hidden": a Hexed Book of that look.
     */
    private static ItemStack stack(ServerLevel level, String s, boolean ours) {
        String hex = s.contains("#") ? s.substring(s.indexOf('#') + 1) : "";
        s = s.contains("#") ? s.substring(0, s.indexOf('#')) : s;
        String ench = s.contains("@") ? s.substring(s.indexOf('@') + 1) : "";
        s = s.contains("@") ? s.substring(0, s.indexOf('@')) : s;
        String[] p = s.split("\\+");
        ResourceLocation key = ours ? id(p[0]) : ResourceLocation.parse(p[0]);
        ItemStack st = new ItemStack(BuiltInRegistries.ITEM.get(key));
        if (p.length > 1) {
            st.set(EndEffects.EGG_CRACKS, Integer.parseInt(p[1]));
        }
        if (!ench.isEmpty()) {
            var holder = level.registryAccess().registryOrThrow(Registries.ENCHANTMENT)
                    .getHolderOrThrow(ResourceKey.create(Registries.ENCHANTMENT, ResourceLocation.parse(ench)));
            var book = new ItemEnchantments.Mutable(ItemEnchantments.EMPTY);
            book.set(holder, 1);
            st.set(DataComponents.STORED_ENCHANTMENTS, book.toImmutable());
        }
        if (hex.equals("sin")) {
            st.set(HexComponents.HEX, new HexComponents.HexInfo(HexComponents.SIN, List.of()));
        } else if (hex.equals("hidden")) {
            st.set(HexComponents.HEX, new HexComponents.HexInfo(HexComponents.LESSER, List.of(Winterworks.id("cain"))));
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
