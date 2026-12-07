package dev.lowpix.winterworks.oceanfarm;

import dev.lowpix.winterworks.Winterworks;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.SectionPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureCheckResult;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.minecraft.world.level.levelgen.structure.placement.StructurePlacement;

/**
 * The search for the nearest sunken treasure or deep shipwreck, for the Heart Crab's beam of glints (HermitCrab): the
 * structures' own placement grids walked ring by ring, as /locate does, out to {@link #RADIUS} chunks. Callers search
 * again only after moving {@link #RESEARCH} blocks.
 */
public final class TreasureSearch {
    public static final int RESEARCH = 64, RADIUS = 48;
    public static final List<ResourceKey<Structure>> TREASURES = List.of(
            ResourceKey.create(Registries.STRUCTURE, Winterworks.id("sunken_treasure")),
            ResourceKey.create(Registries.STRUCTURE, Winterworks.id("deep_shipwreck")));

    /** A wreck the search found: its box and its start chunk. */
    public record Found(BoundingBox box, long start) {}

    private TreasureSearch() {}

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
