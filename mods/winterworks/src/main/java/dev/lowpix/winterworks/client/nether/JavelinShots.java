package dev.lowpix.winterworks.client.nether;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.nether.Javelin;
import dev.lowpix.winterworks.nether.SoulHeat;
import dev.lowpix.winterworks.nether.ThrownJavelin;
import dev.lowpix.winterworks.nether.WitheredCommander;
import dev.lowpix.winterworks.registry.WWEntities;
import dev.lowpix.winterworks.registry.WWItems;
import java.util.ArrayList;
import java.util.List;
import java.util.function.BiConsumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ServerboundSetCarriedItemPacket;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.decoration.ItemFrame;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.EnchantmentMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.Vec3;

/**
 * Dev-only screenshots of the Withered Javelin (docs/FIXES_0_4.md "The Withered Javelin"): with
 * -Dwinterworks.javelinshots=true (in JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a flat
 * world and shoots, into screenshots/javelin_*.png: the javelin held (first and third person, charged), its icons in
 * the hotbar beside a vanilla trident, a throw in flight on its soul-fire trail, a three-stack burst, a Skewer pin, the
 * recall chain, the plunge's shockwave, the enchanting table offering its enchantments and the Withered Commander
 * dropping its spearhead. Slow tick rates catch the fast moments. Then it quits.
 *
 * <p>With -Dwinterworks.javelinshots.v2=true instead, a short session for the javelin's own model (round 3), into
 * screenshots/javelin_v2_*.png: the icons in the hotbar, held in first person cold and with three stacks of Soul Heat,
 * held in third person, a throw in flight, and the javelin in item frames, dropped and stuck in the ground at night.
 */
