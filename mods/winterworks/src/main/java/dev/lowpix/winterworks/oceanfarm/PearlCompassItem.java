package dev.lowpix.winterworks.oceanfarm;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.registry.OceanFarmItems;
import io.netty.buffer.ByteBuf;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.Holder;
import net.minecraft.core.SectionPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureCheckResult;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.minecraft.world.level.levelgen.structure.placement.StructurePlacement;

/**
 * The Pearl Compass (docs/OCEAN_UPDATE.md section 13): its needle points to the nearest sunken treasure or deep
 * shipwreck, and once you are near, at its treasure chest. When every chest there has been opened it remembers the
 * wreck and points on to the next. It looks again when you have gone {@link #RESEARCH} blocks from where it last
 * looked (never more often than every {@link #COOLDOWN} ticks a player), out to {@link #RADIUS} chunks: the same
 * placement-grid search as /locate, walked ring by ring, skipping the wrecks it has seen emptied. Away from the
 * overworld's seas (no such wrecks) it spins. The target is the item component {@code winterworks:pearl_target}.
 */
public class PearlCompassItem extends Item {
    public static final int RESEARCH = 64, COOLDOWN = 100, RADIUS = 48, NEAR = 40, FOUND_MAX = 32;
    public static final List<ResourceKey<Structure>> TREASURES = List.of(
            ResourceKey.create(Registries.STRUCTURE, Winterworks.id("sunken_treasure")),
            ResourceKey.create(Registries.STRUCTURE, Winterworks.id("deep_shipwreck")));
    private static final Map<UUID, Long> LAST_SEARCH = new HashMap<>();

    /** What the compass points at, where it last searched, the wreck's box, and the wrecks it has seen emptied. */
    public record Target(Optional<GlobalPos> target, GlobalPos searchedFrom, BlockPos boxMin, BlockPos boxMax, long start, List<Long> found) {
        public static final Codec<Target> CODEC = RecordCodecBuilder.create(i -> i.group(
                GlobalPos.CODEC.optionalFieldOf("target").forGetter(Target::target),
                GlobalPos.CODEC.fieldOf("searched_from").forGetter(Target::searchedFrom),
                BlockPos.CODEC.fieldOf("box_min").forGetter(Target::boxMin),
                BlockPos.CODEC.fieldOf("box_max").forGetter(Target::boxMax),
                Codec.LONG.fieldOf("start").forGetter(Target::start),
                Codec.LONG.listOf().optionalFieldOf("found", List.of()).forGetter(Target::found)).apply(i, Target::new));
        public static final StreamCodec<ByteBuf, Target> STREAM_CODEC = StreamCodec.composite(
                GlobalPos.STREAM_CODEC.apply(ByteBufCodecs::optional), Target::target,
                GlobalPos.STREAM_CODEC, Target::searchedFrom,
                BlockPos.STREAM_CODEC, Target::boxMin,
                BlockPos.STREAM_CODEC, Target::boxMax,
                ByteBufCodecs.VAR_LONG, Target::start,
                ByteBufCodecs.VAR_LONG.apply(ByteBufCodecs.list()), Target::found,
                Target::new);

        public Target withTarget(GlobalPos t) {
            return new Target(Optional.of(t), searchedFrom, boxMin, boxMax, start, found);
        }
    }

    /** A wreck the search found: its box and its start chunk. */
    public record Found(BoundingBox box, long start) {}

    public PearlCompassItem(Properties p) {
        super(p);
    }

    /** The point the needle aims at on the client (null: it spins). */
    public static GlobalPos aim(ItemStack stack) {
        Target t = stack.get(OceanFarmItems.PEARL_TARGET);
        return t == null ? null : t.target().orElse(null);
    }

    @Override
    public void inventoryTick(ItemStack stack, Level level, Entity holder, int slot, boolean selected) {
        if (level instanceof ServerLevel server && holder instanceof Player player && (level.getGameTime() + slot) % 20 == 0) {
            update(stack, server, player, false);
        }
    }

