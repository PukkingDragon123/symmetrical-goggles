package dev.lowpix.winterworks.client.express;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.express.LocomotiveEngineer;
import java.util.ArrayList;
import java.util.List;
import java.util.function.BooleanSupplier;
import java.util.function.Consumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.entity.npc.VillagerData;
import net.minecraft.world.entity.npc.VillagerTrades;
import net.minecraft.world.entity.npc.VillagerType;
import net.minecraft.world.entity.vehicle.AbstractMinecart;
import net.minecraft.world.entity.vehicle.Minecart;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.PoweredRailBlock;
import net.minecraft.world.level.block.RailBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.RailShape;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.AABB;

/**
 * Dev-only screenshots of Rails round 2 (docs/ROUND_2.md section 4): with -Dwinterworks.railsv2shots=true (in
 * JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a flat world and saves
 * screenshots/winterworks_rails_v2_*.png: the Locomotive Engineer at his rail by a plains village, his seven biome
 * looks, his trade screen, every minecart kind on the track (a line-up and close-ups), a cart leaning through a
 * curve with the engineer riding it, and sparks under hard braking. Then it quits.
 */
final class RailsV2Shots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.railsv2shots");
    private static final List<Step> PLAN = new ArrayList<>();
    private static final String[] KINDS = {"minecart", "chest_minecart", "furnace_minecart", "hopper_minecart", "tnt_minecart",
            "command_block_minecart", "spawner_minecart"};
    private static boolean created;
    private static int step, waited;

    private record Step(int delay, BooleanSupplier ready, int timeout, Runnable action) {}

    private RailsV2Shots() {}

    static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(RailsV2Shots::tick);
        then(40, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.options.hideGui = true;
            mc.options.renderDistance().set(8);
            mc.getWindow().setWindowed(1280, 720);
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                    "time set 3500", "weather clear", "gamemode spectator"}) {
                cmd(c);
            }
        });
        // ---- a plains village up the road, the engineer's siding in front of it
        then(10, () -> cmd("place structure minecraft:village_plains 0 -60 34"));
        then(60, () -> cmd("tp @s 0.5 -38 0.5 facing 0.5 -60 34"));
        then(40, () -> shot("village_overview"));
        then(5, () -> server(level -> {
            for (int x = -9; x <= 9; x++) {
                for (int z = -3; z <= 5; z++) {
                    level.setBlock(new BlockPos(x, -61, z), (z == 1 || z == 2) ? Blocks.GRAVEL.defaultBlockState()
                            : Blocks.GRASS_BLOCK.defaultBlockState(), Block.UPDATE_CLIENTS);
                }
            }
            for (int x = -9; x <= 9; x++) {
                rail(level, x, -60, 2, Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE, RailShape.EAST_WEST));
            }
            for (int z = 3; z <= 8; z++) {   // the line runs on up to the village
                rail(level, 9, -60, z, Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE, RailShape.NORTH_SOUTH));
            }
            rail(level, 9, -60, 2, Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE, RailShape.SOUTH_WEST));
            level.setBlock(new BlockPos(-2, -60, 4), Blocks.BARREL.defaultBlockState(), Block.UPDATE_CLIENTS);
            level.setBlock(new BlockPos(-3, -60, 4), Blocks.COAL_BLOCK.defaultBlockState(), Block.UPDATE_CLIENTS);
            level.setBlock(new BlockPos(-2, -59, 4), Blocks.LANTERN.defaultBlockState(), Block.UPDATE_CLIENTS);
            // his rail: a buffer stop on the siding, which he has claimed
            rail(level, 1, -60, 0, Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE, RailShape.NORTH_SOUTH));
            rail(level, 1, -60, 1, Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE, RailShape.NORTH_SOUTH));
            Villager v = engineer(level, 2.4, -60, 0.3, VillagerType.PLAINS, 3, 205f);
            v.getBrain().setMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.JOB_SITE,
                    net.minecraft.core.GlobalPos.of(level.dimension(), new BlockPos(1, -60, 0)));
            level.getPoiManager().take(h -> h.is(LocomotiveEngineer.POI), (h, p) -> p.equals(new BlockPos(1, -60, 0)),
                    new BlockPos(1, -60, 0), 1);
            AbstractMinecart cart = EntityType.CHEST_MINECART.create(level);
            cart.moveTo(-3.5, -59.9375, 2.5);
            level.addFreshEntity(cart);
            AbstractMinecart cart2 = EntityType.FURNACE_MINECART.create(level);
            cart2.moveTo(-5.5, -59.9375, 2.5);
            CompoundTag fuel = new CompoundTag();
            cart2.saveWithoutId(fuel);
            fuel.putShort("Fuel", (short) 6000);
            cart2.load(fuel);
            level.addFreshEntity(cart2);
        }));
        then(40, () -> cmd("tp @s 5.6 -58.2 -4.4 facing 0.6 -59.4 1.6"));
        then(30, () -> shot("engineer_at_his_rail"));
        then(2, () -> cmd("tp @s 4.4 -58.5 -2.6 facing 2.3 -59.0 0.4"));
        then(25, () -> shot("engineer_close"));
        // ---- the seven biome looks in a row
        then(5, () -> server(level -> {
            VillagerType[] types = {VillagerType.PLAINS, VillagerType.DESERT, VillagerType.SAVANNA, VillagerType.SNOW, VillagerType.TAIGA,
                    VillagerType.JUNGLE, VillagerType.SWAMP};
            for (int i = 0; i < types.length; i++) {
                engineer(level, -7.5 + i * 1.3, -60, -2.0, types[i], 1 + i % 5, 180f);
            }
        }));
        then(30, () -> cmd("tp @s -3.6 -58.6 -6.4 facing -3.6 -59.3 -2.0"));
        then(30, () -> shot("engineer_biome_looks"));
        // ---- his trade screen (a master: every level's trades)
        then(5, () -> cmd("gamemode creative"));
        then(5, () -> {
            Minecraft.getInstance().options.hideGui = false;
            server(level -> {
                ServerPlayer p = level.getServer().getPlayerList().getPlayers().get(0);
                Villager v = engineer(level, 0.5, -60, -9.5, VillagerType.PLAINS, 5, 0f);
                RandomSource r = RandomSource.create(11);
                v.getOffers().clear();
                var trades = VillagerTrades.TRADES.get(LocomotiveEngineer.PROFESSION);
                for (int lv = 1; lv <= 5; lv++) {
                    VillagerTrades.ItemListing[] ls = trades.get(lv);
                    for (int i = 0; i < Math.min(2, ls.length); i++) {
                        MerchantOffer o = ls[(i * 2 + lv) % ls.length].getOffer(v, r);
                        if (o != null) {
                            v.getOffers().add(o);
                        }
                    }
                }
                p.teleportTo(0.5, -60, -7.0);
                v.setTradingPlayer(p);
                v.openTradingScreen(p, v.getDisplayName(), 5);
            });
        });
        then(30, () -> shot("engineer_trades"));
        then(5, () -> {
            Minecraft.getInstance().setScreen(null);
            Minecraft.getInstance().options.hideGui = true;
            cmd("gamemode spectator");
        });
        // ---- every minecart kind on a straight track over stone
        then(5, () -> server(level -> {
            for (int x = -70; x <= -42; x++) {
                for (int z = 10; z <= 14; z++) {
                    level.setBlock(new BlockPos(x, -61, z), Blocks.SMOOTH_STONE.defaultBlockState(), Block.UPDATE_CLIENTS);
                }
                rail(level, x, -60, 12, Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE, RailShape.EAST_WEST));
            }
            for (int i = 0; i < KINDS.length; i++) {
                spawnCart(level, KINDS[i], -66.5 + i * 2.25, 12.5);
            }
            for (int x = -70; x <= -22; x++) {   // a second track for the close-ups, the carts well apart
                for (int z = -42; z <= -38; z++) {
                    level.setBlock(new BlockPos(x, -61, z), Blocks.SMOOTH_STONE.defaultBlockState(), Block.UPDATE_CLIENTS);
                }
                rail(level, x, -60, -40, Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE, RailShape.EAST_WEST));
            }
            for (int i = 0; i < KINDS.length; i++) {
                spawnCart(level, KINDS[i], -66.5 + i * 6.5, -39.5);
            }
        }));
        then(30, () -> cmd("tp @s -59.7 -57.9 6.3 facing -59.7 -59.7 12.5"));
        then(60, () -> shot("minecart_lineup"));
        for (int i = 0; i < KINDS.length; i++) {
            double x = -66.5 + i * 6.5;
            String name = KINDS[i];
            then(2, () -> cmd(String.format(java.util.Locale.ROOT, "tp @s %.2f -58.5 -41.7 facing %.2f -59.6 -39.5", x + 1.7, x)));
            then(i == 0 ? 80 : 20, () -> shot(name));   // the first one waits for its chunks
        }
        // ---- a cart with the engineer aboard, leaning through a curve on a powered oval
        then(5, () -> server(level -> {
            oval(level, -60, 20, 14, 7);
            Minecart cart = new Minecart(level, -56.5, -59.9375, 20.5);
            level.addFreshEntity(cart);
            Villager v = engineer(level, -56.5, -59.8, 20.5, VillagerType.PLAINS, 2, 0f);
            v.startRiding(cart, true);
            cart.setDeltaMovement(0.4, 0, 0);
        }));
        then(40, () -> cmd("tp @s -43.2 -58.3 30.2 facing -46.4 -59.4 27.0"));
        until(() -> leaning(0.1, -46, 27), 600, () -> shot("cart_leaning_in_a_curve"));
        then(30, () -> {
        });
        until(() -> leaning(0.1, -46, 27), 600, () -> shot("cart_leaning_in_a_curve_2"));
        then(2, () -> cmd("tp @s -62.6 -58.3 17.6 facing -59.6 -59.4 20.6"));
        until(() -> leaning(0.1, -60, 20), 600, () -> shot("cart_leaning_in_a_curve_3"));
        // ---- sparks: a cart off the oval's powered rails onto a brake (unpowered powered rails)
        then(5, () -> server(level -> {
            for (int x = -40; x <= -12; x++) {
                for (int z = -25; z <= -23; z++) {
                    level.setBlock(new BlockPos(x, -61, z), Blocks.SMOOTH_STONE.defaultBlockState(), Block.UPDATE_CLIENTS);
                }
                boolean brake = x >= -22;
                if (x == -23) {   // a plain rail between: powered rails would pass the power on to the brake
                    rail(level, x, -60, -24, Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE, RailShape.EAST_WEST));
                    continue;
                }
                if (!brake) {
                    level.setBlock(new BlockPos(x, -61, -24), Blocks.REDSTONE_BLOCK.defaultBlockState(), Block.UPDATE_CLIENTS);
                }
                rail(level, x, -60, -24, Blocks.POWERED_RAIL.defaultBlockState().setValue(PoweredRailBlock.SHAPE, RailShape.EAST_WEST)
                        .setValue(PoweredRailBlock.POWERED, !brake));
            }
            AbstractMinecart c = EntityType.HOPPER_MINECART.create(level);
            c.moveTo(-39.5, -59.9375, -23.5);
            level.addFreshEntity(c);
            c.setDeltaMovement(0.4, 0, 0);
        }));
        then(2, () -> cmd("tp @s -19.2 -58.9 -26.0 facing -21.3 -59.7 -23.5"));
        until(() -> braking(), 300, () -> {
        });
        for (int i = 1; i <= 6; i++) {
            String name = "cart_braking_sparks_" + i;
            then(1, () -> shot(name));
        }
        then(10, () -> Minecraft.getInstance().stop());
    }

    // ------------------------------------------------------------------------------------------------ helpers

    private static Villager engineer(ServerLevel level, double x, double y, double z, VillagerType type, int lv, float yaw) {
        Villager v = EntityType.VILLAGER.create(level);
        v.moveTo(x, y, z, yaw, 0f);
        v.setYHeadRot(yaw);
        v.setYBodyRot(yaw);
        v.setNoAi(true);
        v.setVillagerData(new VillagerData(type, LocomotiveEngineer.PROFESSION, lv));
        v.setVillagerXp(1);
        level.addFreshEntity(v);
        return v;
    }

    private static void spawnCart(ServerLevel level, String kind, double x, double z) {
        EntityType<? extends AbstractMinecart> t = switch (kind) {
            case "chest_minecart" -> EntityType.CHEST_MINECART;
            case "furnace_minecart" -> EntityType.FURNACE_MINECART;
            case "hopper_minecart" -> EntityType.HOPPER_MINECART;
            case "tnt_minecart" -> EntityType.TNT_MINECART;
            case "command_block_minecart" -> EntityType.COMMAND_BLOCK_MINECART;
            case "spawner_minecart" -> EntityType.SPAWNER_MINECART;
            default -> EntityType.MINECART;
        };
        AbstractMinecart c = t.create(level);
        c.moveTo(x, -59.9375, z);
        if (kind.equals("furnace_minecart")) {   // lit
            CompoundTag tag = new CompoundTag();
            c.saveWithoutId(tag);
            tag.putShort("Fuel", (short) 6000);
            c.load(tag);
        }
        level.addFreshEntity(c);
    }

    /** A rail oval (x0..x0+w, z0..z0+h) on stone: powered rails over redstone blocks on the straights, curved ends. */
    private static void oval(ServerLevel level, int x0, int z0, int w, int h) {
        for (int x = x0 - 2; x <= x0 + w + 2; x++) {
            for (int z = z0 - 2; z <= z0 + h + 2; z++) {
                level.setBlock(new BlockPos(x, -61, z), Blocks.SMOOTH_STONE.defaultBlockState(), Block.UPDATE_CLIENTS);
            }
        }
        BlockState ew = Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE, RailShape.EAST_WEST);
        BlockState ns = Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE, RailShape.NORTH_SOUTH);
        BlockState pew = Blocks.POWERED_RAIL.defaultBlockState().setValue(PoweredRailBlock.SHAPE, RailShape.EAST_WEST)
                .setValue(PoweredRailBlock.POWERED, true);
        for (int x = x0 + 1; x < x0 + w; x++) {
            boolean boost = x > x0 + 2 && x < x0 + w - 2 && x % 3 == 0;
            for (int z : new int[]{z0, z0 + h}) {
                if (boost) {
                    level.setBlock(new BlockPos(x, -61, z), Blocks.REDSTONE_BLOCK.defaultBlockState(), Block.UPDATE_CLIENTS);
                }
                rail(level, x, -60, z, boost ? pew : ew);
            }
        }
        for (int z = z0 + 1; z < z0 + h; z++) {
            rail(level, x0, -60, z, ns);
            rail(level, x0 + w, -60, z, ns);
        }
        rail(level, x0, -60, z0, Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE, RailShape.SOUTH_EAST));
        rail(level, x0 + w, -60, z0, Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE, RailShape.SOUTH_WEST));
        rail(level, x0, -60, z0 + h, Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE, RailShape.NORTH_EAST));
        rail(level, x0 + w, -60, z0 + h, Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE, RailShape.NORTH_WEST));
    }

    private static void rail(ServerLevel level, int x, int y, int z, BlockState s) {
        level.setBlock(new BlockPos(x, y, z), s, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
    }

    /** Some cart near (x, z) on the client is rolled out through a curve by at least `min` radians. */
    private static boolean leaning(double min, double x, double z) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) {
            return false;
        }
        for (Entity e : mc.level.entitiesForRendering()) {
            if (e instanceof AbstractMinecart c && Math.abs(CartMotion.of(c).roll) >= min
                    && c.distanceToSqr(x + 0.5, c.getY(), z + 0.5) < 2.5 * 2.5) {
                return true;
            }
        }
        return false;
    }

    private static boolean braking() {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) {
            return false;
        }
        for (Entity e : mc.level.entitiesForRendering()) {
            if (e instanceof AbstractMinecart c && c.getBoundingBox().intersects(new AABB(-22, -62, -26, -12, -57, -21))) {
                CartMotion m = CartMotion.of(c);
                if (m.prevTickSpeed - m.tickSpeed > 0.012 && m.prevTickSpeed > 0.12) {
                    return true;
                }
            }
        }
        return false;
    }

    private static void then(int delay, Runnable r) {
        PLAN.add(new Step(delay, () -> true, 0, r));
    }

    private static void until(BooleanSupplier ready, int timeout, Runnable r) {
        PLAN.add(new Step(0, ready, timeout, r));
    }

    private static void cmd(String c) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player != null) {
            mc.player.connection.sendCommand(c);
        }
    }

    private static void server(Consumer<ServerLevel> job) {
        var srv = Minecraft.getInstance().getSingleplayerServer();
        if (srv != null) {
            srv.execute(() -> job.accept(srv.overworld()));
        }
    }

    private static void shot(String name) {
        Minecraft mc = Minecraft.getInstance();
        Screenshot.grab(mc.gameDirectory, "winterworks_rails_v2_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
        Winterworks.LOG.info("railsv2shots: {}", name);
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_railsv2shots", GameType.CREATIVE, false, Difficulty.PEACEFUL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_railsv2shots_" + System.currentTimeMillis(), settings,
                    new WorldOptions(7L, false, false),
                    reg -> reg.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions(),
                    mc.screen);
            return;
        }
        if (mc.player == null || mc.level == null || step >= PLAN.size()) {
            return;
        }
        mc.gui.getChat().clearMessages(false);
        mc.getToasts().clear();
        Step s = PLAN.get(step);
        waited++;
        if (waited < s.delay()) {
            return;
        }
        if (!s.ready().getAsBoolean() && waited < s.delay() + s.timeout()) {
            return;
        }
        if (waited >= s.delay() + s.timeout() && s.timeout() > 0 && !s.ready().getAsBoolean()) {
            Winterworks.LOG.warn("railsv2shots: step {} timed out", step);
        }
        step++;
        waited = 0;
        s.action().run();
    }
}
