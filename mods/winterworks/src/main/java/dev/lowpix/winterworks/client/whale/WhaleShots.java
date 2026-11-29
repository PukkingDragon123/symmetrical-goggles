package dev.lowpix.winterworks.client.whale;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.registry.OceanBlocks;
import dev.lowpix.winterworks.registry.OceanEntities;
import dev.lowpix.winterworks.whale.Whale;
import dev.lowpix.winterworks.whale.WhaleBelly;
import dev.lowpix.winterworks.whale.WhaleDeck;
import dev.lowpix.winterworks.whale.WhaleDeckActions;
import dev.lowpix.winterworks.whale.WhaleSpawns;
import dev.lowpix.winterworks.whale.WhaleSpecies;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.function.Consumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.Difficulty;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.flat.FlatLayerInfo;
import net.minecraft.world.level.levelgen.flat.FlatLevelGeneratorSettings;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Dev-only screenshots of the whale (docs/screenshots/whale_*.png): with -Dwinterworks.whaleshots=true (and
 * -Dwinterworks.ocean=true) in JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run, the client makes a flat world
 * of deep sea (sand under 50 blocks of water), and shoots: the pod with a calf, the colour variants, a white whale,
 * the player standing on a swimming whale's deck, a house built on a deck, a deck cannon's shot, and the belly. Then it
 * quits. -Dwinterworks.whaleshots.only=a,b limits the scenes by name prefix.
 */