    /** Re-aims the compass held by `player` (searching again if it must and may; `force` skips the cooldown). */
    public static void update(ItemStack stack, ServerLevel level, Player player, boolean force) {
        Target t = stack.get(OceanFarmItems.PEARL_TARGET);
        BlockPos at = player.blockPosition();
        boolean stale = t == null || !t.searchedFrom().dimension().equals(level.dimension())
                || !t.searchedFrom().pos().closerThan(at, RESEARCH);
        if (!stale && t.target().isPresent()) {
            BoundingBox box = BoundingBox.fromCorners(t.boxMin(), t.boxMax());
            if (box.inflatedBy(NEAR).isInside(at)) {
                ChestState chests = chests(level, box, at);
                if (chests.unopened != null) {
                    GlobalPos aim = GlobalPos.of(level.dimension(), chests.unopened);
                    if (!aim.equals(t.target().get())) {
                        stack.set(OceanFarmItems.PEARL_TARGET, t.withTarget(aim));
                    }
                } else if (chests.loaded && chests.seen > 0) {   // every chest there opened: on to the next wreck
                    List<Long> found = new ArrayList<>(t.found());
                    found.add(t.start());
                    while (found.size() > FOUND_MAX) {
                        found.remove(0);
                    }
                    t = new Target(Optional.empty(), t.searchedFrom(), t.boxMin(), t.boxMax(), Long.MIN_VALUE, found);
                    stack.set(OceanFarmItems.PEARL_TARGET, t);
                    stale = true;
                    force = true;
                }
            }
        }
        if (!stale) {
            return;
        }
        long now = level.getGameTime();
        Long last = LAST_SEARCH.get(player.getUUID());
        if (!force && last != null && now - last < COOLDOWN && now >= last) {
            return;
        }
        LAST_SEARCH.put(player.getUUID(), now);
        List<Long> found = t == null ? List.of() : t.found();
        Optional<Found> f = find(level, at, new HashSet<>(found), RADIUS);
        GlobalPos from = GlobalPos.of(level.dimension(), at);
        stack.set(OceanFarmItems.PEARL_TARGET, f.map(w -> {
            BlockPos c = w.box().getCenter();
            return new Target(Optional.of(GlobalPos.of(level.dimension(), new BlockPos(c.getX(), w.box().minY() + 1, c.getZ()))), from,
                    new BlockPos(w.box().minX(), w.box().minY(), w.box().minZ()), new BlockPos(w.box().maxX(), w.box().maxY(), w.box().maxZ()),
                    w.start(), found);
        }).orElse(new Target(Optional.empty(), from, BlockPos.ZERO, BlockPos.ZERO, Long.MIN_VALUE, found)));
    }

    private record ChestState(BlockPos unopened, int seen, boolean loaded) {}

    /** The chests inside `box` (in loaded chunks): the nearest not yet opened to `from`, how many there are, all loaded? */
    private static ChestState chests(ServerLevel level, BoundingBox box, BlockPos from) {
        BlockPos best = null;
        double bestD = Double.MAX_VALUE;
        int seen = 0;
        boolean loaded = true;
        for (int cx = box.minX() >> 4; cx <= box.maxX() >> 4; cx++) {
            for (int cz = box.minZ() >> 4; cz <= box.maxZ() >> 4; cz++) {
                if (!level.hasChunk(cx, cz)) {
                    loaded = false;
                    continue;
                }
                for (BlockEntity be : level.getChunk(cx, cz).getBlockEntities().values()) {
                    if (be instanceof ChestBlockEntity chest && box.isInside(be.getBlockPos())) {
                        seen++;
                        if (chest.getLootTable() != null) {
                            double d = be.getBlockPos().distSqr(from);
                            if (d < bestD) {
                                bestD = d;
                                best = be.getBlockPos();
                            }
                        }
                    }
                }
            }
        }
        return new ChestState(best, seen, loaded);
    }

    /**
     * The nearest sunken treasure or deep shipwreck to `from` within `radius` chunks whose start chunk isn't in `skip`:
     * the structures' own placement grids walked ring by ring (as /locate does), stopping once a ring can't be nearer.
     */
    public static Optional<Found> find(ServerLevel level, BlockPos from, Set<Long> skip, int radius) {
        var registry = level.registryAccess().registryOrThrow(Registries.STRUCTURE);
        var gen = level.getChunkSource().getGeneratorState();
        StructureManager sm = level.structureManager();
        int cx = SectionPos.blockToSectionCoord(from.getX()), cz = SectionPos.blockToSectionCoord(from.getZ());
        Found best = null;
        double bestD = Double.MAX_VALUE;
        for (ResourceKey<Structure> key : TREASURES) {
            Optional<Holder.Reference<Structure>> holder = registry.getHolder(key);
            if (holder.isEmpty()) {
                continue;
            }
            for (StructurePlacement placement : gen.getPlacementsForStructure(holder.get())) {
                if (!(placement instanceof RandomSpreadStructurePlacement spread)) {
                    continue;
                }
                int spacing = spread.spacing();
                int rings = radius / spacing + 1;
                for (int k = 0; k <= rings; k++) {
                    double ringNear = Math.max(0, (k - 1) * spacing * 16.0);
                    if (ringNear * ringNear > bestD) {
                        break;
                    }
                    for (int dx = -k; dx <= k; dx++) {
                        for (int dz = -k; dz <= k; dz++) {
                            if (Math.abs(dx) != k && Math.abs(dz) != k) {
                                continue;
                            }
                            ChunkPos cp = spread.getPotentialStructureChunk(gen.getLevelSeed(), cx + spacing * dx, cz + spacing * dz);
                            double ddx = cp.getMiddleBlockX() - from.getX(), ddz = cp.getMiddleBlockZ() - from.getZ();
                            double d = ddx * ddx + ddz * ddz;
                            if (d >= bestD || skip.contains(cp.toLong()) || d > (radius * 16.0) * (radius * 16.0)) {
                                continue;
                            }
                            if (sm.checkStructurePresence(cp, holder.get().value(), placement, false) == StructureCheckResult.START_NOT_PRESENT) {
                                continue;
                            }
                            ChunkAccess chunk = level.getChunk(cp.x, cp.z, ChunkStatus.STRUCTURE_STARTS);
                            StructureStart start = sm.getStartForStructure(SectionPos.bottomOf(chunk), holder.get().value(), chunk);
                            if (start != null && start.isValid()) {
                                best = new Found(start.getBoundingBox(), cp.toLong());
                                bestD = d;
                            }
                        }
                    }
                }
            }
        }
        return Optional.ofNullable(best);
    }
}
