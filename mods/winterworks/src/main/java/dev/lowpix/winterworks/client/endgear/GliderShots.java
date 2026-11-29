package dev.lowpix.winterworks.client.endgear;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.endgear.EndGlider;
import dev.lowpix.winterworks.endmob.EndBloomBlock;
import dev.lowpix.winterworks.registry.EndBlocks;
import dev.lowpix.winterworks.registry.EndItems;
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
import net.minecraft.core.registries.Registries;
import net.minecraft.network.protocol.game.ServerboundSetCarriedItemPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;

/**
 * Dev-only screenshots of the asteroid glider and the End's round-2 bits (docs/ROUND_2.md 3.3-3.4): with
 * -Dwinterworks.glidershots=true (e.g. in JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a
 * flat world and saves screenshots/winterworks_glider_v2_*.png: the hotbar (the purple charge bar, the bulb, pollen,
 * stew and bloom icons), hang-gliding in a dive with the asteroid trail, the glider red-hot with the heat gauge,
 * faded low-charge wings, and the End Bloom's stages with their pollen at night; then quits. The glider's charge and
 * heat are pinned on the server for each shot.
 */
final class GliderShots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.glidershots");
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    private static boolean created;
    private static int ticks, step, frames, framesAtStep, ticksAtStep, lastAt;
    /** Pinned on the held glider every server tick while >= 0. */
    private static volatile float pinCharge = -1f, pinHeat = -1f;

    private GliderShots() {}

    static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(GliderShots::tick);
        WorldRenderEvents.LAST.register(ctx -> frames++);
        int t = 40;
        at(t, () -> {
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                    "gamerule randomTickSpeed 0", "time set 13800", "difficulty peaceful",
                    "fill -20 -61 -20 20 -61 60 minecraft:end_stone", "tp @s 0.5 -60 0.5 0 0"}) {
                cmd(c);
            }
        });
        // ---- the hotbar: the charge bar and the new icons
        at(t += 10, () -> server((level, p) -> {
            p.getInventory().clearContent();
            ItemStack g = new ItemStack(EndItems.END_GLIDER);
            EndGlider.setCharge(g, EndGlider.MAX_CHARGE * 62 / 100);
            p.getInventory().setItem(0, g);
            p.getInventory().setItem(1, new ItemStack(EndItems.END_BULB, 3));
            p.getInventory().setItem(2, new ItemStack(EndItems.END_POLLEN, 5));
            p.getInventory().setItem(3, new ItemStack(EndItems.STEW_OF_ECLIPSE));
            p.getInventory().setItem(4, new ItemStack(EndBlocks.END_BLOOM, 4));
            ItemStack low = new ItemStack(EndItems.END_GLIDER);
            EndGlider.setCharge(low, EndGlider.MAX_CHARGE * 10 / 100);
            p.getInventory().setItem(5, low);
            p.getInventory().setItem(6, new ItemStack(Items.CHORUS_FRUIT, 12));
            p.getInventory().setItem(7, new ItemStack(Items.BOWL));
        }));
        at(t += 2, () -> select(0));
        at(t += 2, () -> guiScale(4));
        at(t += 20, () -> shot("hotbar"));
        at(t += 2, () -> guiScale(0));

        // ---- hang-gliding in a dive: the asteroid trail
        at(t += 5, () -> {
            server((ow, p) -> {
                ServerLevel level = p.server.overworld();
                level.setDayTime(6000);
                p.setGameMode(GameType.SURVIVAL);
                p.getInventory().setItem(0, new ItemStack(EndItems.END_GLIDER));
                p.teleportTo(level, 0.5, 40, -30.5, 0f, 28f);
            });
            pinCharge = 1f;
            pinHeat = 0f;
        });
        at(t += 2, () -> {
            select(0);
            camera(CameraType.THIRD_PERSON_FRONT);
            look(0f, 28f);
            Minecraft.getInstance().options.keyUse.setDown(true);   // retried until the player is in the air
        });
        at(t += 45, () -> shot("trail_front"));
        at(t += 2, () -> {
            camera(CameraType.THIRD_PERSON_BACK);
            look(0f, 24f);
        });
        at(t += 8, () -> shot("trail_back"));
        // ---- red-hot and the heat gauge
        at(t += 2, () -> {
            pinHeat = 0.9f;
            camera(CameraType.THIRD_PERSON_FRONT);
        });
        at(t += 30, () -> shot("overheat_glow"));
        at(t += 2, () -> camera(CameraType.FIRST_PERSON));
        at(t += 8, () -> shot("overheat_first_person"));
        // ---- low charge: dim, see-through, flickering wings, the fragments drifting apart
        at(t += 2, () -> {
            pinHeat = 0f;
            pinCharge = 0.1f;
            camera(CameraType.THIRD_PERSON_FRONT);
            look(0f, 18f);
        });
        at(t += 14, () -> shot("low_charge"));
        at(t += 2, () -> camera(CameraType.FIRST_PERSON));
        at(t += 6, () -> shot("low_charge_first_person"));
        // ---- overheated for real: it cuts out and you burn
        at(t += 2, () -> {
            pinCharge = -1f;
            pinHeat = -1f;
            camera(CameraType.THIRD_PERSON_FRONT);
            server((level, p) -> {
                ItemStack g = EndGlider.held(p);
                if (!g.isEmpty()) {
                    EndGlider.setHeat(g, 1f);
                    EndGlider.overheat(p, g);
                }
            });
        });
        at(t += 6, () -> shot("overheated"));
        at(t += 2, () -> {
            Minecraft.getInstance().options.keyUse.setDown(false);
            cmd("gamemode creative");
        });
        // ---- the End Bloom's stages on End grass in the End, under an eclipse (so the open ones stay open), shedding pollen
        at(t += 5, () -> cmd("winterworks eclipse start 900"));
        at(t += 2, () -> server((ow, p) -> {
            ServerLevel level = p.server.getLevel(net.minecraft.world.level.Level.END);
            for (int x = 95; x <= 106; x++) {
                for (int z = 100; z <= 112; z++) {
                    level.setBlockAndUpdate(new BlockPos(x, 69, z), net.minecraft.world.level.block.Blocks.END_STONE.defaultBlockState());
                    level.setBlockAndUpdate(new BlockPos(x, 70, z), EndBlocks.END_GRASS_BLOCK.defaultBlockState());
                }
            }
            BlockState bloom = EndBlocks.END_BLOOM.defaultBlockState();
            level.setBlockAndUpdate(new BlockPos(98, 71, 107), bloom.setValue(EndBloomBlock.OPEN, false).setValue(EndBloomBlock.BULB, true));
            level.setBlockAndUpdate(new BlockPos(100, 71, 107), bloom.setValue(EndBloomBlock.OPEN, true).setValue(EndBloomBlock.BULB, true));
            level.setBlockAndUpdate(new BlockPos(102, 71, 107), bloom.setValue(EndBloomBlock.OPEN, true).setValue(EndBloomBlock.BULB, false));
            level.setBlockAndUpdate(new BlockPos(99, 71, 108), bloom.setValue(EndBloomBlock.OPEN, true).setValue(EndBloomBlock.BULB, true));
            level.setBlockAndUpdate(new BlockPos(101, 71, 109), bloom.setValue(EndBloomBlock.OPEN, false).setValue(EndBloomBlock.BULB, true));
            p.clearFire();
            p.getInventory().clearContent();
            p.getAbilities().flying = true;
            p.onUpdateAbilities();
            p.teleportTo(level, 100.5, 71.6, 104.3, 0f, 32f);
        }));
        at(t += 3, () -> {
            camera(CameraType.FIRST_PERSON);
            Minecraft.getInstance().options.hideGui = true;
        });
        at(t += 60, () -> server((ow, p) -> {
            p.setDeltaMovement(net.minecraft.world.phys.Vec3.ZERO);
            p.teleportTo(p.serverLevel(), 100.5, 71.6, 104.3, 0f, 32f);
        }));
        at(t += 40, () -> shot("bloom"));
        at(t += 2, () -> server((ow, p) -> p.teleportTo(p.serverLevel(), 100.5, 71.5, 105.5, 8f, 30f)));
        at(t += 40, () -> shot("bloom_close"));
        at(t += 2, () -> Minecraft.getInstance().options.hideGui = false);

        at(t += 40, () -> Minecraft.getInstance().stop());
    }

    private static void at(int tick, Runnable r) {
        AT.add(tick - lastAt);
        lastAt = tick;
        PLAN.add(r);
    }

    private static void cmd(String c) {
        Minecraft.getInstance().player.connection.sendCommand(c);
    }

    private static void guiScale(int scale) {
        Minecraft mc = Minecraft.getInstance();
        mc.options.guiScale().set(scale);
        mc.resizeDisplay();
    }

    private static void camera(CameraType type) {
        Minecraft.getInstance().options.setCameraType(type);
    }

    private static void look(float yaw, float pitch) {
        LocalPlayer p = Minecraft.getInstance().player;
        p.setYRot(yaw);
        p.setXRot(pitch);
        p.setYHeadRot(yaw);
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
        Screenshot.grab(mc.gameDirectory, "winterworks_glider_v2_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
        Winterworks.LOG.info("glidershots: {} (speed {}, charge {}, heat {})", name,
                String.format("%.3f", mc.player.getDeltaMovement().length()),
                String.format("%.2f", EndGlider.chargeFraction(EndGlider.held(mc.player))),
                String.format("%.2f", EndGlider.heat(EndGlider.held(mc.player))));
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_glidershots", GameType.CREATIVE, false, Difficulty.PEACEFUL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_glidershots_" + System.currentTimeMillis(), settings,
                    new WorldOptions(7L, false, false),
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
        if (pinCharge >= 0f || pinHeat >= 0f) {
            float c = pinCharge, h = pinHeat;
            server((level, p) -> {
                ItemStack g = EndGlider.held(p);
                if (!g.isEmpty()) {
                    if (c >= 0f) {
                        EndGlider.setCharge(g, Math.round(c * EndGlider.MAX_CHARGE));
                    }
                    if (h >= 0f) {
                        EndGlider.setHeat(g, h);
                    }
                }
            });
        }
        if (step < PLAN.size() && ticks - ticksAtStep >= AT.get(step) && frames - framesAtStep >= 3) {
            PLAN.get(step++).run();
            framesAtStep = frames;
            ticksAtStep = ticks;
        }
    }
}
