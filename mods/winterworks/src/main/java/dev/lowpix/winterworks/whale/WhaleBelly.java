package dev.lowpix.winterworks.whale;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.registry.OceanBlocks;
import dev.lowpix.winterworks.registry.OceanParticles;
import dev.lowpix.winterworks.registry.OceanSounds;
import it.unimi.dsi.fastutil.ints.Int2ObjectMap;
import it.unimi.dsi.fastutil.ints.Int2ObjectOpenHashMap;
import it.unimi.dsi.fastutil.ints.IntArrayList;
import it.unimi.dsi.fastutil.longs.LongArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.level.TicketType;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BarrelBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.RandomizableContainerBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.portal.DimensionTransition;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The belly (docs/OCEAN_UPDATE.md section 8): the dimension {@code winterworks:whale_belly} holds one sealed room per
 * whale, 64 blocks apart along x (slot n at x = 64 n): a rounded tube of whale flesh on unbreakable hide, rib bones
 * arching over it with glowing organ-lights at their crowns, a stomach pool at the back, trapped fish, a Drowned or two
 * and sometimes treasure barrels ({@code chests/whale_belly}). Rooms are built the first time a whale swallows
 * something and kept (a dead whale's slot is wiped and reused).
 * <p>
 * The way out is the mouth: when the whale opens it (a happy whale every 5-8 minutes, an irritated one every 20-40)
 * the room floods (static water, set without updates, drained after) and a strong current runs to the mouth end for
 * 10 s; whoever reaches it is spat out into the sea in front of the whale. While anyone is inside, the whale keeps its
 * own chunk loaded (a short-lived ticket renewed every second), so its mouth keeps its schedule; if the whale went
 * missing the room's last known whale chunk is loaded to find it, and after a while the trapped are let out.
 * Mining flesh hurts the whale from inside (where it is vulnerable), irritates it and may make it shake.
 */
public final class WhaleBelly {
    public static final ResourceKey<Level> LEVEL = ResourceKey.create(Registries.DIMENSION, Winterworks.id("whale_belly"));
    public static final int SPACING = 64, BASE_Y = 100, LENGTH = 30;
    /** From z = this toward the mouth, a flooded current carries you out. */
    public static final int MOUTH_ZONE = 26;
    static final TicketType<ChunkPos> TICKET = TicketType.create("winterworks_whale_belly", Comparator.comparingLong(ChunkPos::toLong), 60);

    /** Per slot: positions flooded while the mouth is open (drained when it shuts). */
    private static final Int2ObjectMap<LongArrayList> FLOODED = new Int2ObjectOpenHashMap<>();
    /** Per whale: is anyone inside (refreshed every second by the whale). */
    private static final Map<UUID, Boolean> OCCUPIED = new HashMap<>();

    private WhaleBelly() {}

    @Nullable
    public static ServerLevel level(MinecraftServer server) {
        return server.getLevel(LEVEL);
    }

    public static BlockPos origin(int slot) {
        return new BlockPos(slot * SPACING, BASE_Y, 0);
    }

    public static int slotAt(double x) {
        return Math.floorDiv((int) Math.floor(x) + SPACING / 2, SPACING);
    }

    /** The room's inside (the air and the pool), plus a little. */
    public static AABB roomBox(int slot) {
        BlockPos o = origin(slot);
        return new AABB(o.getX() - 8, o.getY() - 2, o.getZ() - 1, o.getX() + 9, o.getY() + 11, o.getZ() + LENGTH + 2);
    }

    /** Where a swallowed creature lands: the middle of the room, on its floor. */
    public static Vec3 landing(int slot) {
        BlockPos o = origin(slot);
        return new Vec3(o.getX() + 0.5, o.getY() + 1, o.getZ() + 16.5);
    }

    // ------------------------------------------------------------------------------------------ the room's shape

    /** 0 nothing, 1 inside (air), 2 flesh, 3 hide, 4 rib bone, 5 pool water, 6 organ light. Room-local coordinates. */
    public static int cell(int x, int y, int z) {
        double zc = Mth.clamp(z, 0, LENGTH);
        double f = zc < 4 ? 0.7 + 0.3 * zc / 4 : zc > 22 ? 1 - 0.45 * (zc - 22) / (LENGTH - 22) : 1;
        double a = 6.5 * f, b = 4.6 * f, cy = 5;
        double dEnd = z < 0 ? -z : z > LENGTH ? z - LENGTH : 0;
        double e = sq(x / a) + sq((y - cy) / b);
        if (dEnd == 0 && e < 1 && y >= 1) {
            if (y <= 2 && z >= 1 && z <= 7 && Math.abs(x) <= 4) {
                return 5;
            }
            boolean rib = z % 4 == 2 && z >= 6 && z <= 22 && y >= 3 && sq(x / (a - 0.9)) + sq((y - cy) / (b - 0.9)) >= 1;
            return rib ? 4 : 1;
        }
        if (y <= 0 && y >= -1 && z >= 1 && z <= 7 && Math.abs(x) <= 4 && dEnd == 0 && e < 1.3 && y == 0) {
            return 5;
        }
        double ef = sq(x / (a + 1.5)) + sq((y - cy) / (b + 1.5));
        if (dEnd <= 1 && ef < 1) {
            boolean crown = x == 0 && z % 4 == 2 && z >= 6 && z <= 22 && e >= 1 && sq(x / a) + sq((y - 1 - cy) / b) < 1;
            return crown ? 6 : 2;
        }
        double eh = sq(x / (a + 2.6)) + sq((y - cy) / (b + 2.6));
        return dEnd <= 2 && eh < 1 ? 3 : 0;
    }

    private static double sq(double v) {
        return v * v;
    }

    /** The mouth's plug: the flesh of the front wall (it opens when the whale gapes; the hide behind it stays). */
    static boolean mouthPlug(int x, int y, int z) {
        return z == LENGTH + 1 && Math.abs(x) <= 1 && y >= 3 && y <= 5;
    }

    /** Builds (or rebuilds) slot `slot`'s room and fills it. */
    public static void build(ServerLevel belly, int slot, RandomSource r) {
        BlockPos o = origin(slot);
        for (int cx = (o.getX() - 12) >> 4; cx <= (o.getX() + 12) >> 4; cx++) {
            for (int cz = (o.getZ() - 4) >> 4; cz <= (o.getZ() + LENGTH + 4) >> 4; cz++) {
                belly.getChunk(cx, cz);
            }
        }
        BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
        BlockState flesh = OceanBlocks.WHALE_FLESH.defaultBlockState(), hide = OceanBlocks.WHALE_HIDE.defaultBlockState();
        for (int x = -10; x <= 10; x++) {
            for (int y = -4; y <= 14; y++) {
                for (int z = -3; z <= LENGTH + 3; z++) {
                    int c = cell(x, y, z);
                    BlockState s = switch (c) {
                        case 1 -> Blocks.AIR.defaultBlockState();
                        case 2 -> flesh;
                        case 3 -> hide;
                        case 4 -> Blocks.BONE_BLOCK.defaultBlockState();
                        case 5 -> Blocks.WATER.defaultBlockState();
                        case 6 -> Blocks.PEARLESCENT_FROGLIGHT.defaultBlockState();
                        default -> null;
                    };
                    if (s != null) {
                        belly.setBlock(m.set(o.getX() + x, o.getY() + y, o.getZ() + z), s, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
                    }
                }
            }
        }
        // what was already down here: fish in the pool, a drowned sailor or two, now and then a barrel of treasure
        for (int k = 0, n = 3 + r.nextInt(3); k < n; k++) {
            EntityType<? extends Mob> t = r.nextInt(3) == 0 ? EntityType.SALMON : r.nextInt(2) == 0 ? EntityType.COD : EntityType.TROPICAL_FISH;
            spawn(belly, t, new Vec3(o.getX() + 0.5 + r.nextInt(7) - 3, o.getY() + 1.2, o.getZ() + 2.5 + r.nextInt(5)));
        }
        if (r.nextFloat() < 0.7f) {
            spawn(belly, EntityType.DROWNED, new Vec3(o.getX() + 0.5 + r.nextInt(5) - 2, o.getY() + 1, o.getZ() + 10.5 + r.nextInt(10)));
        }
        for (int k = 0, n = r.nextFloat() < 0.6f ? 1 + r.nextInt(2) : 0; k < n; k++) {
            int side = r.nextBoolean() ? 1 : -1;
            BlockPos at = new BlockPos(o.getX() + side * 4, o.getY() + 1, o.getZ() + 10 + r.nextInt(12));
            belly.setBlock(at, Blocks.BARREL.defaultBlockState().setValue(BarrelBlock.FACING, Direction.UP), Block.UPDATE_CLIENTS);
            if (belly.getBlockEntity(at) instanceof RandomizableContainerBlockEntity be) {
                be.setLootTable(ResourceKey.create(Registries.LOOT_TABLE, Winterworks.id("chests/whale_belly")), r.nextLong());
            }
        }
    }

    private static void spawn(ServerLevel l, EntityType<? extends Mob> t, Vec3 at) {
        Mob m = t.create(l);
        if (m != null) {
            m.moveTo(at.x, at.y, at.z, l.random.nextFloat() * 360f, 0f);
            m.finalizeSpawn(l, l.getCurrentDifficultyAt(BlockPos.containing(at)), MobSpawnType.STRUCTURE, null);
            m.setPersistenceRequired();
            l.addFreshEntity(m);
        }
    }

    // ------------------------------------------------------------------------------------------ in and out

    /** Swallows `e` into `w`'s belly; false (nothing happens) if there's no belly dimension. */
    public static boolean swallow(Whale w, Entity e) {
        if (!(w.level() instanceof ServerLevel sl)) {
            return false;
        }
        ServerLevel belly = level(sl.getServer());
        if (belly == null || e.level() == belly) {
            return false;
        }
        Data d = Data.get(sl.getServer());
        int slot = d.slotFor(w, belly);
        Vec3 at = landing(slot).add((w.getRandom().nextDouble() - 0.5) * 3, 0, (w.getRandom().nextDouble() - 0.5) * 4);
        if (e instanceof ServerPlayer sp) {
            sp.displayClientMessage(Component.translatable("message.winterworks.whale.swallowed"), true);
        }
        Entity moved = e.changeDimension(new DimensionTransition(belly, at, Vec3.ZERO, 180f, 0f, DimensionTransition.DO_NOTHING));
        if (moved == null) {
            return false;
        }
        belly.playSound(null, at.x, at.y, at.z, OceanSounds.WHALE_SWALLOW, SoundSource.NEUTRAL, 1.5f, 0.8f);
        OCCUPIED.put(w.getUUID(), true);
        d.seen(w);
        return true;
    }

    /** Spits `e` (in the belly) out of `w`'s mouth into the sea. */
    public static void eject(Whale w, Entity e) {
        if (!(w.level() instanceof ServerLevel sl)) {
            return;
        }
        Vec3 fwd = w.forward();
        Vec3 at = w.throatWorld().add(fwd.scale(3));
        float yaw = w.getYRot();
        Entity moved = e.changeDimension(new DimensionTransition(sl, at, fwd.scale(0.8), yaw, 0f, DimensionTransition.DO_NOTHING));
        if (moved != null) {
            w.ejected.put(moved.getId(), sl.getGameTime());
            moved.setDeltaMovement(fwd.scale(0.8));
            moved.hurtMarked = true;
            sl.sendParticles(net.minecraft.core.particles.ParticleTypes.BUBBLE, at.x, at.y, at.z, 30, 1, 1, 1, 0.2);
            if (moved instanceof ServerPlayer sp) {
                sp.displayClientMessage(Component.translatable("message.winterworks.whale.spat_out"), true);
            }
        }
    }

    /** Lets `e` out where its whale was last seen (the whale is gone). */
    static void release(MinecraftServer server, Data.Slot slot, Entity e) {
        ServerLevel to = slot.dim == null ? server.overworld() : server.getLevel(slot.dim);
        if (to == null) {
            to = server.overworld();
        }
        Vec3 at = slot.last == null ? Vec3.atCenterOf(to.getSharedSpawnPos()) : slot.last.add(0, 8, 0);
        e.changeDimension(new DimensionTransition(to, at, Vec3.ZERO, 0f, 0f, DimensionTransition.DO_NOTHING));
    }

    /** Everyone (and everything living) inside `w`'s room. */
    public static List<Entity> inside(Whale w) {
        if (!(w.level() instanceof ServerLevel sl)) {
            return List.of();
        }
        ServerLevel belly = level(sl.getServer());
        Data d = Data.get(sl.getServer());
        Integer slot = d.slots.get(w.getUUID());
        if (belly == null || slot == null) {
            return List.of();
        }
        return belly.getEntities((Entity) null, roomBox(slot), e -> e.isAlive() && !e.isSpectator());
    }

    public static boolean occupied(MinecraftServer server, UUID whale) {
        return OCCUPIED.getOrDefault(whale, false);
    }

    @Nullable
    public static Integer slotOf(MinecraftServer server, UUID whale) {
        return Data.get(server).slots.get(whale);
    }

    // ------------------------------------------------------------------------------------------ the whale's side

    /** Every second: is anyone inside? keep the whale's chunk loaded while so; remember where it is. */
    static void tickWhale(Whale w, ServerLevel sl) {
        if (w.tickCount % 20 != 0 || w.isCalf()) {
            return;
        }
        ServerLevel belly = level(sl.getServer());
        if (belly == null) {
            return;
        }
        Data d = Data.get(sl.getServer());
        Integer slot = d.slots.get(w.getUUID());
        if (slot == null) {
            return;
        }
        boolean anyone = !belly.getEntitiesOfClass(Player.class, roomBox(slot), p -> !p.isSpectator()).isEmpty();
        OCCUPIED.put(w.getUUID(), anyone);
        if (anyone) {
            ChunkPos c = w.chunkPosition();
            sl.getChunkSource().addRegionTicket(TICKET, c, 2, c);
            d.seen(w);
        }
    }

    public static void onMouthOpened(Whale w, ServerLevel sl) {
        ServerLevel belly = level(sl.getServer());
        Integer slot = belly == null ? null : Data.get(sl.getServer()).slots.get(w.getUUID());
        if (belly == null || slot == null || belly.getEntities((Entity) null, roomBox(slot), e -> e.isAlive() && !e.isSpectator()).isEmpty()) {
            return;   // an empty belly: nothing to flood
        }
        BlockPos o = origin(slot);
        BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
        for (int x = -1; x <= 1; x++) {
            for (int y = 3; y <= 5; y++) {
                if (mouthPlug(x, y, LENGTH + 1)) {
                    belly.setBlock(m.set(o.getX() + x, o.getY() + y, o.getZ() + LENGTH + 1), Blocks.WATER.defaultBlockState(),
                            Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
                }
            }
        }
        belly.playSound(null, o.getX(), o.getY() + 4, o.getZ() + LENGTH, OceanSounds.BELLY_CURRENT, SoundSource.AMBIENT, 2f, 1f);
        FLOODED.put((int) slot, new LongArrayList());
    }

    /** While the mouth is open: the room floods (in three steps), the current runs, those at the mouth get out. */
    public static void tickOpenMouth(Whale w, ServerLevel sl, int t) {
        ServerLevel belly = level(sl.getServer());
        Integer slot = belly == null ? null : Data.get(sl.getServer()).slots.get(w.getUUID());
        if (belly == null || slot == null) {
            return;
        }
        LongArrayList flooded = FLOODED.get((int) slot);
        if (flooded == null) {
            return;   // nobody was inside when it opened
        }
        BlockPos o = origin(slot);
        if (t == 2 || t == 12 || t == 22) {
            int y0 = t == 2 ? 1 : t == 12 ? 4 : 7, y1 = t == 2 ? 3 : t == 12 ? 6 : 10;
            BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
            for (int x = -8; x <= 8; x++) {
                for (int y = y0; y <= y1; y++) {
                    for (int z = 0; z <= LENGTH; z++) {
                        if (cell(x, y, z) == 1 && belly.getBlockState(m.set(o.getX() + x, o.getY() + y, o.getZ() + z)).isAir()) {
                            belly.setBlock(m, Blocks.WATER.defaultBlockState(), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
                            flooded.add(m.asLong());
                        }
                    }
                }
            }
        }
        Vec3 mouth = new Vec3(o.getX() + 0.5, o.getY() + 4, o.getZ() + LENGTH + 1.5);
        for (Entity e : belly.getEntities((Entity) null, roomBox(slot), e -> e.isAlive() && !e.isSpectator())) {
            if (e.getZ() >= o.getZ() + MOUTH_ZONE) {
                eject(w, e);
                continue;
            }
            Vec3 to = mouth.subtract(e.position()).normalize();
            e.setDeltaMovement(e.getDeltaMovement().add(to.scale(e instanceof Player ? 0.07 : 0.09)));
            e.hurtMarked = true;
        }
        if (t % 3 == 0) {
            for (int k = 0; k < 6; k++) {
                belly.sendParticles(OceanParticles.BELLY_CURRENT, o.getX() + belly.random.nextInt(11) - 5 + 0.5, o.getY() + 1.5 + belly.random.nextInt(7),
                        o.getZ() + 2 + belly.random.nextInt(LENGTH - 2), 0, 0, 0, 1, 0.4);
            }
        }
        if (t % 40 == 0) {
            belly.playSound(null, o.getX(), o.getY() + 4, o.getZ() + 15, OceanSounds.BELLY_CURRENT, SoundSource.AMBIENT, 2f, 0.9f + belly.random.nextFloat() * 0.2f);
        }
    }

    /** The jaws snap shut: the water drains, the mouth's plug grows back. */
    public static void onMouthClosed(Whale w, ServerLevel sl) {
        ServerLevel belly = level(sl.getServer());
        Integer slot = belly == null ? null : Data.get(sl.getServer()).slots.get(w.getUUID());
        if (belly == null || slot == null) {
            return;
        }
        LongArrayList flooded = FLOODED.remove((int) slot);
        BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
        if (flooded != null) {
            for (long p : flooded) {
                m.set(p);
                if (belly.getBlockState(m).is(Blocks.WATER)) {
                    belly.setBlock(m, Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
                }
            }
        }
        BlockPos o = origin(slot);
        for (int x = -1; x <= 1; x++) {
            for (int y = 3; y <= 5; y++) {
                if (mouthPlug(x, y, LENGTH + 1)) {
                    belly.setBlock(m.set(o.getX() + x, o.getY() + y, o.getZ() + LENGTH + 1), OceanBlocks.WHALE_FLESH.defaultBlockState(),
                            Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
                }
            }
        }
    }

    /** The whale shakes: those inside are flung about and hurt. */
    static void shakeInside(Whale w, ServerLevel sl) {
        for (Entity e : inside(w)) {
            if (e instanceof LivingEntity le) {
                le.hurt(w.damageSources().mobAttack(w), 3f);
                le.setDeltaMovement(le.getDeltaMovement().add((w.getRandom().nextDouble() - 0.5) * 1.2, 0.6, (w.getRandom().nextDouble() - 0.5) * 1.2));
                le.hurtMarked = true;
            }
        }
    }

    /** The whale died (or was removed for good): let everyone out where it was, free its room. */
    static void onWhaleGone(Whale w, ServerLevel sl) {
        ServerLevel belly = level(sl.getServer());
        Data d = Data.get(sl.getServer());
        Integer slot = d.slots.get(w.getUUID());
        if (belly == null || slot == null) {
            return;
        }
        for (Entity e : belly.getEntities((Entity) null, roomBox(slot), e -> e.isAlive() && (e instanceof Player || e instanceof LivingEntity))) {
            if (e instanceof Player) {
                eject(w, e);
            } else {
                e.discard();
            }
        }
        d.free(w.getUUID());
        OCCUPIED.remove(w.getUUID());
    }

    /** A flesh block was mined inside a belly (PlayerBlockBreakEvents): the whale feels it. */
    public static void onFleshMined(ServerLevel belly, Player p, BlockPos pos) {
        Data d = Data.get(belly.getServer());
        Data.Slot s = d.bySlot.get(slotAt(pos.getX()));
        if (s == null) {
            return;
        }
        for (ServerLevel l : belly.getServer().getAllLevels()) {
            if (l.getEntity(s.whale) instanceof Whale w) {
                w.hurtFromInside(p, 6f);
                return;
            }
        }
    }

    /** The belly dimension's own tick (only while someone is in it): find missing whales, or let their captives go. */
    public static void serverTick(MinecraftServer server) {
        ServerLevel belly = level(server);
        if (belly == null || belly.players().isEmpty() || server.getTickCount() % 40 != 0) {
            return;
        }
        Data d = Data.get(server);
        for (ServerPlayer p : belly.players()) {
            Data.Slot s = d.bySlot.get(slotAt(p.getX()));
            if (s == null) {
                continue;   // somewhere else in the dimension (commands): leave them be
            }
            boolean found = false;
            for (ServerLevel l : server.getAllLevels()) {
                if (l.getEntity(s.whale) instanceof Whale) {
                    found = true;
                    break;
                }
            }
            if (found) {
                s.missing = 0;
                continue;
            }
            ServerLevel l = s.dim == null ? null : server.getLevel(s.dim);
            if (l != null && s.last != null) {
                ChunkPos c = new ChunkPos(BlockPos.containing(s.last));
                l.getChunkSource().addRegionTicket(TICKET, c, 2, c);
            }
            if (++s.missing > 30) {   // a minute and a half with no whale to be found: let them out
                release(server, s, p);
            }
        }
    }

    // ------------------------------------------------------------------------------------------ saved data

    /** Which whale owns which room, and where each was last seen (in the overworld's data). */
    public static final class Data extends SavedData {
        static final class Slot {
            final int index;
            UUID whale;
            @Nullable ResourceKey<Level> dim;
            @Nullable Vec3 last;
            boolean built;
            int missing;

            Slot(int index, UUID whale) {
                this.index = index;
                this.whale = whale;
            }
        }

        final Map<UUID, Integer> slots = new HashMap<>();
        final Int2ObjectMap<Slot> bySlot = new Int2ObjectOpenHashMap<>();
        final IntArrayList free = new IntArrayList();
        int next;

        static Data get(MinecraftServer server) {
            return server.overworld().getDataStorage().computeIfAbsent(new SavedData.Factory<>(Data::new, Data::load, null),
                    "winterworks_whale_bellies");
        }

        /** This whale's room (built on first use). */
        int slotFor(Whale w, ServerLevel belly) {
            Integer have = slots.get(w.getUUID());
            Slot s;
            if (have == null) {
                int i = free.isEmpty() ? next++ : free.removeInt(free.size() - 1);
                s = new Slot(i, w.getUUID());
                slots.put(w.getUUID(), i);
                bySlot.put(i, s);
                setDirty();
            } else {
                s = bySlot.get((int) have);
            }
            if (!s.built) {
                build(belly, s.index, w.getRandom());
                s.built = true;
                setDirty();
            }
            return s.index;
        }

        void seen(Whale w) {
            Integer i = slots.get(w.getUUID());
            Slot s = i == null ? null : bySlot.get((int) i);
            if (s != null) {
                s.dim = w.level().dimension();
                s.last = w.position();
                setDirty();
            }
        }

        void free(UUID whale) {
            Integer i = slots.remove(whale);
            if (i != null) {
                bySlot.remove((int) i);
                free.add((int) i);   // rebuilt from scratch when reused
                setDirty();
            }
        }

        static Data load(CompoundTag t, HolderLookup.Provider regs) {
            Data d = new Data();
            d.next = t.getInt("Next");
            for (int i : t.getIntArray("Free")) {
                d.free.add(i);
            }
            ListTag l = t.getList("Slots", Tag.TAG_COMPOUND);
            for (int k = 0; k < l.size(); k++) {
                CompoundTag c = l.getCompound(k);
                Slot s = new Slot(c.getInt("Index"), c.getUUID("Whale"));
                s.built = c.getBoolean("Built");
                if (c.contains("Dim")) {
                    s.dim = ResourceKey.create(Registries.DIMENSION, net.minecraft.resources.ResourceLocation.parse(c.getString("Dim")));
                    s.last = new Vec3(c.getDouble("X"), c.getDouble("Y"), c.getDouble("Z"));
                }
                d.slots.put(s.whale, s.index);
                d.bySlot.put(s.index, s);
            }
            return d;
        }

        @Override
        public CompoundTag save(CompoundTag t, HolderLookup.Provider regs) {
            t.putInt("Next", next);
            t.putIntArray("Free", free.toIntArray());
            ListTag l = new ListTag();
            for (Slot s : bySlot.values()) {
                CompoundTag c = new CompoundTag();
                c.putInt("Index", s.index);
                c.putUUID("Whale", s.whale);
                c.putBoolean("Built", s.built);
                if (s.dim != null && s.last != null) {
                    c.putString("Dim", s.dim.location().toString());
                    c.putDouble("X", s.last.x);
                    c.putDouble("Y", s.last.y);
                    c.putDouble("Z", s.last.z);
                }
                l.add(c);
            }
            t.put("Slots", l);
            return t;
        }
    }
}