final class JavelinShots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.javelinshots");
    private static final boolean V2 = Boolean.getBoolean("winterworks.javelinshots.v2");
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    private static int lastAt, ticks, frames, step, ticksAtStep, framesAtStep;
    private static boolean created;

    private JavelinShots() {}

    static void init() {
        if (!ENABLED && !V2) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(JavelinShots::tick);
        WorldRenderEvents.LAST.register(ctx -> frames++);
        int t = 40;
        at(t, JavelinShots::yard);
        if (V2) {
            v2(t);
            return;
        }
        // 1. held: the icons in the hotbar beside a vanilla trident, first person, a hot one, charged
        at(t += 10, () -> server((level, p) -> {
            p.getInventory().clearContent();
            p.getInventory().setItem(0, new ItemStack(WWItems.WITHERED_JAVELIN));
            for (int s = 1; s <= 3; s++) {
                ItemStack hot = new ItemStack(WWItems.WITHERED_JAVELIN);
                hot.set(Javelin.SOUL_HEAT, new SoulHeat(s, Long.MAX_VALUE / 2));
                p.getInventory().setItem(s, hot);
            }
            p.getInventory().setItem(4, new ItemStack(WWItems.WITHERED_SPEARHEAD));
            p.getInventory().setItem(5, new ItemStack(WWItems.GILDED_BINDING));
            p.getInventory().setItem(6, new ItemStack(Items.TRIDENT));
            p.getInventory().setItem(7, new ItemStack(Items.BLAZE_ROD));
            p.getInventory().setItem(8, new ItemStack(Items.MACE));
        }));
        at(t += 5, () -> select(0));
        at(t += 30, () -> shot("hotbar_icons"));
        at(t += 2, () -> select(3));
        at(t += 15, () -> shot("held_first_person_hot"));
        at(t += 2, () -> Minecraft.getInstance().options.keyUse.setDown(true));
        at(t += 24, () -> shot("charged_first_person"));
        at(t += 2, () -> {
            camera(CameraType.THIRD_PERSON_FRONT);
            Minecraft.getInstance().options.fov().set(45);
            look(-150f, 12f, -40f);
        });
        at(t += 20, () -> shot("charged_third_person"));
        at(t += 2, () -> Minecraft.getInstance().options.keyUse.setDown(false));
        at(t += 2, () -> {
            select(0);
            look(-150f, 12f, -40f);
        });
        at(t += 25, () -> shot("held_third_person"));
        // 2. a throw in flight, on its soul-fire trail (a quarter speed), seen from behind the shoulder
        at(t += 2, () -> {
            camera(CameraType.FIRST_PERSON);
            Minecraft.getInstance().options.fov().set(70);
            Minecraft.getInstance().options.hideGui = true;
            look(0f, -2f);
            select(3);
        });
        at(t += 10, () -> cmd("tick rate 4"));
        at(t += 2, () -> server((level, p) -> Javelin.throwJavelin(level, p, p.getMainHandItem(), 1f, false)));
        at(t += 3, () -> shot("thrown_trail"));
        at(t += 4, () -> shot("thrown_trail_far"));
        at(t += 2, () -> cmd("tick rate 20"));
        // 3. a three-stack burst among husks
        at(t += 30, () -> server((level, p) -> {
            killAll(level);
            for (int i = 0; i < 5; i++) {
                Mob z = EntityType.HUSK.create(level);
                z.moveTo(-1.5 + (i % 3) * 1.6, -60, 12.5 + (i / 3) * 1.8, 180f, 0f);
                z.setNoAi(true);
                level.addFreshEntity(z);
            }
            ItemStack hot = new ItemStack(WWItems.WITHERED_JAVELIN);
            hot.set(Javelin.SOUL_HEAT, new SoulHeat(3, level.getGameTime() + 400));
            p.getInventory().setItem(p.getInventory().selected, hot);
            p.teleportTo(level, 0.5, -60, 2.5, 0f, 12f);
        }));
        at(t += 20, () -> cmd("tick rate 5"));
        at(t += 2, () -> server((level, p) -> Javelin.throwJavelin(level, p, p.getMainHandItem(), 1f, true)));
        for (int k = 0; k < 4; k++) {
            int kk = k;
            at(t += 2, () -> shot("burst_" + kk));
        }
        at(t += 2, () -> cmd("tick rate 20"));
        // 4. the recall chain: a javelin stuck in the wall, pulled home through a husk
        at(t += 40, () -> server((level, p) -> {
            killAll(level);
            Mob z = EntityType.HUSK.create(level);
            z.moveTo(0.5, -60, 16.5, 180f, 0f);
            z.setNoAi(true);
            level.addFreshEntity(z);
            ThrownJavelin j = new ThrownJavelin(level, p, new ItemStack(WWItems.WITHERED_JAVELIN));
            j.moveTo(1.2, -58.6, 27.6, 0f, 0f);
            j.setDeltaMovement(0, 0, 1.5);
            level.addFreshEntity(j);
            p.getInventory().setItem(p.getInventory().selected, ItemStack.EMPTY);
            p.teleportTo(level, 0.5, -60, 4.5, 0f, 4f);
        }));
        at(t += 30, () -> {
            camera(CameraType.THIRD_PERSON_BACK);
            look(-20f, 10f);
            cmd("tick rate 4");
        });
        at(t += 5, () -> server((level, p) -> Javelin.recall(p)));
        for (int k = 0; k < 3; k++) {
            int kk = k;
            at(t += 3, () -> shot("recall_chain_" + kk));
        }
        at(t += 2, () -> cmd("tick rate 20"));
        // 5. the plunge: from high over a pack of husks, straight down, the shockwave
        at(t += 40, () -> server((level, p) -> {
            killAll(level);
            for (int i = 0; i < 6; i++) {
                Mob z = EntityType.HUSK.create(level);
                double a = i * Math.PI / 3;
                z.moveTo(0.5 + Math.cos(a) * 2.6, -60, 10.5 + Math.sin(a) * 2.6, 0f, 0f);
                z.setNoAi(true);
                level.addFreshEntity(z);
            }
            p.getInventory().setItem(p.getInventory().selected, new ItemStack(WWItems.WITHERED_JAVELIN));
            p.teleportTo(level, 0.5, -46, 10.5, 0f, 90f);
            p.getAbilities().flying = true;
            p.onUpdateAbilities();
        }));
        at(t += 2, () -> {
            camera(CameraType.THIRD_PERSON_BACK);
            look(0f, 90f);
        });
        at(t += 8, () -> cmd("tick rate 6"));
        at(t += 1, () -> server((level, p) -> {
            p.setGameMode(GameType.SURVIVAL);   // out of the air: falling
            p.setInvulnerable(true);
            Javelin.throwJavelin(level, p, p.getMainHandItem(), 1f, true);
        }));
        at(t += 2, () -> shot("plunge_fall"));
        for (int k = 0; k < 8; k++) {
            int kk = k;
            at(t += 2, () -> {
                look(0f, 35f);
                shot("plunge_" + kk);
            });
        }
        at(t += 2, () -> cmd("tick rate 20"));
        // 6. the enchanting table offering the javelin's enchantments
        at(t += 30, () -> server((level, p) -> {
            killAll(level);
            p.setGameMode(GameType.CREATIVE);
            BlockPos table = BlockPos.containing(0.5, -60, 6.5);
            level.setBlock(table, net.minecraft.world.level.block.Blocks.ENCHANTING_TABLE.defaultBlockState(), 3);
            for (int dx = -2; dx <= 2; dx++) {
                for (int dz = -2; dz <= 2; dz++) {
                    if (Math.abs(dx) == 2 || Math.abs(dz) == 2) {
                        if (dz != -2 || dx == -2 || dx == 2) {
                            level.setBlock(table.offset(dx, 0, dz), net.minecraft.world.level.block.Blocks.BOOKSHELF.defaultBlockState(), 3);
                            level.setBlock(table.offset(dx, 1, dz), net.minecraft.world.level.block.Blocks.BOOKSHELF.defaultBlockState(), 3);
                        }
                    }
                }
            }
            p.teleportTo(level, 0.5, -60, 3.6, 0f, 30f);
        }));
        at(t += 20, () -> {
            camera(CameraType.FIRST_PERSON);
            Minecraft.getInstance().options.hideGui = false;
        });
        at(t += 5, () -> server((level, p) -> {
            BlockPos table = BlockPos.containing(0.5, -60, 6.5);
            p.openMenu(new SimpleMenuProvider((id, inv, pl) -> new EnchantmentMenu(id, inv, ContainerLevelAccess.create(level, table)),
                    Component.translatable("container.enchant")));
            if (p.containerMenu instanceof EnchantmentMenu menu) {
                menu.getSlot(1).set(new ItemStack(Items.LAPIS_LAZULI, 64));
                p.giveExperienceLevels(100);
                for (int tries = 0; tries < 60; tries++) {   // until the top offer is one of the javelin's own
                    menu.getSlot(0).set(new ItemStack(WWItems.WITHERED_JAVELIN));
                    menu.slotsChanged(menu.getSlot(0).container);
                    if (ours(level, menu.enchantClue[2]) && ours(level, menu.enchantClue[1])) {
                        break;
                    }
                    p.onEnchantmentPerformed(ItemStack.EMPTY, 0);   // a new seed
                }
                menu.broadcastChanges();
            }
        }));
        at(t += 25, () -> hover(0.62, 0.40));
        at(t += 10, () -> shot("enchanting_table"));
        at(t += 2, () -> hover(0.62, 0.29));
        at(t += 10, () -> shot("enchanting_table_2"));
        at(t += 2, () -> {
            Minecraft.getInstance().player.closeContainer();
            Minecraft.getInstance().options.hideGui = true;
        });
        // 7. the Withered Commander falls and drops its spearhead
        at(t += 10, () -> server((level, p) -> {
            killAll(level);
            WitheredCommander c = WWEntities.WITHERED_COMMANDER.create(level);
            c.moveTo(0.5, -60, 14.5, 180f, 0f);
            c.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(WWItems.WITHERED_JAVELIN));
            c.setNoAi(true);
            level.addFreshEntity(c);
            p.teleportTo(level, 0.5, -60, 9.0, 0f, 25f);
        }));
        at(t += 30, () -> server((level, p) -> {
            for (WitheredCommander c : level.getEntitiesOfClass(WitheredCommander.class, p.getBoundingBox().inflate(20))) {
                c.hurt(level.damageSources().playerAttack(p), 5000f);
            }
        }));
        at(t += 70, () -> shot("commander_drop"));
        at(t += 2, () -> server((level, p) -> p.teleportTo(level, 0.5, -60, 12.2, 0f, 55f)));
        at(t += 20, () -> shot("commander_drop_close"));
        at(t += 5, () -> Minecraft.getInstance().stop());
    }

    /** A nether-ish yard: blackstone and soul soil, a blackstone-brick wall, soul lanterns; night, no mobs. */
    private static void yard() {
        Minecraft mc = Minecraft.getInstance();
        mc.options.renderDistance().set(6);
        mc.options.simulationDistance().set(5);
        mc.options.bobView().set(false);
        for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                "gamerule sendCommandFeedback false", "gamerule doImmediateRespawn true", "time set 13000", "weather clear",
                "difficulty easy",
                // a nether-ish yard: blackstone and soul soil, a basalt wall, soul lanterns
                "fill -14 -61 -8 14 -61 30 minecraft:blackstone", "fill -4 -61 -8 4 -61 30 minecraft:soul_soil",
                "fill -14 -60 28 14 -55 28 minecraft:polished_blackstone_bricks",
                "fill -14 -54 28 14 -54 28 minecraft:polished_blackstone_brick_slab",
                "setblock -6 -60 26 minecraft:soul_lantern", "setblock 6 -60 26 minecraft:soul_lantern",
                "setblock -10 -60 6 minecraft:soul_lantern", "setblock 10 -60 6 minecraft:soul_lantern",
                "tp @s 0.5 -60 0.5 0 5"}) {
            cmd(c);
        }
    }

    /** The round-3 model: the hotbar, held (first person cold and hot, third person), thrown, framed and on the ground. */
    private static void v2(int t) {
        at(t += 10, () -> server((level, p) -> {
            p.getInventory().clearContent();
            p.getInventory().setItem(0, new ItemStack(WWItems.WITHERED_JAVELIN));
            for (int s = 1; s <= 3; s++) {
                p.getInventory().setItem(s, hot(s));
            }
            p.getInventory().setItem(4, new ItemStack(WWItems.WITHERED_SPEARHEAD));
            p.getInventory().setItem(5, new ItemStack(WWItems.GILDED_BINDING));
            p.getInventory().setItem(6, new ItemStack(Items.TRIDENT));
            p.getInventory().setItem(7, new ItemStack(Items.BLAZE_ROD));
            p.getInventory().setItem(8, new ItemStack(Items.MACE));
        }));
        at(t += 5, () -> select(0));
        at(t += 30, () -> shot("v2_hotbar"));
        at(t += 2, () -> select(3));
        at(t += 20, () -> shot("v2_held_first_person_hot"));
        at(t += 2, () -> {
            Minecraft.getInstance().options.hideGui = true;   // (it hides the first-person hand too)
            select(0);
            camera(CameraType.THIRD_PERSON_FRONT);
            Minecraft.getInstance().options.fov().set(40);
            look(-150f, 12f, -40f);
        });
        at(t += 25, () -> shot("v2_held_third_person"));
        at(t += 2, () -> {
            select(3);
            look(-120f, 8f, -40f);
        });
        at(t += 20, () -> shot("v2_held_third_person_hot"));
        // two javelins in flight across the yard, seen from the side (a cold one, and one hot with three stacks), slowed
        at(t += 2, () -> {
            camera(CameraType.FIRST_PERSON);
            Minecraft.getInstance().options.fov().set(50);
            look(0f, 6f);
        });
        at(t += 10, () -> cmd("tick rate 2"));
        at(t += 2, () -> server((level, p) -> {
            p.teleportTo(level, 0.5, -60, 0.5, 0f, 6f);
            for (int i = 0; i < 2; i++) {
                ThrownJavelin j = new ThrownJavelin(level, p, i == 0 ? new ItemStack(WWItems.WITHERED_JAVELIN) : hot(3));
                j.moveTo(2.6 + 0.8 * i, -58.1 - 0.9 * i, 5.0 + 0.6 * i, 0f, 0f);
                j.setDeltaMovement(-0.6, 0.04, 0.0);
                level.addFreshEntity(j);
            }
        }));
        at(t += 3, () -> shot("v2_thrown"));
        at(t += 2, () -> shot("v2_thrown_2"));
        at(t += 2, () -> cmd("tick rate 20"));
        // in item frames on the wall (cold, hot, turned), one dropped and one stuck in the ground before them
        at(t += 30, () -> server((level, p) -> {
            killAll(level);
            for (int i = 0; i < 3; i++) {
                ItemFrame frame = new ItemFrame(level, new BlockPos(-1 + i, -58, 27), Direction.NORTH);
                frame.setItem(i == 1 ? hot(3) : new ItemStack(WWItems.WITHERED_JAVELIN));
                frame.setRotation(i == 2 ? 1 : 0);
                level.addFreshEntity(frame);
            }
            ItemEntity drop = new ItemEntity(level, -0.6, -59.9, 24.2, new ItemStack(WWItems.WITHERED_JAVELIN));
            drop.setPickUpDelay(32767);
            drop.setDeltaMovement(0, 0, 0);
            level.addFreshEntity(drop);
            ThrownJavelin stuck = new ThrownJavelin(level, p, new ItemStack(WWItems.WITHERED_JAVELIN));
            stuck.moveTo(1.9, -58.6, 24.6, 0f, 0f);
            stuck.setDeltaMovement(0.15, -1.2, 0.25);
            level.addFreshEntity(stuck);
            p.getInventory().setItem(p.getInventory().selected, ItemStack.EMPTY);
            p.teleportTo(level, 0.5, -60, 21.6, 0f, 4f);
        }));
        at(t += 40, () -> shot("v2_frames_and_ground"));
        at(t += 5, () -> Minecraft.getInstance().stop());
    }

    private static ItemStack hot(int stacks) {
        ItemStack hot = new ItemStack(WWItems.WITHERED_JAVELIN);
        hot.set(Javelin.SOUL_HEAT, new SoulHeat(stacks, Long.MAX_VALUE / 2));
        return hot;
    }

    private static boolean ours(ServerLevel level, int clue) {
        if (clue < 0) {
            return false;
        }
        Holder<Enchantment> e = level.registryAccess().registryOrThrow(Registries.ENCHANTMENT).asHolderIdMap().byId(clue);
        return e != null && e.unwrapKey().map(ResourceKey::location).map(l -> l.getNamespace().equals(Winterworks.MOD_ID)).orElse(false);
    }

    /** Moves the cursor to a fraction of the window, so the screen's tooltips show there. */
    private static void hover(double fx, double fy) {
        Minecraft mc = Minecraft.getInstance();
        long w = mc.getWindow().getWindow();
        org.lwjgl.glfw.GLFW.glfwSetCursorPos(w, mc.getWindow().getScreenWidth() * fx, mc.getWindow().getScreenHeight() * fy);
    }

    private static void killAll(ServerLevel level) {
        List<net.minecraft.world.entity.Entity> doomed = new ArrayList<>();   // not while iterating the level's entities
        for (var e : level.getAllEntities()) {
            if (e != null && !(e instanceof ServerPlayer) && e.isAlive()) {
                doomed.add(e);
            }
        }
        doomed.forEach(net.minecraft.world.entity.Entity::discard);
    }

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
        Screenshot.grab(mc.gameDirectory, "javelin_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
        Winterworks.LOG.info("javelinshots: {}", name);
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            try {
                mc.getWindow().setWindowed(1280, 720);
            } catch (RuntimeException e) {
                Winterworks.LOG.warn("javelinshots: can't resize the window", e);
            }
            LevelSettings settings = new LevelSettings("winterworks_javelinshots", GameType.CREATIVE, false, Difficulty.EASY,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_javelinshots_" + System.currentTimeMillis(), settings,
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
