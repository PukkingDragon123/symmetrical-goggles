package dev.lowpix.winterworks.ocean;

import dev.lowpix.winterworks.Winterworks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.KelpBlock;
import net.minecraft.world.level.block.SeaPickleBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceSerializationContext;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceType;

/**
 * The sunken outer courtyard round a reworked ocean monument (docs/OCEAN_UPDATE.md section 7.9, round 2): a paved
 * ring {@link #RING} blocks wide sunk to the monument's foot, the sea floor dug out over it and the bank held back by a
 * brick retaining wall with lantern posts; rings of dark prismarine and sea lanterns set in the paving, cracked and missing
 * slabs, rubble, kelp, seagrass, coral and sea pickles. Where the floor falls away the paving stands on prismarine
 * footings, and where it is far below the paving simply breaks off. A piece of its own (added to every new monument by
 * mixin.ocean.MonumentStructureMixin, kept when a saved monument is rebuilt on load), so the chunks round the building
 * get it too; old monuments (saved without it) are left as they were.
 */
public class MonumentCourtyard extends StructurePiece {
    public static final StructurePieceType TYPE = Registry.register(BuiltInRegistries.STRUCTURE_PIECE, Winterworks.id("monument_courtyard"),
            (StructurePieceType.ContextlessType) MonumentCourtyard::new);
    /** How far the courtyard reaches out from the building, and how high over its paving the floor is dug out. */
    public static final int RING = 14, DIG = 24, FOOTING = 10;
    private static final BlockState WATER = Blocks.WATER.defaultBlockState();

    /** For a monument building with box `building`. */
    public MonumentCourtyard(BoundingBox building) {
        super(TYPE, 0, new BoundingBox(building.minX() - RING, building.minY() - FOOTING - 1, building.minZ() - RING,
                building.maxX() + RING, building.minY() + DIG + 1, building.maxZ() + RING));
    }

    public MonumentCourtyard(CompoundTag tag) {
        super(TYPE, tag);
    }

    @Override
    protected void addAdditionalSaveData(StructurePieceSerializationContext ctx, CompoundTag tag) {}

    /** The building this courtyard surrounds. */
    public BoundingBox building() {
        BoundingBox b = getBoundingBox();
        return new BoundingBox(b.minX() + RING, b.minY() + FOOTING + 1, b.minZ() + RING, b.maxX() - RING, b.minY() + FOOTING + 1 + 22,
                b.maxZ() - RING);
    }

    /** The paving's height (the monument's foot). */
    public int floorY() {
        return building().minY();
    }

    /** How far (x, z) is out from the building (Chebyshev; 0 inside it). */
    public int ring(int x, int z) {
        BoundingBox b = building();
        int dx = Math.max(b.minX() - x, x - b.maxX()), dz = Math.max(b.minZ() - z, z - b.maxZ());
        return Math.max(0, Math.max(dx, dz));
    }