final class WhaleShots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.whaleshots");
    private static final String ONLY = System.getProperty("winterworks.whaleshots.only", "");
    /** The water's top (blocks below it are water down to the sand). */
    static final double SURFACE = -5;
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    private static final List<String> PENDING = new ArrayList<>();
    private static final List<Integer> PENDING_FRAME = new ArrayList<>();
    private static boolean created, stopWhenDone;
    private static int ticks, step, t;
    private static volatile int frames, settleUntil;

    private WhaleShots() {}

    private static boolean wanted(String scene) {
        if (ONLY.isEmpty()) {
            return true;
        }
        for (String s : ONLY.split(",")) {
            if (scene.startsWith(s.trim())) {
                return true;
            }
        }
        return false;
    }

    static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(WhaleShots::tick);
        ServerTickEvents.END_SERVER_TICK.register(WhaleShots::serverTick);
        WorldRenderEvents.END.register(ctx -> frames++);
        t = 40;
        at(0, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.options.renderDistance().set(8);
            mc.options.hideGui = true;
            mc.getWindow().setWindowed(1280, 720);
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                    "gamerule randomTickSpeed 0", "time set 5000", "weather clear", "difficulty peaceful", "gamemode spectator"}) {
                cmd(c);
            }
        });
        if (wanted("pod")) {
            pod();
        }
        if (wanted("variants")) {
            variants();
        }
        if (wanted("white")) {
            white();
        }
        if (wanted("deck")) {
            deckAtSea();
            deckBuild();
        }
        if (wanted("cannon")) {
            cannon();
        }
        if (wanted("belly")) {
            belly();
        }
        at(5, () -> stopWhenDone = true);
    }

    // ------------------------------------------------------------------------------------------ scenes

    private static Whale whale(ServerLevel l, Vec3 at, float yaw, int variant, boolean calf) {
        Whale w = OceanEntities.WHALE.create(l);
        w.setVariant(variant);
        w.setCalf(calf);
        w.moveTo(at.x, at.y, at.z, yaw, 0f);
        w.setYBodyRot(yaw);
        w.setYHeadRot(yaw);
        w.setNoAi(true);
        w.setPersistenceRequired();
        l.addFreshEntity(w);
        return w;
    }

    private static Vec3 fwd(float yaw) {
        return new Vec3(-Mth.sin(yaw * Mth.DEG_TO_RAD), 0, Mth.cos(yaw * Mth.DEG_TO_RAD));
    }

    private static void pod() {
        Vec3 c = new Vec3(0.5, 0, 0.5);
        at(10, () -> server(srv -> look(srv, c.add(30, 14, 30), c)));
        at(80, () -> server(srv -> {
            ServerLevel l = srv.overworld();
            clear(l);
            float yaw = 210f;
            Whale mom = whale(l, c.add(0, surfaceY(WhaleSpecies.BLUE), 0), yaw, Whale.SLATE, false);
            Whale calf = WhaleSpawns.spawnCalf(l, mom);
            calf.setNoAi(true);
            calf.setPersistenceRequired();
            calf.moveTo(calf.getX(), SURFACE + 0.05 - calf.shape().maxY + 0.1, calf.getZ(), yaw, 0f);
            l.addFreshEntity(calf);
            mom.setDeltaMovement(fwd(yaw).scale(0.08));
            calf.setDeltaMovement(fwd(yaw).scale(0.08));
            Winterworks.LOG.info("whaleshots: calf at {} (mother at {})", calf.position(), mom.position());
            look(srv, mom.frame().toWorld(34, 9, -4), mom.frame().toWorld(6, 2, 0));
        }));
        at(60, () -> server(srv -> {
            for (Whale w : whales(srv.overworld())) {
                w.spout(srv.overworld());
            }
        }));
        at(17, () -> shot("pod"));
        // and from under the water, by the calf
        at(10, () -> server(srv -> {
            List<Whale> ws = whales(srv.overworld());
            Whale mom = ws.stream().filter(w -> !w.isCalf()).findFirst().orElse(null);
            if (mom != null) {
                nightVision(srv);
                look(srv, mom.frame().toWorld(26, -2.5, -2), mom.frame().toWorld(5, 1.5, 0));
            }
        }));
        at(30, () -> shot("pod_underwater"));
    }

    private static void variants() {
        Vec3 c = new Vec3(200.5, 0, 0.5);
        at(10, () -> server(srv -> look(srv, c.add(0, -18, 50), c.add(0, -24, 0))));
        at(80, () -> server(srv -> {
            ServerLevel l = srv.overworld();
            clear(l);
            nightVision(srv);
            for (int v = 0; v < 4; v++) {
                whale(l, c.add(4, -16 - v * 8.5, 0), 270f, v, false);
            }
            whale(l, c.add(-20, -14, 8), 270f, Whale.WHITE, true);
            look(srv, c.add(-2, -24, 50), c.add(-2, -27, 0));
        }));
        at(40, () -> shot("variants"));
    }

    private static void white() {
        Vec3 c = new Vec3(400.5, 0, 0.5);
        at(10, () -> server(srv -> look(srv, c.add(20, 4, 20), c)));
        at(80, () -> server(srv -> {
            ServerLevel l = srv.overworld();
            clear(l);
            noNightVision(srv);
            float yaw = 135f;
            Whale w = whale(l, c.add(0, surfaceY(WhaleSpecies.BLUE), 0), yaw, Whale.WHITE, false);
            w.setDeltaMovement(fwd(yaw).scale(0.06));
            Whale calf = WhaleSpawns.spawnCalf(l, w);
            calf.setNoAi(true);
            calf.moveTo(calf.getX(), SURFACE + 0.05 - calf.shape().maxY + 0.1, calf.getZ(), yaw, 0f);
            calf.setDeltaMovement(fwd(yaw).scale(0.06));
            l.addFreshEntity(calf);
            look(srv, w.frame().toWorld(-22, 8, 16), w.frame().toWorld(0, 2, 2));
        }));
        at(52, () -> server(srv -> whales(srv.overworld()).forEach(w -> w.spout(srv.overworld()))));
        at(16, () -> shot("white"));
    }

    /** The player standing on a whale's back as it swims at the surface (third person). */
    private static void deckAtSea() {
        Vec3 c = new Vec3(600.5, 0, 0.5);
        at(10, () -> server(srv -> look(srv, c.add(10, 10, 10), c)));
        at(80, () -> server(srv -> {
            ServerLevel l = srv.overworld();
            clear(l);
            noNightVision(srv);
            float yaw = 90f;
            Whale w = whale(l, c.add(0, surfaceY(WhaleSpecies.BLUE), 0), yaw, Whale.BLUE, false);
            WhaleDeckActions.place(w, 1, 0, 19, Blocks.BARREL.defaultBlockState().setValue(net.minecraft.world.level.block.BarrelBlock.FACING, Direction.UP));
            WhaleDeckActions.place(w, 7, 0, 19, Blocks.OAK_FENCE.defaultBlockState());
            WhaleDeckActions.place(w, 7, 1, 19, Blocks.LANTERN.defaultBlockState());
            w.setDeltaMovement(fwd(w.getYRot()).scale(0.08));
            ServerPlayer p = player(srv);
            p.setGameMode(GameType.CREATIVE);
            p.getAbilities().flying = false;
            p.onUpdateAbilities();
            Vec3 on = w.frame().toWorld(0.5, w.deck.y0 + 0.02, w.deck.z0 + 13);
            p.teleportTo(l, on.x, on.y, on.z, w.getYRot() + 160f, 18f);
        }));
        at(20, () -> Minecraft.getInstance().options.setCameraType(CameraType.THIRD_PERSON_BACK));
        at(60, () -> shot("deck_at_sea"));
        at(2, () -> Minecraft.getInstance().options.setCameraType(CameraType.FIRST_PERSON));
    }

    /** A little house on a whale's back: plank walls, a window, a stair roof, chests, a lantern, a cannon at the bow. */
    private static void deckBuild() {
        Vec3 c = new Vec3(800.5, 0, 0.5);
        at(10, () -> server(srv -> {
            player(srv).setGameMode(GameType.SPECTATOR);
            look(srv, c.add(10, 10, 10), c);
        }));
        at(80, () -> server(srv -> {
            ServerLevel l = srv.overworld();
            clear(l);
            float yaw = 0f;
            Whale w = whale(l, c.add(0, surfaceY(WhaleSpecies.BLUE), 0), yaw, Whale.DUSK, false);
            build(w);
            look(srv, w.frame().toWorld(-15, 15, 22), w.frame().toWorld(0, w.deck.y0 + 1.5, 0));
        }));
        at(40, () -> shot("deck_build"));
        at(2, () -> server(srv -> {
            Whale w = whales(srv.overworld()).stream().findFirst().orElse(null);
            if (w != null) {
                look(srv, w.frame().toWorld(14, 12, -16), w.frame().toWorld(0, w.deck.y0 + 1.5, 2));
            }
        }));
        at(30, () -> shot("deck_build_back"));
    }

    static void build(Whale w) {
        BlockState planks = Blocks.SPRUCE_PLANKS.defaultBlockState(), log = Blocks.STRIPPED_SPRUCE_LOG.defaultBlockState();
        // the house: x 2..6, z 3..9 (deck-local; z forward), 3 high, a window each side, a door gap at the front
        for (int x = 2; x <= 6; x++) {
            for (int z = 3; z <= 9; z++) {
                boolean edge = x == 2 || x == 6 || z == 3 || z == 9;
                if (!edge) {
                    continue;
                }
                for (int y = 0; y < 3; y++) {
                    boolean corner = (x == 2 || x == 6) && (z == 3 || z == 9);
                    boolean door = z == 9 && x == 4 && y < 2;
                    boolean window = y == 1 && ((x == 2 || x == 6) && (z == 5 || z == 7) || z == 3 && x == 4);
                    if (door) {
                        continue;
                    }
                    WhaleDeckActions.place(w, x, y, z, corner ? log : window ? Blocks.GLASS_PANE.defaultBlockState() : planks);
                }
            }
        }
        // a stepped roof of stairs and slabs
        for (int z = 2; z <= 10; z++) {
            WhaleDeckActions.place(w, 1, 3, z, Blocks.SPRUCE_STAIRS.defaultBlockState().setValue(StairBlock.FACING, Direction.EAST));
            WhaleDeckActions.place(w, 7, 3, z, Blocks.SPRUCE_STAIRS.defaultBlockState().setValue(StairBlock.FACING, Direction.WEST));
            for (int x = 2; x <= 6; x++) {
                if (x == 2 || x == 6) {
                    WhaleDeckActions.place(w, x, 3, z, planks);
                    WhaleDeckActions.place(w, x, 4, z, Blocks.SPRUCE_STAIRS.defaultBlockState().setValue(StairBlock.FACING, x == 2 ? Direction.EAST : Direction.WEST));
                } else if (x == 3 || x == 5) {
                    WhaleDeckActions.place(w, x, 4, z, planks);
                    WhaleDeckActions.place(w, x, 5, z, Blocks.SPRUCE_STAIRS.defaultBlockState().setValue(StairBlock.FACING, x == 3 ? Direction.EAST : Direction.WEST));
                } else {
                    WhaleDeckActions.place(w, x, 5, z, Blocks.SPRUCE_SLAB.defaultBlockState());
                }
            }
        }
        // inside: a chest, a barrel, a crafting table; outside: a lantern by the door, a railing, a cannon at the bow
        WhaleDeckActions.place(w, 3, 0, 4, Blocks.CHEST.defaultBlockState().setValue(net.minecraft.world.level.block.ChestBlock.FACING, Direction.SOUTH));
        WhaleDeckActions.place(w, 5, 0, 4, Blocks.BARREL.defaultBlockState());
        WhaleDeckActions.place(w, 5, 0, 8, Blocks.CRAFTING_TABLE.defaultBlockState());
        WhaleDeckActions.place(w, 3, 0, 10, Blocks.SPRUCE_FENCE.defaultBlockState());
        WhaleDeckActions.place(w, 3, 1, 10, Blocks.LANTERN.defaultBlockState());
        for (int z = 12; z <= 20; z++) {
            WhaleDeckActions.place(w, 0, 0, z, Blocks.SPRUCE_FENCE.defaultBlockState());
            WhaleDeckActions.place(w, 8, 0, z, Blocks.SPRUCE_FENCE.defaultBlockState());
        }
        WhaleDeckActions.place(w, 4, 0, 18, OceanBlocks.CANNON.defaultBlockState());
        WhaleDeckActions.place(w, 1, 0, 1, Blocks.BARREL.defaultBlockState().setValue(net.minecraft.world.level.block.BarrelBlock.FACING, Direction.UP));
        WhaleDeckActions.place(w, 7, 0, 1, Blocks.BARREL.defaultBlockState().setValue(net.minecraft.world.level.block.BarrelBlock.FACING, Direction.UP));
        WhaleDeckActions.place(w, 7, 1, 1, Blocks.BARREL.defaultBlockState().setValue(net.minecraft.world.level.block.BarrelBlock.FACING, Direction.UP));
        if (w.deck.data(WhaleDeck.idx(4, 0, 18)) instanceof WhaleDeck.Cannon cn) {
            cn.pitch = 20f;
            cn.ammo = 4;
        }
        w.deck.version++;
        w.markDeckDirty();
    }

    private static void cannon() {
        Vec3 c = new Vec3(1000.5, 0, 0.5);
        at(10, () -> server(srv -> {
            player(srv).setGameMode(GameType.SPECTATOR);
            look(srv, c.add(10, 10, 10), c);
        }));
        at(80, () -> server(srv -> {
            ServerLevel l = srv.overworld();
            clear(l);
            Whale w = whale(l, c.add(0, surfaceY(WhaleSpecies.BLUE), 0), 0f, Whale.SLATE, false);
            build(w);
            if (w.deck.data(WhaleDeck.idx(4, 0, 18)) instanceof WhaleDeck.Cannon cn) {
                cn.yaw = -35f;
                cn.pitch = 25f;
            }
            w.deck.version++;
            w.markDeckDirty();
            look(srv, w.frame().toWorld(6, 9, 15.5), w.frame().toWorld(-1, w.deck.y0 + 2.5, 11));
        }));
        at(40, () -> server(srv -> {
            Whale w = whales(srv.overworld()).stream().findFirst().orElse(null);
            if (w != null) {
                WhaleDeckActions.fireDeckCannon(srv.overworld(), w, WhaleDeck.idx(4, 0, 18), player(srv));
            }
        }));
        at(4, () -> shot("cannon_fire"));
        at(8, () -> shot("cannon_shot"));
    }

    private static void belly() {
        Vec3 c = new Vec3(1200.5, 0, 0.5);
        at(10, () -> server(srv -> look(srv, c.add(10, 10, 10), c)));
        at(80, () -> server(srv -> {
            ServerLevel l = srv.overworld();
            clear(l);
            Whale w = whale(l, c.add(0, surfaceY(WhaleSpecies.BLUE) - 10, 0), 0f, Whale.SLATE, false);
            ServerPlayer p = player(srv);
            p.setGameMode(GameType.SURVIVAL);
            noNightVision(srv);
            WhaleBelly.swallow(w, p);
        }));
        at(60, () -> server(srv -> {
            ServerPlayer p = player(srv);
            ServerLevel belly = WhaleBelly.level(srv);
            if (belly != null && p.level() == belly) {
                Integer slot = WhaleBelly.slotOf(srv, whales(srv.overworld()).get(0).getUUID());
                var o = WhaleBelly.origin(slot == null ? 0 : slot);
                p.teleportTo(belly, o.getX() + 0.5, o.getY() + 1, o.getZ() + 21.5, 180f, 8f);
            }
        }));
        at(60, () -> shot("belly"));
        at(2, () -> server(srv -> {
            ServerPlayer p = player(srv);
            if (p.level() == WhaleBelly.level(srv)) {
                p.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 100000, 0, false, false));
                p.teleportTo(p.serverLevel(), p.getX(), p.getY() + 3, p.getZ() + 6, 180f, 12f);
            }
        }));
        at(30, () -> shot("belly_lit"));
    }

    // ------------------------------------------------------------------------------------------ helpers

    /** Feet height for a whale whose back is just above the water (`decked`: exactly at the deck's height). */
    private static double surfaceY(WhaleSpecies s) {
        return SURFACE + 0.05 - s.shape(false).deck.y;
    }

    private static List<Whale> whales(ServerLevel l) {
        Vec3 p = player(l.getServer()).position();
        return l.getEntitiesOfClass(Whale.class, new AABB(p, p).inflate(120), Entity::isAlive);
    }

    private static void clear(ServerLevel l) {
        for (Whale w : whales(l)) {
            w.discard();
        }
    }

    private static void nightVision(MinecraftServer srv) {
        player(srv).addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 100000, 0, false, false));
    }

    private static void noNightVision(MinecraftServer srv) {
        player(srv).removeEffect(MobEffects.NIGHT_VISION);
    }

    private static ServerPlayer player(MinecraftServer srv) {
        return srv.getPlayerList().getPlayers().get(0);
    }

    private static void look(MinecraftServer srv, Vec3 from, Vec3 at) {
        Vec3 d = at.subtract(from);
        float yaw = (float) (Mth.atan2(d.z, d.x) * Mth.RAD_TO_DEG) - 90f;
        float pitch = (float) -(Mth.atan2(d.y, Math.sqrt(d.x * d.x + d.z * d.z)) * Mth.RAD_TO_DEG);
        settleUntil = frames + 3;
        player(srv).teleportTo(srv.overworld(), from.x, from.y - 1.62, from.z, yaw, pitch);
    }

    /** Schedules `r` `dt` ticks after the previous step. */
    private static void at(int dt, Runnable r) {
        t += dt;
        AT.add(t);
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
            Screenshot.grab(mc.gameDirectory, "whale_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
            Winterworks.LOG.info("whaleshots: {} at {}", name, mc.player == null ? null : mc.player.position());
        }
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_whaleshots", GameType.CREATIVE, false, Difficulty.PEACEFUL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_whaleshots_" + System.currentTimeMillis(), settings,
                    new WorldOptions(20261129L, false, false), reg -> {
                        var flat = FlatLevelGeneratorSettings.getDefault(reg.lookupOrThrow(Registries.BIOME), reg.lookupOrThrow(Registries.STRUCTURE_SET),
                                reg.lookupOrThrow(Registries.PLACED_FEATURE)).withBiomeAndLayers(
                                List.of(new FlatLayerInfo(1, Blocks.BEDROCK), new FlatLayerInfo(8, Blocks.SAND), new FlatLayerInfo(50, Blocks.WATER)),
                                Optional.empty(), reg.lookupOrThrow(Registries.BIOME).getOrThrow(Biomes.DEEP_OCEAN));
                        return reg.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions()
                                .replaceOverworldGenerator(reg, new FlatLevelSource(flat));
                    }, mc.screen);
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
        if (frames < settleUntil || !PENDING.isEmpty()) {
            return;   // let the camera settle and the last shot be taken first
        }
        ticks++;
        while (step < PLAN.size() && ticks >= AT.get(step)) {
            Minecraft.getInstance().execute(PLAN.get(step++));
        }
    }
}
