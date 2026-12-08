package dev.lowpix.winterworks.client.fletching;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.fletching.ArrowSpec;
import dev.lowpix.winterworks.fletching.FletchedArrow;
import dev.lowpix.winterworks.fletching.Fletching;
import dev.lowpix.winterworks.fletching.FletchingItems;
import dev.lowpix.winterworks.fletching.FletchingTableMenu;
import dev.lowpix.winterworks.fletching.Head;
import java.util.ArrayList;
import java.util.List;
import java.util.function.BiConsumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Dev-only screenshots of the Fletching Table (docs/feathers/FLETCHING.md): with -Dwinterworks.fletchingshots=true (in
 * JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a flat creative world, opens a Fletching
 * Table with feathers, iron arrowheads and a potion in it, starts it and shoots the screen mid-craft a few times; then
 * the inventory full of the new arrows with a golden arrow's tooltip, the hotbar, and arrows in flight with their trails
 * (the tick rate turned down so the trails can be seen). Also shoots vanilla's crafting table screen for comparison
 * (with -Dwinterworks.fletchingshots.uionly=true it stops there). Saves screenshots/winterworks_fletching_*.png and quits. Does
 * nothing in normal play.
 */
public final class FletchingShots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.fletchingshots");
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    private static final BlockPos TABLE = new BlockPos(0, -60, 2);
    private static final BlockPos CRAFTING = new BlockPos(1, -60, 2);
    private static boolean created;
    private static int ticks, step;
    private static double mouseX = 2, mouseY = 2;

    private FletchingShots() {}

    public static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(FletchingShots::tick);
        int t = 40;
        at(t, () -> org.lwjgl.glfw.GLFW.glfwSetWindowSize(Minecraft.getInstance().getWindow().getWindow(), 1280, 720));
        at(t += 10, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.options.guiScale().set(3);
            mc.resizeDisplay();
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "time set 6000",
                    "weather clear", "tp @s 0.5 -60 0.5 0 30"}) {
                cmd(c);
            }
        });
        // ---- the screen, mid-craft
        at(t += 10, () -> server((level, player) -> {
            level.setBlock(TABLE, Blocks.FLETCHING_TABLE.defaultBlockState(), 3);
            player.getInventory().clearContent();
            player.getInventory().setItem(0, new ItemStack(Items.BOW));
            player.getInventory().setItem(1, potion(Potions.STRONG_HEALING, 3));
            player.getInventory().setItem(2, new ItemStack(Items.GLOWSTONE_DUST, 12));
            player.getInventory().setItem(3, new ItemStack(FletchingItems.GOLDEN_ARROWHEAD, 32));
            player.getInventory().setItem(4, new ItemStack(FletchingItems.GUNPOWDER_ARROWHEAD, 16));
            player.getInventory().setItem(5, new ItemStack(Items.FEATHER, 20));
            player.getInventory().setItem(9, new ItemStack(FletchingItems.FLINT_ARROWHEAD, 64));
        }));
        at(t += 10, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.gameMode.useItemOn(mc.player, InteractionHand.MAIN_HAND, new BlockHitResult(Vec3.atCenterOf(TABLE), Direction.UP, TABLE, false));
        });
        at(t += 20, () -> server((level, player) -> {
            if (player.containerMenu instanceof FletchingTableMenu menu) {
                menu.getSlot(FletchingTableMenu.FEATHER_SLOT).set(feather(14));
                menu.getSlot(FletchingTableMenu.HEAD_SLOT).set(new ItemStack(FletchingItems.IRON_ARROWHEAD, 40));
                menu.getSlot(FletchingTableMenu.COAT_SLOT).set(potion(Potions.POISON, 2));
                menu.clickMenuButton(player, FletchingTableMenu.BUTTON_RUN);
                menu.broadcastChanges();
            }
        }));
        for (int k = 0; k < 6; k++) {   // a few frames: one of them catches the head dropping or the drip
            final int n = k;
            at(t += 3 + (k == 0 ? 12 : 0), () -> shot("ui_" + n));
        }
        at(t += 30, () -> shot("ui_later"));
        // ---- vanilla's crafting table at the same GUI scale, to compare the two screens side by side
        at(t += 5, () -> Minecraft.getInstance().setScreen(null));
        at(t += 5, () -> server((level, player) -> level.setBlock(CRAFTING, Blocks.CRAFTING_TABLE.defaultBlockState(), 3)));
        at(t += 5, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.gameMode.useItemOn(mc.player, InteractionHand.MAIN_HAND, new BlockHitResult(Vec3.atCenterOf(CRAFTING), Direction.UP, CRAFTING, false));
        });
        at(t += 15, () -> shot("crafting_table"));
        if (Boolean.getBoolean("winterworks.fletchingshots.uionly")) {   // only the screens: quit here
            at(t += 5, () -> Minecraft.getInstance().stop());
            return;
        }
        // ---- a golden arrow's tooltip in the inventory, then the hotbar
        at(t += 5, () -> Minecraft.getInstance().setScreen(null));
        at(t += 5, () -> server((level, player) -> {
            player.getInventory().clearContent();
            List<ItemStack> arrows = new ArrayList<>();
            arrows.add(new ItemStack(FletchingItems.GOLDEN_ARROW, 8));
            for (Head h : Head.values()) {
                for (Fletching f : new Fletching[]{Fletching.FEATHER, Fletching.PARROT, Fletching.EAGLE, Fletching.GOLDEN}) {
                    ArrowSpec spec = new ArrowSpec(h, f, f == Fletching.PARROT ? PARROTS[(h.ordinal()) % PARROTS.length] : -1);
                    arrows.add(FletchingItems.arrow(spec, 16));
                }
            }
            arrows.add(FletchingItems.tipped(new ArrowSpec(Head.IRON, Fletching.FEATHER), contents(Potions.POISON), 16));
            arrows.add(FletchingItems.spectral(new ArrowSpec(Head.GOLD, Fletching.FEATHER), 16));
            for (Head h : Head.values()) {
                arrows.add(new ItemStack(h.item(), 32));
            }
            for (int i = 0; i < arrows.size() && i < 36; i++) {
                player.getInventory().setItem(i, arrows.get(i));
            }
            player.getInventory().selected = 0;
        }));
        at(t += 5, () -> cmd("gamemode survival"));   // the survival inventory (creative opens its own screen)
        at(t += 10, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.setScreen(new InventoryScreen(mc.player));
        });
        at(t += 5, () -> hoverSlot(36));   // the hotbar's first slot: the golden arrows
        at(t += 15, () -> shot("inventory"));
        at(t += 5, () -> {
            mouseX = 2;
            mouseY = 2;
            Minecraft.getInstance().setScreen(null);
            cmd("gamemode creative");
        });
        at(t += 10, () -> shot("hotbar"));
        // ---- arrows in flight, slowed down
        at(t += 5, () -> {
            cmd("setblock 0 -60 2 minecraft:air");
            cmd("fill 10 -60 -2 10 -55 12 minecraft:target");
            cmd("fill -14 -60 10 10 -54 10 minecraft:spruce_planks");
            cmd("tp @s 0.5 -59 0.5 0 2");
            cmd("tick rate 5");
            Minecraft mc = Minecraft.getInstance();
            mc.player.getInventory().selected = 8;   // an empty hand: the hotbar's last slot
            server((level, player) -> {
                player.getInventory().selected = 8;
                player.getInventory().setItem(8, ItemStack.EMPTY);
            });
        });
        at(t += 10, () -> server((level, player) -> {
            int i = 0;
            for (ArrowSpec spec : new ArrowSpec[]{new ArrowSpec(Head.IRON, Fletching.PARROT, 0xE23A2E),
                    new ArrowSpec(Head.FLINT, Fletching.GOLDEN), new ArrowSpec(Head.GOLD, Fletching.EAGLE),
                    new ArrowSpec(Head.FLINT, Fletching.PARROT, 0x2F5FD0), new ArrowSpec(Head.IRON, Fletching.PARROT, 0x5DBE2D)}) {
                FletchedArrow a = new FletchedArrow(level, player, FletchingItems.arrow(spec, 1), null);
                a.setPos(-9.0 - 1.5 * i, -57.9 + 0.3 * i, 3.0 + 1.0 * i);
                a.shoot(1, 0.04, 0, 1.2f, 0f);
                a.pickup = AbstractArrow.Pickup.CREATIVE_ONLY;
                if (spec.fletching() == Fletching.PARROT) {
                    a.setCurve(i % 2 == 0 ? 1 : -1);
                }
                level.addFreshEntity(a);
                i++;
            }
        }));
        for (int k = 0; k < 5; k++) {
            final int n = k;
            at(t += 2, () -> shot("flight_" + n));
        }
        at(t += 40, () -> shot("flight_stuck"));
        at(t += 5, () -> cmd("tick rate 20"));
        at(t += 5, () -> Minecraft.getInstance().stop());
    }

    private static final int[] PARROTS = {0xE23A2E, 0x2F5FD0, 0x5DBE2D, 0x22B8C8};

    /** The parrot agent's feather if it's in this build (tinted blue), else a plain feather. */
    private static ItemStack feather(int count) {
        ResourceLocation parrot = Winterworks.id("parrot_feather");
        if (BuiltInRegistries.ITEM.containsKey(parrot)) {
            ItemStack s = new ItemStack(BuiltInRegistries.ITEM.get(parrot), count);
            s.set(DataComponents.DYED_COLOR, new net.minecraft.world.item.component.DyedItemColor(0x2F5FD0, true));
            return s;
        }
        return new ItemStack(Items.FEATHER, count);
    }

    private static PotionContents contents(net.minecraft.core.Holder<net.minecraft.world.item.alchemy.Potion> potion) {
        return new PotionContents(potion);
    }

    private static ItemStack potion(net.minecraft.core.Holder<net.minecraft.world.item.alchemy.Potion> potion, int count) {
        ItemStack s = new ItemStack(Items.POTION, count);
        s.set(DataComponents.POTION_CONTENTS, contents(potion));
        return s;
    }

    /** Point the mouse at a slot of the open container screen (by menu slot index). */
    private static void hoverSlot(int index) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.screen instanceof AbstractContainerScreen<?> s && index < s.getMenu().slots.size()) {
            var slot = s.getMenu().slots.get(index);
            double scale = mc.getWindow().getGuiScale();
            int left = (s.width - 176) / 2, top = (s.height - 166) / 2;
            mouseX = (left + slot.x + 8) * scale;
            mouseY = (top + slot.y + 8) * scale;
        }
    }

    private static void at(int tick, Runnable r) {
        AT.add(tick);
        PLAN.add(r);
    }

    private static void server(BiConsumer<ServerLevel, ServerPlayer> job) {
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

    private static void cmd(String c) {
        server((level, player) -> level.getServer().getCommands().performPrefixedCommand(player.createCommandSourceStack(), c));
    }

    private static void placeMouse() {
        Minecraft mc = Minecraft.getInstance();
        try {
            var fx = net.minecraft.client.MouseHandler.class.getDeclaredField("xpos");
            var fy = net.minecraft.client.MouseHandler.class.getDeclaredField("ypos");
            fx.setAccessible(true);
            fy.setAccessible(true);
            fx.setDouble(mc.mouseHandler, mouseX);
            fy.setDouble(mc.mouseHandler, mouseY);
        } catch (ReflectiveOperationException e) {
            Winterworks.LOG.warn("fletchingshots: can't move the mouse", e);
        }
    }

    private static void shot(String name) {
        Minecraft mc = Minecraft.getInstance();
        Screenshot.grab(mc.gameDirectory, "winterworks_fletching_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
        Winterworks.LOG.info("fletchingshots: {}", name);
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_fletchingshots", GameType.CREATIVE, false, Difficulty.PEACEFUL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_fletchingshots_" + System.currentTimeMillis(), settings,
                    new WorldOptions(11L, false, false),
                    reg -> reg.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions(),
                    mc.screen);
            return;
        }
        if (mc.player == null || mc.level == null || step >= PLAN.size()) {
            return;
        }
        ticks++;
        placeMouse();
        mc.gui.getChat().clearMessages(false);
        mc.getToasts().clear();
        while (step < PLAN.size() && ticks >= AT.get(step)) {
            PLAN.get(step++).run();
        }
    }
}