    @Override
    public void postProcess(WorldGenLevel level, StructureManager structures, ChunkGenerator generator, RandomSource random, BoundingBox chunk,
                            ChunkPos chunkPos, BlockPos pivot) {
        BoundingBox b = building();
        long seed = OceanGen.hash(0xC0A7, b.minX(), b.minY(), b.minZ(), 3);
        OceanGen.Noises n = OceanGen.noises(level.getSeed());
        int fy = floorY();
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int x = Math.max(chunk.minX(), boundingBox.minX()); x <= Math.min(chunk.maxX(), boundingBox.maxX()); x++) {
            for (int z = Math.max(chunk.minZ(), boundingBox.minZ()); z <= Math.min(chunk.maxZ(), boundingBox.maxZ()); z++) {
                int d = ring(x, z);
                if (d <= 0 || d > RING) {
                    continue;
                }
                column(level, seed, n, p, x, z, d, fy);
            }
        }
    }

    private void column(WorldGenLevel level, long seed, OceanGen.Noises n, BlockPos.MutableBlockPos p, int x, int z, int d, int fy) {
        // the floor under the paving: how far down to solid ground (footings reach FOOTING blocks at most)
        int ground = fy;
        while (ground > fy - FOOTING - 1 && open(level.getBlockState(p.set(x, ground, z)))) {
            ground--;
        }
        boolean held = !open(level.getBlockState(p.set(x, ground, z)));
        float r = OceanGen.rnd(seed, x, 0, z, 1);
        boolean rim = d == RING - 1;
        if (d >= RING) {
            return;   // the bank beyond the rim stays as it is
        }
        // dig out the sea floor above the paving (rock, sediment, ores, plants; never another structure's blocks), all the
        // way up: no overhangs; the rim keeps the bank's height as a retaining wall
        int sea = MonumentRework.seaLevel(level), bank = fy;
        for (int y = fy + 1; y <= fy + DIG; y++) {
            BlockState s = level.getBlockState(p.set(x, y, z));
            if (diggable(s)) {
                bank = y;
                level.setBlock(p, y < sea ? WATER : Blocks.AIR.defaultBlockState(), OceanGen.FLAGS);
            }
        }
        BlockState over = level.getBlockState(p.set(x, fy + DIG + 1, z));   // sand left hanging over the dig would fall
        if (OceanGen.loose(over) && open(level.getBlockState(p.set(x, fy + DIG, z)))) {
            level.setBlock(p.set(x, fy + DIG + 1, z), OceanGen.settled(over), OceanGen.FLAGS);
        }
        if (!held) {
            return;   // the floor falls away far below: the paving has broken off here
        }
        // footings down to the ground
        for (int y = ground + 1; y < fy; y++) {
            level.setBlock(p.set(x, y, z), Blocks.PRISMARINE.defaultBlockState(), OceanGen.FLAGS);
        }
        // the paving
        BlockState pave;
        if (rim) {
            pave = Blocks.DARK_PRISMARINE.defaultBlockState();
        } else if (d % 4 == 2 && Math.floorMod(x + z, 6) == 0) {
            pave = Blocks.SEA_LANTERN.defaultBlockState();   // a ring of lights in the floor
        } else if (d % 4 == 0) {
            pave = Blocks.DARK_PRISMARINE.defaultBlockState();
        } else {
            double moss = n.at(10, x, z, 0.15);
            pave = moss > 0.35 ? Blocks.PRISMARINE.defaultBlockState() : Blocks.PRISMARINE_BRICKS.defaultBlockState();
        }
        if (!rim && r < 0.05f) {
            pave = level.getBlockState(p.set(x, fy - 1, z)).isAir() ? Blocks.PRISMARINE.defaultBlockState() : Blocks.GRAVEL.defaultBlockState();
        }
        level.setBlock(p.set(x, fy, z), pave, OceanGen.FLAGS);
        // the rim: a brick wall holding back the bank (as high as the floor was, a broken top), a lantern post every so often
        if (rim) {
            BoundingBox b = building();
            int along = (x == b.minX() - d || x == b.maxX() + d) ? z : x;
            boolean post = Math.floorMod(along, 9) == 0;
            double edge = n.at(9, x, z, 0.12);
            int wall = Math.max(1, Math.min(bank - fy, 9)) - (edge < -0.3 ? 1 : 0) - (int) (OceanGen.rnd(seed, x, 1, z, 2) * 1.6);
            int h = post ? Math.max(3, wall + 1) : Math.max(1, wall);
            for (int y = 1; y <= h; y++) {
                BlockState st = post ? (y == h ? Blocks.SEA_LANTERN.defaultBlockState() : Blocks.DARK_PRISMARINE.defaultBlockState())
                        : y % 4 == 0 ? Blocks.DARK_PRISMARINE.defaultBlockState() : Blocks.PRISMARINE_BRICKS.defaultBlockState();
                level.setBlock(p.set(x, fy + y, z), st, OceanGen.FLAGS);
            }
            return;
        }
        // on the paving: rubble, kelp, seagrass, coral, sea pickles
        BlockState on = null;
        float k = OceanGen.rnd(seed, x, 2, z, 3);
        if (k < 0.04f) {
            on = MonumentExterior.rubble(seed, x, fy + 1, z, fy + 1 < MonumentRework.seaLevel(level));
        } else if (k < 0.09f && level.getBlockState(p.set(x, fy + 1, z)).is(Blocks.WATER) && fy + 1 < MonumentRework.seaLevel(level)) {
            int h = 3 + (int) (OceanGen.rnd(seed, x, 3, z, 4) * 9);
            for (int y = 1; y <= h && fy + y < MonumentRework.seaLevel(level) - 1; y++) {
                level.setBlock(p.set(x, fy + y, z), y == h ? Blocks.KELP.defaultBlockState().setValue(KelpBlock.AGE, 22)
                        : Blocks.KELP_PLANT.defaultBlockState(), OceanGen.FLAGS);
            }
            return;
        } else if (k < 0.2f) {
            on = Blocks.SEAGRASS.defaultBlockState();
        } else if (k < 0.215f) {
            on = Blocks.SEA_PICKLE.defaultBlockState().setValue(SeaPickleBlock.PICKLES, 1 + (int) (k * 1000) % 4);
        } else if (k < 0.26f && d > RING - 5) {
            on = Blocks.BRAIN_CORAL_FAN.defaultBlockState();
        }
        if (on != null && level.getBlockState(p.set(x, fy + 1, z)).is(Blocks.WATER) && fy + 1 < MonumentRework.seaLevel(level)) {
            level.setBlock(p, on, OceanGen.FLAGS);
        }
    }

    /** Sea floor that may be dug out over the courtyard: rock, sediment, ores and plants (never a structure's blocks). */
    private static boolean diggable(BlockState s) {
        return !s.hasBlockEntity() && (OceanGen.natural(s) || s.is(net.fabricmc.fabric.api.tag.convention.v2.ConventionalBlockTags.ORES)
                || s.is(net.minecraft.tags.BlockTags.DIRT) || s.is(net.minecraft.tags.BlockTags.SAND) || s.is(Blocks.SEAGRASS)
                || s.is(Blocks.TALL_SEAGRASS) || s.is(Blocks.KELP) || s.is(Blocks.KELP_PLANT) || s.is(Blocks.GRANITE) || s.is(Blocks.DIORITE)
                || s.is(Blocks.ANDESITE));
    }

    private static boolean open(BlockState s) {
        return s.isAir() || s.is(Blocks.WATER) || s.is(Blocks.SEAGRASS) || s.is(Blocks.TALL_SEAGRASS) || s.is(Blocks.KELP)
                || s.is(Blocks.KELP_PLANT);
    }

    public static void init() {}
}
