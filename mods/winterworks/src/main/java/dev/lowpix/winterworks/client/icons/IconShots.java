package dev.lowpix.winterworks.client.icons;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.mixin.client.icons.CreativeScreenAccessor;
import java.util.ArrayList;
import java.util.List;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.inventory.CreativeModeInventoryScreen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.Difficulty;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;

/**
 * Dev-only screenshots of the Winterworks Icons pack and the soul glint (docs/ROUND_2.md section 1): with
 * -Dwinterworks.iconshots=true (e.g. in JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a
 * flat creative world, opens the creative inventory on the tabs and searches that show the pack's icons, then fills a
 * survival inventory with cursed and hexed books and cursed gear, saves screenshots/winterworks_icons_*.png and quits.
 * Does nothing in normal play.
 */
public final class IconShots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.iconshots");
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    private static boolean created;
    private static int ticks, step;

    private IconShots() {}

    public static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(IconShots::tick);
        int t = 40;
        at(t, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.options.guiScale().set(3);
            mc.resizeDisplay();
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "time set 6000",
                    "weather clear", "tp @s 0.5 -60 0.5 0 10"}) {
                cmd(c);
            }
        });
        t = creative(t, CreativeModeTabs.TOOLS_AND_UTILITIES, null, Items.OAK_BOAT, "creative_boats");
        t = creative(t, CreativeModeTabs.TOOLS_AND_UTILITIES, null, null, "creative_tools");
        t = creative(t, CreativeModeTabs.SEARCH, "book", null, "creative_books");
        t = creative(t, CreativeModeTabs.NATURAL_BLOCKS, null, Items.OAK_SAPLING, "creative_saplings");
        t = creative(t, CreativeModeTabs.NATURAL_BLOCKS, null, Items.DANDELION, "creative_flowers");
        t = creative(t, CreativeModeTabs.FOOD_AND_DRINKS, null, null, "creative_food");
        t = creative(t, CreativeModeTabs.COMBAT, null, null, "creative_combat");
        t = creative(t, CreativeModeTabs.INGREDIENTS, null, Items.COAL, "creative_ingredients");
        // the soul glint on cursed books (32 px, animated) and cursed gear, beside plain enchanted ones
        at(t += 5, () -> {
            Minecraft.getInstance().player.closeContainer();   // back to the inventory menu, or slot updates land in the creative one
            cmd("clear @s");
            cmd("gamemode survival");
        });
        at(t += 20, () -> {
            String book = "winterworks:hexed_book[minecraft:stored_enchantments={levels:{%s}},winterworks:hex={tier:%s%s}]";
            for (String g : new String[]{
                    "enchanted_book[stored_enchantments={levels:{\"minecraft:vanishing_curse\":1}}]",
                    "enchanted_book[stored_enchantments={levels:{\"winterworks:greed\":1}}]",
                    String.format(book, "\"minecraft:sharpness\":6", "0", ""),
                    String.format(book, "\"winterworks:greed\":1", "1", ""),
                    String.format(book, "\"minecraft:protection\":5,\"winterworks:cain\":1", "0", ",hidden:[\"winterworks:cain\"]"),
                    "diamond_sword[enchantments={levels:{\"minecraft:vanishing_curse\":1}}]",
                    "iron_pickaxe[enchantments={levels:{\"winterworks:moth\":1}}]",
                    "golden_apple",
                    "enchanted_book[stored_enchantments={levels:{\"minecraft:sharpness\":3}}]",
                    "diamond_sword[enchantments={levels:{\"minecraft:sharpness\":3}}]",
                    "netherite_chestplate[enchantments={levels:{\"minecraft:binding_curse\":1}}]",
                    "oak_boat", "cherry_chest_boat", "bamboo_raft", "poppy", "cornflower", "torchflower", "cherry_sapling",
                    "apple", "bread", "cooked_beef", "salmon", "water_bucket", "music_disc_cat", "potion",
                    "writable_book", "written_book", "knowledge_book", "book", "iron_ingot", "diamond", "red_dye"}) {
                cmd("give @s " + g);
            }
        });
        at(t += 10, () -> cmd("item replace entity @s armor.chest with netherite_chestplate[enchantments={levels:{\"minecraft:binding_curse\":1}}]"));
        at(t += 10, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.setScreen(new InventoryScreen(mc.player));
        });
        for (int i = 0; i < 4; i++) {
            final int k = i;
            at(t += i == 0 ? 20 : 7, () -> shot("cursed_glint_" + k));
        }
        at(t += 5, () -> Minecraft.getInstance().setScreen(null));
        at(t += 5, () -> cmd("item replace entity @s weapon.mainhand with diamond_sword[enchantments={levels:{\"minecraft:vanishing_curse\":1}}]"));
        at(t += 80, () -> shot("cursed_sword_held"));
        at(t += 5, () -> Minecraft.getInstance().stop());
    }

    /** Open the creative inventory on a tab (or a search), scrolled so `first` is in the top row, and shoot it. */
    private static int creative(int t, ResourceKey<CreativeModeTab> key, String search, Item first, String name) {
        at(t += 5, () -> {
            Minecraft mc = Minecraft.getInstance();
            if (!(mc.screen instanceof CreativeModeInventoryScreen)) {
                mc.setScreen(new CreativeModeInventoryScreen(mc.player, mc.player.connection.enabledFeatures(), true));
            }
        });
        at(t += 5, () -> {
            Minecraft mc = Minecraft.getInstance();
            if (!(mc.screen instanceof CreativeModeInventoryScreen screen)) {
                return;
            }
            CreativeScreenAccessor acc = (CreativeScreenAccessor) screen;
            acc.ww$selectTab(BuiltInRegistries.CREATIVE_MODE_TAB.getOrThrow(key));
            if (search != null) {
                acc.ww$searchBox().setValue(search);
                acc.ww$refreshSearchResults();
            }
            var menu = screen.getMenu();
            float scroll = 0;
            if (first != null) {
                int index = -1;
                for (int i = 0; i < menu.items.size(); i++) {
                    if (menu.items.get(i).is(first)) {
                        index = i;
                        break;
                    }
                }
                int rows = (menu.items.size() + 8) / 9 - 5;
                if (index >= 0 && rows > 0) {
                    scroll = Math.min(1f, (float) (index / 9) / rows);
                }
            }
            menu.scrollTo(scroll);
            acc.ww$setScrollOffs(scroll);
        });
        at(t += 10, () -> shot(name));
        return t;
    }

    private static void at(int tick, Runnable r) {
        AT.add(tick);
        PLAN.add(r);
    }

    /** Run a command as the player on the integrated server (not through chat, so a burst of them isn't throttled). */
    private static void cmd(String c) {
        var srv = Minecraft.getInstance().getSingleplayerServer();
        if (srv != null) {
            srv.execute(() -> {
                var players = srv.getPlayerList().getPlayers();
                if (!players.isEmpty()) {
                    srv.getCommands().performPrefixedCommand(players.get(0).createCommandSourceStack(), c);
                }
            });
        }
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
            Winterworks.LOG.warn("iconshots: can't move the mouse", e);
        }
    }

    private static void shot(String name) {
        Minecraft mc = Minecraft.getInstance();
        Screenshot.grab(mc.gameDirectory, "winterworks_icons_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
        Winterworks.LOG.info("iconshots: {}", name);
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_iconshots", GameType.CREATIVE, false, Difficulty.PEACEFUL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_iconshots_" + System.currentTimeMillis(), settings,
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
