package dev.lowpix.winterworks.client.endmob;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.endboss.Monolith;
import dev.lowpix.winterworks.endboss.MonolithHand;
import dev.lowpix.winterworks.endmob.MonolithBrute;
import dev.lowpix.winterworks.endmob.Obolisk;
import dev.lowpix.winterworks.registry.EndEntities;
import dev.lowpix.winterworks.registry.EndItems;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.boss.enderdragon.EnderDragon;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * Dev-only screenshots of the Monolith Brute and the Monolith Bulwark (docs/END_UPDATE.md section 18): with
 * -Dwinterworks.bruteshots=true (in JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a fresh
 * world, goes to the End and saves screenshots/winterworks_brute_*.png in the End's normal light: the Brute idle, in its
 * guard and slamming, then the Bulwark in first person idle, raised, taking a blow and releasing its shockwave. Then
 * it quits.
 */
final class BruteShots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.bruteshots");
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    private static final List<String> PENDING = new ArrayList<>();
    private static final List<Integer> PENDING_FRAME = new ArrayList<>();
    private static boolean created, stopWhenDone;
    private static int ticks, step;
    private static volatile int frames, settleUntil;
    private static volatile Vec3 tower = new Vec3(64.5, 64, 64.5), mono = new Vec3(64.5, 129, 64.5);

    private BruteShots() {}

    static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(BruteShots::tick);
        ServerTickEvents.END_SERVER_TICK.register(BruteShots::serverTick);
        WorldRenderEvents.END.register(ctx -> frames++);
        int t = 40;
        at(t, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.options.renderDistance().set(6);
            mc.options.hideGui = true;
            mc.getWindow().setWindowed(1280, 720);
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                    "difficulty normal", "gamemode spectator"}) {
                cmd(c);
            }
        });
        at(t += 10, () -> server(srv -> player(srv).teleportTo(end(srv), 22.5, 90, -12.5, 0f, 0f)));
        at(t += 120, () -> server(srv -> {   // a spot on the main island, clear of the dragon
            ServerLevel end = end(srv);
            for (EnderDragon d : end.getDragons()) {
                d.discard();
            }
            mono = new Vec3(22.5, ground(end, 22, -13), -12.5);   // open ground between the portal and the pillars
            Winterworks.LOG.info("bruteshots: at {}", mono);
            MonolithBrute b = brute(end, mono, 0f);   // facing south (+z), the camera before it
            look(srv, mono.add(2.0, 2.8, 6.0), mono.add(0, 2.0, 0));
        }));
        at(t += 60, () -> shot("idle"));
        at(t += 2, () -> server(srv -> {
            MonolithBrute b = theBrute(end(srv));
            if (b != null) {
                b.holdGuard(400);
            }
        }));
        at(t += 30, () -> shot("guard"));
        at(t += 2, () -> server(srv -> {
            MonolithBrute b = theBrute(end(srv));
            if (b != null) {
                b.holdActions(1000);
                b.startSlam();
            }
        }));
        at(t += MonolithBrute.SLAM_HIT + 3, () -> shot("slam"));   // the flash, the cracks, the shockwave
        // ---- the Bulwark in first person: idle, raised, taking a blow, the shockwave
        at(t += 40, () -> server(srv -> {
            ServerLevel end = end(srv);
            MonolithBrute b = theBrute(end);
            if (b != null) {
                b.discard();
            }
            ServerPlayer p = player(srv);
            p.setGameMode(GameType.SURVIVAL);
            p.getInventory().clearContent();
            ItemStack bulwark = new ItemStack(EndItems.MONOLITH_BULWARK);
            bulwark.set(net.minecraft.core.component.DataComponents.UNBREAKABLE, new net.minecraft.world.item.component.Unbreakable(false));
            p.setItemInHand(InteractionHand.MAIN_HAND, bulwark);   // unbreakable: no re-equip bob when a blow chips it
            p.teleportTo(end, mono.x, mono.y, mono.z, 0f, 5f);
        }));
        at(t += 10, () -> {
            Minecraft.getInstance().options.setCameraType(CameraType.FIRST_PERSON);
            Minecraft.getInstance().options.hideGui = false;   // F1 hides the hand too
            var lp = Minecraft.getInstance().player;
            lp.setYRot(0f);
            lp.setXRot(5f);
        });
        at(t += 30, () -> shot("bulwark_fp_idle"));
        at(t += 2, () -> Minecraft.getInstance().options.keyUse.setDown(true));
        at(t += 14, () -> shot("bulwark_fp_blocking"));
        at(t += 2, () -> server(srv -> {   // a blow on the raised shield
            ServerLevel end = end(srv);
            ServerPlayer p = player(srv);
            Zombie z = EntityType.ZOMBIE.create(end);
            z.moveTo(mono.x, mono.y, mono.z + 2.0, 180f, 0f);
            z.setNoAi(true);
            end.addFreshEntity(z);
            p.hurt(end.damageSources().mobAttack(z), 4f);
            z.discard();
        }));
        at(t += 3, () -> shot("bulwark_fp_hit"));
        at(t += 20, () -> Minecraft.getInstance().options.keyUse.setDown(false));
        at(t += 10, () -> Minecraft.getInstance().options.keyShift.setDown(true));
        at(t += 4, () -> Minecraft.getInstance().options.keyUse.setDown(true));
        at(t += 4, () -> shot("bulwark_fp_shockwave"));
        at(t += 10, () -> {
            Minecraft.getInstance().options.keyUse.setDown(false);
            Minecraft.getInstance().options.keyShift.setDown(false);
        });
        at(t += 10, () -> stopWhenDone = true);
    }

    private static MonolithBrute brute(ServerLevel end, Vec3 at, float yaw) {
        MonolithBrute b = EndEntities.MONOLITH_BRUTE.create(end);
        b.moveTo(at.x, at.y, at.z, yaw, 0f);
        b.setYHeadRot(yaw);
        b.yBodyRot = yaw;
        b.setNoAi(true);
        b.setPersistenceRequired();
        b.holdActions(100000);
        end.addFreshEntity(b);
        return b;
    }

    @Nullable
    private static MonolithBrute theBrute(ServerLevel end) {
        List<MonolithBrute> bs = end.getEntitiesOfClass(MonolithBrute.class, new AABB(mono, mono).inflate(30), MonolithBrute::isAlive);
        return bs.isEmpty() ? null : bs.get(0);
    }

    private static void clear(ServerLevel end) {
        end.getEntities(EntityType.VILLAGER, v -> true).forEach(v -> v.discard());
        end.getEntitiesOfClass(MonolithHand.class, new AABB(mono, mono).inflate(30)).forEach(h -> h.discard());
        end.getEntitiesOfClass(Obolisk.class, new AABB(mono, mono).inflate(30)).forEach(o -> o.discard());
    }

    private static Villager villager(ServerLevel end, Vec3 at) {
        Villager v = EntityType.VILLAGER.create(end);
        v.moveTo(at.x, at.y, at.z, 0f, 0f);
        v.setNoAi(true);
        v.setPersistenceRequired();
        end.addFreshEntity(v);
        return v;
    }

    private static ServerLevel end(MinecraftServer srv) {
        return srv.getLevel(Level.END);
    }

    private static ServerPlayer player(MinecraftServer srv) {
        return srv.getPlayerList().getPlayers().get(0);
    }

    private static int ground(ServerLevel end, int x, int z) {
        end.getChunk(x >> 4, z >> 4);
        return end.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, new BlockPos(x, 0, z)).getY();
    }

    private static void look(MinecraftServer srv, Vec3 from, Vec3 at) {
        Vec3 d = at.subtract(from);
        float yaw = (float) (Mth.atan2(d.z, d.x) * Mth.RAD_TO_DEG) - 90f;
        float pitch = (float) -(Mth.atan2(d.y, Math.sqrt(d.x * d.x + d.z * d.z)) * Mth.RAD_TO_DEG);
        settleUntil = frames + 3;
        player(srv).teleportTo(end(srv), from.x, from.y - 1.62, from.z, yaw, pitch);
    }

    @Nullable
    private static Monolith monolith(ServerLevel end) {
        List<Monolith> ms = end.getEntitiesOfClass(Monolith.class, new AABB(tower, tower).inflate(30, 100, 30), Monolith::isAlive);
        return ms.isEmpty() ? null : ms.get(0);
    }

    private static void at(int tick, Runnable r) {
        AT.add(tick);
        PLAN.add(r);
    }

    private static void cmd(String c) {
        Minecraft.getInstance().player.connection.sendCommand(c);
    }

    private static void server(Consumer<MinecraftServer> job) {
        var srv = Minecraft.getInstance().getSingleplayerServer();
        if (srv != null) {
            srv.execute(() -> job.accept(srv));
        }
    }

    private static void shot(String name) {
        PENDING.add(name);
        PENDING_FRAME.add(frames + 1);
    }

    private static void takeShots(Minecraft mc) {
        while (!PENDING.isEmpty() && frames >= PENDING_FRAME.get(0)) {
            String name = PENDING.remove(0);
            PENDING_FRAME.remove(0);
            Screenshot.grab(mc.gameDirectory, "winterworks_brute_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
            Winterworks.LOG.info("bruteshots: {}", name);
        }
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_bruteshots", GameType.CREATIVE, false, Difficulty.NORMAL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_bruteshots_" + System.currentTimeMillis(), settings,
                    new WorldOptions(20261129L, false, false),
                    reg -> reg.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.NORMAL).value().createWorldDimensions(),
                    mc.screen);
            return;
        }
        if (mc.player != null) {
            mc.gui.getChat().clearMessages(false);
            mc.getToasts().clear();
            takeShots(mc);
            if (stopWhenDone && PENDING.isEmpty()) {
                mc.stop();
            }
        }
    }

    private static void serverTick(MinecraftServer srv) {
        if (srv.getPlayerList().getPlayers().isEmpty() || step >= PLAN.size()) {
            return;
        }
        if (frames < settleUntil) {
            return;
        }
        ticks++;
        while (step < PLAN.size() && ticks >= AT.get(step)) {
            Minecraft.getInstance().execute(PLAN.get(step++));
        }
    }
}
