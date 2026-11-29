package dev.lowpix.winterworks.client.weapons;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.endgear.MonolithWandItem;
import dev.lowpix.winterworks.registry.EndItems;
import dev.lowpix.winterworks.registry.OceanItems;
import dev.lowpix.winterworks.registry.WWItems;
import java.util.ArrayList;
import java.util.List;
import java.util.function.BiConsumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.client.CameraType;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.protocol.game.ServerboundSetCarriedItemPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.decoration.ItemFrame;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.core.BlockPos;

/**
 * Dev-only screenshots of the 3D weapons (docs/ROUND_2.md section 2): with -Dwinterworks.weaponshots=true (e.g. in
 * JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a flat world with a little training yard,
 * puts every weapon in the hotbar (their 16 x 16 icons), and for each weapon takes it in first person, in use (a swing,
 * a draw, a beam, a block, a volley, a throw) and in third person from the front; then the weapons in item frames and
 * on the ground. It saves screenshots/weapons_3d_*.png and quits. Each step waits its ticks and a few rendered frames,
 * so a slow software-GL client keeps up.
 */
final class WeaponShots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.weaponshots");
    /** Only these weapons (comma-separated names, e.g. -Dwinterworks.weaponshots.only=lionfish_dart), or all. */
    private static final String ONLY = System.getProperty("winterworks.weaponshots.only", "");
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    private static int lastAt, ticks, frames, step, ticksAtStep, framesAtStep;
    private static boolean created;

    /** The hotbar: slot -> weapon (name, item, count). */
    private record Weapon(String name, Item item, int count) {}

    private static final Weapon[] WEAPONS = {
        new Weapon("fang_dagger", WWItems.FANG_DAGGER, 1),
        new Weapon("withered_javelin", WWItems.WITHERED_JAVELIN, 1),
        new Weapon("monolith_wand", EndItems.MONOLITH_WAND, 1),
        new Weapon("obsidian_shield", EndItems.OBSIDIAN_SHIELD, 1),
        new Weapon("snowball_launcher", WWItems.SNOWBALL_LAUNCHER, 1),
        new Weapon("lionfish_dart", OceanItems.LIONFISH_DART, 16),
    };

    private WeaponShots() {}

    static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(WeaponShots::tick);
        WorldRenderEvents.LAST.register(ctx -> frames++);
        int t = 40;
        at(t, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.options.renderDistance().set(6);
            mc.options.simulationDistance().set(5);
            mc.options.bobView().set(false);
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                    "gamerule sendCommandFeedback false", "time set 5000", "weather clear", "difficulty easy",
                    // the yard: packed mud and gravel paths, a stone-brick wall behind the targets, a hay-bale dummy
                    "fill -10 -61 -4 10 -61 16 minecraft:coarse_dirt", "fill -3 -61 -4 3 -61 16 minecraft:packed_mud",
                    "fill -10 -60 14 10 -57 14 minecraft:stone_bricks", "fill -10 -56 14 10 -56 14 minecraft:stone_brick_slab",
                    "fill -10 -60 13 10 -60 13 minecraft:mossy_stone_brick_stairs[facing=south]",
                    "setblock -6 -60 10 minecraft:hay_block", "setblock 6 -60 10 minecraft:hay_block",
                    "setblock -6 -59 10 minecraft:target", "setblock 6 -59 10 minecraft:target",
                    "setblock -8 -60 12 minecraft:lantern", "setblock 8 -60 12 minecraft:lantern",
                    "tp @s 0.5 -60 0.5 0 8"}) {
                cmd(c);
            }
        });
        at(t += 10, () -> server((level, p) -> {
            p.getInventory().clearContent();
            for (int i = 0; i < WEAPONS.length; i++) {
                p.getInventory().setItem(i, new ItemStack(WEAPONS[i].item(), WEAPONS[i].count()));
            }
            p.getInventory().setItem(7, new ItemStack(Items.SNOWBALL, 16));
            p.getInventory().setItem(8, new ItemStack(WWItems.COBBLE_BALL, 16));
            // a training dummy in front, a little to the left
            ArmorStand dummy = EntityType.ARMOR_STAND.create(level);
            dummy.moveTo(-2.5, -60, 8.5, 160f, 0f);
            dummy.setItemSlot(net.minecraft.world.entity.EquipmentSlot.HEAD, new ItemStack(Items.CARVED_PUMPKIN));
            dummy.setItemSlot(net.minecraft.world.entity.EquipmentSlot.CHEST, new ItemStack(Items.LEATHER_CHESTPLATE));
            level.addFreshEntity(dummy);
        }));
        at(t += 5, () -> select(0));
        at(t += 30, () -> shot("hotbar_icons"));
        for (int i = 0; i < WEAPONS.length; i++) {
            Weapon w = WEAPONS[i];
            if (!ONLY.isEmpty() && !List.of(ONLY.split(",")).contains(w.name())) {
                continue;
            }
            int slot = i;
            at(t += 2, () -> {
                camera(CameraType.FIRST_PERSON);
                look(0f, 8f);
                select(slot);
            });
            at(t += 20, () -> shot(w.name() + "_first_person"));
            // in use, in slow motion (a quarter of the tick rate), so a slow software-GL client catches the moment
            at(t += 2, () -> cmd("tick rate 5"));
            t = use(w, t);
            at(t += 2, () -> cmd("tick rate 20"));
            // third person, zoomed in: from the front with the body turned a little (the right hand toward us), then
            // the same from high above
            at(t += 2, () -> {
                release();
                camera(CameraType.THIRD_PERSON_FRONT);
                Minecraft.getInstance().options.fov().set(40);
                look(-160f, 16f, -48f);
            });
            at(t += 25, () -> shot(w.name() + "_third_person"));
            at(t += 2, () -> look(-160f, 50f, -48f));
            at(t += 15, () -> shot(w.name() + "_third_person_above"));
            at(t += 2, () -> Minecraft.getInstance().options.fov().set(70));
        }
        // the weapons in item frames on the wall and dropped on the path
        at(t += 2, () -> {
            camera(CameraType.FIRST_PERSON);
            Minecraft.getInstance().options.hideGui = true;
            server((level, p) -> {
                for (int i = 0; i < WEAPONS.length; i++) {
                    BlockPos wall = new BlockPos(-5 + 2 * i, -58, 13);
                    ItemFrame frame = new ItemFrame(level, wall, Direction.NORTH);
                    frame.setItem(new ItemStack(WEAPONS[i].item()));
                    level.addFreshEntity(frame);
                    ItemEntity drop = new ItemEntity(level, -4.5 + 1.8 * i, -59.9, 6.5, new ItemStack(WEAPONS[i].item()));
                    drop.setNoGravity(false);
                    drop.setPickUpDelay(32767);
                    drop.setDeltaMovement(0, 0, 0);
                    level.addFreshEntity(drop);
                }
                p.teleportTo(level, 0.5, -60, 2.5, 0f, 22f);
            });
        });
        at(t += 40, () -> shot("frames_and_ground"));
        at(t += 2, () -> cmd("tp @s 0.5 -59 4.0 0 40"));
        at(t += 20, () -> shot("ground_close"));
        at(t += 5, () -> Minecraft.getInstance().stop());
    }

    /** The weapon in use, in first person: a swing, a draw and thrust, a beam, a block, a volley, a throw. */
    private static int use(Weapon w, int t) {
        Minecraft mc = Minecraft.getInstance();
        switch (w.name()) {
            case "fang_dagger" -> {
                at(t += 2, () -> KeyMapping.click(mc.options.keyAttack.getDefaultKey()));
                at(t += 2, () -> shot(w.name() + "_strike"));
            }
            case "withered_javelin" -> {
                at(t += 2, () -> mc.options.keyUse.setDown(true));
                at(t += 14, () -> shot(w.name() + "_drawn"));
                at(t += 1, WeaponShots::release);
                at(t += 2, () -> shot(w.name() + "_thrust"));
            }
            case "monolith_wand" -> {
                at(t += 2, () -> server((level, p) -> {
                    Zombie z = EntityType.HUSK.create(level);
                    z.moveTo(1.5, -60, 9.5, 180f, 0f);
                    z.setNoAi(true);
                    z.setYHeadRot(180f);
                    level.addFreshEntity(z);
                }));
                at(t += 5, () -> look(-6.3f, 7f));
                at(t += 5, () -> server((level, p) -> {
                    var target = MonolithWandItem.target(p);
                    if (target != null) {
                        p.swing(InteractionHand.MAIN_HAND, true);
                        MonolithWandItem.fire(level, p, InteractionHand.MAIN_HAND, target);
                    }
                }));
                at(t += 3, () -> shot(w.name() + "_fire"));
            }
            case "obsidian_shield" -> {
                at(t += 2, () -> mc.options.keyUse.setDown(true));
                at(t += 10, () -> shot(w.name() + "_blocking"));
                at(t += 1, WeaponShots::release);
                at(t += 10, () -> mc.options.keyShift.setDown(true));   // sneak + use: the shockwave
                at(t += 2, () -> KeyMapping.click(mc.options.keyUse.getDefaultKey()));
                at(t += 2, () -> shot(w.name() + "_shockwave"));
                at(t += 1, () -> mc.options.keyShift.setDown(false));
            }
            case "snowball_launcher" -> {
                at(t += 2, () -> mc.options.keyUse.setDown(true));
                at(t += 12, () -> shot(w.name() + "_firing"));
            }
            case "lionfish_dart" -> {
                at(t += 2, () -> KeyMapping.click(mc.options.keyUse.getDefaultKey()));
                at(t += 2, () -> shot(w.name() + "_throw"));
                at(t += 12, () -> shot(w.name() + "_flying"));
            }
            default -> { }
        }
        return t;
    }

    private static void release() {
        Minecraft.getInstance().options.keyUse.setDown(false);
    }

    /** Schedules a step at tick `tick` of the plan; steps keep their spacing even when frames lag behind the ticks. */
    private static void at(int tick, Runnable r) {
        AT.add(tick - lastAt);
        lastAt = tick;
        PLAN.add(r);
    }

    private static void cmd(String c) {
        Minecraft.getInstance().player.connection.sendCommand(c);
    }

    private static void camera(CameraType type) {
        Minecraft.getInstance().options.setCameraType(type);
    }

    private static void look(float yaw, float pitch) {
        look(yaw, pitch, 0f);
    }

    /** Turns the camera (and head) to yaw / pitch, the body `body` degrees off (a standing player's body stays put). */
    private static void look(float yaw, float pitch, float body) {
        LocalPlayer p = Minecraft.getInstance().player;
        p.setYRot(yaw);
        p.setXRot(pitch);
        p.setYHeadRot(yaw);
        p.yHeadRotO = yaw;
        p.setYBodyRot(yaw + body);
        p.yBodyRotO = yaw + body;
        p.yRotO = yaw;
        p.xRotO = pitch;
    }

    private static void select(int slot) {
        LocalPlayer p = Minecraft.getInstance().player;
        p.getInventory().selected = slot;
        p.connection.send(new ServerboundSetCarriedItemPacket(slot));
    }

    private static void server(BiConsumer<ServerLevel, ServerPlayer> job) {
        var srv = Minecraft.getInstance().getSingleplayerServer();
        if (srv != null) {
            srv.execute(() -> {
                ServerPlayer p = srv.getPlayerList().getPlayers().get(0);
                job.accept(p.serverLevel(), p);
            });
        }
    }

    private static void shot(String name) {
        Minecraft mc = Minecraft.getInstance();
        Screenshot.grab(mc.gameDirectory, "weapons_3d_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
        Winterworks.LOG.info("weaponshots: {}", name);
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            try {
                mc.getWindow().setWindowed(1280, 720);
            } catch (RuntimeException e) {
                Winterworks.LOG.warn("weaponshots: can't resize the window", e);
            }
            LevelSettings settings = new LevelSettings("winterworks_weaponshots", GameType.CREATIVE, false, Difficulty.EASY,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_weaponshots_" + System.currentTimeMillis(), settings,
                    new WorldOptions(11L, false, false),
                    reg -> reg.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions(),
                    mc.screen);
            return;
        }
        if (mc.player == null || mc.level == null || step >= PLAN.size()) {
            return;
        }
        ticks++;
        mc.gui.getChat().clearMessages(false);
        mc.getToasts().clear();
        if (step < PLAN.size() && ticks - ticksAtStep >= AT.get(step) && frames - framesAtStep >= 3) {
            PLAN.get(step++).run();
            framesAtStep = frames;
            ticksAtStep = ticks;
        }
    }
}
