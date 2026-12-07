package dev.lowpix.winterworks.end;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.registry.EndBlocks;
import dev.lowpix.winterworks.registry.EndSounds;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseFireBlock;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * What a falling meteorite does when it lands (docs/END_UPDATE.md section 16): a bright flash (client), the impact sound,
 * a shockwave that knocks back everything within {@link #SHOCK_RADIUS} blocks and burns the living (damage type
 * {@code winterworks:meteorite}), and a fresh smoking crater of meteorite round a glowing core (end.Meteorite's crater;
 * the core is a meteorite_core one time in three, {@link #hasCore}) with fires on its floor. In a safe zone (the main
 * island, within {@link #SAFE_RADIUS} blocks of the End's centre, or in or by a structure) it only flashes and booms:
 * no blocks change, nothing is hurt or pushed.
 *
 * <p>A meteor summoned by the Monolith Wand lands with {@link #wandImpact} instead (docs/END_UPDATE.md section 17): a
 * blast of {@link #WAND_RADIUS} blocks that hurts, burns and throws back everything but its caster, a flash of real
 * light (endgear.ImpactLightBlock), and a small scorched crater only if the mobGriefing rule allows (and the caster may
 * build there): no meteorite blocks, so the wand is no meteorite farm.
 */
public final class MeteorImpact {
    /** Blocks from (0, 0) in the End where meteors never hurt anything or dig craters. */
    public static final int SAFE_RADIUS = 1000;
    /** How far from a structure's pieces a crater keeps away. */
    public static final int STRUCTURE_MARGIN = 14;
    public static final double SHOCK_RADIUS = 10.0;
    /** Damage at the heart of the shockwave (falling off to nothing at its edge); it also sets the living on fire. */
    public static final float SHOCK_DAMAGE = 10f;
    public static final int MAX_BURN_SECONDS = 8;
    /** The wand meteor's blast: its radius, its damage at the heart and at the edge, the crater's radius. */
    public static final double WAND_RADIUS = 6.0;
    public static final float WAND_DAMAGE = 12f, WAND_EDGE_DAMAGE = 3f;
    public static final double WAND_CRATER = 2.6;
    public static final ResourceKey<DamageType> DAMAGE = ResourceKey.create(Registries.DAMAGE_TYPE, Winterworks.id("meteorite"));

    private MeteorImpact() {}

    /** One time in three a crater's heart is a meteorite_core (else plain meteorite), by the meteor's seed. */
    public static boolean hasCore(long seed) {
        return Math.floorMod(EndGen.mix(seed ^ 0x5DEECE66DL), 3L) == 0;
    }

    /** The End's main island: no meteor harm within SAFE_RADIUS blocks of (0, 0) there. */
    public static boolean mainIsland(Level level, double x, double z) {
        return level.dimension() == Level.END && x * x + z * z < (double) SAFE_RADIUS * SAFE_RADIUS;
    }

    /** Whether a meteor landing on `pos` must leave the world alone: the main island, or in or near a structure. */
    public static boolean safe(ServerLevel level, BlockPos pos) {
        return mainIsland(level, pos.getX() + 0.5, pos.getZ() + 0.5) || nearStructure(level, pos, STRUCTURE_MARGIN);
    }

    /** Is any piece of a generated structure within `margin` blocks of `pos`? (Only loaded chunks are looked at.) */
    public static boolean nearStructure(ServerLevel level, BlockPos pos, int margin) {
        BoundingBox box = new BoundingBox(pos.getX() - margin, pos.getY() - margin, pos.getZ() - margin, pos.getX() + margin,
                pos.getY() + margin, pos.getZ() + margin);
        for (int cx = box.minX() >> 4; cx <= box.maxX() >> 4; cx++) {
            for (int cz = box.minZ() >> 4; cz <= box.maxZ() >> 4; cz++) {
                ChunkAccess chunk = level.getChunk(cx, cz, ChunkStatus.STRUCTURE_REFERENCES, false);
                if (chunk == null || !chunk.hasAnyStructureReferences()) {
                    continue;
                }
                ChunkPos at = new ChunkPos(cx, cz);
                for (Map.Entry<Structure, ?> e : chunk.getAllReferences().entrySet()) {
                    for (StructureStart start : level.structureManager().startsForStructure(at, s -> s == e.getKey())) {
                        for (StructurePiece piece : start.getPieces()) {
                            if (piece.getBoundingBox().intersects(box)) {
                                return true;
                            }
                        }
                    }
                }
            }
        }
        return false;
    }

    /**
     * The landing at `at` (on the block `hit`): sound, and unless `safe` the shockwave and the crater. Returns the crater's
     * heart (a meteorite_core or meteorite), or null when safe.
     */
    @Nullable
    public static BlockPos impact(ServerLevel level, Vec3 at, BlockPos hit, long seed, boolean safe, @Nullable Entity meteor) {
        level.playSound(null, at.x, at.y, at.z, EndSounds.METEOR_IMPACT, SoundSource.WEATHER, 8f, 0.85f + level.random.nextFloat() * 0.15f);
        level.playSound(null, at.x, at.y, at.z, SoundEvents.GENERIC_EXPLODE.value(), SoundSource.WEATHER, 6f, 0.55f);
        if (safe) {
            return null;
        }
        shockwave(level, at, meteor);
        return crater(level, hit, seed);
    }

    /** Knocks back everything within SHOCK_RADIUS of `at` (not flying creative players) and hurts and burns the living. */
    public static void shockwave(ServerLevel level, Vec3 at, @Nullable Entity meteor) {
        DamageSource damage = new DamageSource(level.registryAccess().registryOrThrow(Registries.DAMAGE_TYPE).getHolderOrThrow(DAMAGE), meteor);
        AABB box = new AABB(at, at).inflate(SHOCK_RADIUS);
        for (Entity e : level.getEntities(meteor, box, e -> e.isAlive() && !e.isSpectator())) {
            Vec3 c = e.getBoundingBox().getCenter();
            double d = c.distanceTo(at);
            if (d > SHOCK_RADIUS) {
                continue;
            }
            double k = 1.0 - d / SHOCK_RADIUS;
            Vec3 out = new Vec3(c.x - at.x, 0, c.z - at.z);
            out = out.lengthSqr() < 1e-4 ? new Vec3(level.random.nextDouble() - 0.5, 0, level.random.nextDouble() - 0.5).normalize() : out.normalize();
            if (e instanceof LivingEntity living) {
                living.hurt(damage, (float) (SHOCK_DAMAGE * k));
                boolean invulnerable = e instanceof Player p && p.getAbilities().invulnerable;
                if (!invulnerable && !e.fireImmune()) {
                    e.igniteForSeconds((float) Math.max(2.0, MAX_BURN_SECONDS * k));
                }
            }
            if (!(e instanceof Player p && p.getAbilities().flying)) {
                e.push(out.x * (0.5 + 1.6 * k), 0.3 + 0.6 * k, out.z * (0.5 + 1.6 * k));
                e.hurtMarked = true;
            }
        }
    }

    /**
     * A fresh crater where the meteor struck `hit` (end.Meteorite's, shaped by `seed`): a bowl with a thrown-up rim, a
     * half-buried cluster of meteorite round its heart, fragments flung about, and fires on the floor. The heart is a
     * meteorite_core only if {@link #hasCore}. Returns the heart.
     */
    public static BlockPos crater(ServerLevel level, BlockPos hit, long seed) {
        EndWriter w = EndWriter.unclipped(level);
        int ground = Meteorite.surface(w, hit.getX(), hit.getY(), hit.getZ());
        if (ground == Integer.MIN_VALUE) {
            ground = hit.getY();
        }
        BlockPos heart = Meteorite.crater(w, hit.getX(), ground + 1, hit.getZ(), seed);
        if (!hasCore(seed)) {
            level.setBlock(heart, EndBlocks.METEORITE.defaultBlockState(), 3);
        }
        // fresh: fires licking the floor of the bowl
        var r = level.random;
        for (int i = 0; i < 14; i++) {
            double a = r.nextDouble() * Math.PI * 2, d = 2.5 + r.nextDouble() * 6.5;
            int x = heart.getX() + (int) Math.round(Math.cos(a) * d), z = heart.getZ() + (int) Math.round(Math.sin(a) * d);
            int y = Meteorite.surface(w, x, heart.getY() + 3, z);
            if (y == Integer.MIN_VALUE) {
                continue;
            }
            BlockPos above = new BlockPos(x, y + 1, z);
            if (level.getBlockState(above).isAir()) {
                level.setBlock(above, BaseFireBlock.getState(level, above), 11);
            }
        }
        return heart;
    }

    // ------------------------------------------------------------------------------------------------ the wand's meteor

    /**
     * A wand meteor lands at `at` on the block `hit`: the boom, the blast (sparing `owner`), the flash of light, and the
     * crater if mobGriefing allows. Returns true if it dug a crater.
     */
    public static boolean wandImpact(ServerLevel level, Vec3 at, BlockPos hit, @Nullable Entity owner, @Nullable Entity meteor) {
        level.playSound(null, at.x, at.y, at.z, EndSounds.METEOR_IMPACT, SoundSource.PLAYERS, 5f, 0.95f + level.random.nextFloat() * 0.1f);
        level.playSound(null, at.x, at.y, at.z, SoundEvents.GENERIC_EXPLODE.value(), SoundSource.PLAYERS, 3f, 0.7f);
        wandBlast(level, at, owner, meteor);
        boolean grief = level.getGameRules().getBoolean(GameRules.RULE_MOBGRIEFING)
                && !(owner instanceof Player p && !level.mayInteract(p, hit));
        if (grief) {
            wandCrater(level, hit);
        }
        dev.lowpix.winterworks.endgear.ImpactLightBlock.flash(level, BlockPos.containing(at.x, at.y + 0.5, at.z), 15);
        for (int i = 0; i < 4; i++) {   // a ring of light round it, so the whole blast lights up
            double a = i * Math.PI / 2 + Math.PI / 4;
            dev.lowpix.winterworks.endgear.ImpactLightBlock.flash(level, BlockPos.containing(at.x + Math.cos(a) * 3.5, at.y + 1.2,
                    at.z + Math.sin(a) * 3.5), 13);
        }
        return grief;
    }

    /**
     * Hurts (from {@link #WAND_DAMAGE} at the heart to {@link #WAND_EDGE_DAMAGE} at the edge), burns and throws back
     * everything living within {@link #WAND_RADIUS} of `at` but `owner` (whose kill it is), and pushes loose things.
     */
    public static void wandBlast(ServerLevel level, Vec3 at, @Nullable Entity owner, @Nullable Entity meteor) {
        DamageSource damage = new DamageSource(level.registryAccess().registryOrThrow(Registries.DAMAGE_TYPE).getHolderOrThrow(DAMAGE), meteor,
                owner);
        AABB box = new AABB(at, at).inflate(WAND_RADIUS);
        for (Entity e : level.getEntities(meteor, box, e -> e.isAlive() && !e.isSpectator() && e != owner)) {
            Vec3 c = e.getBoundingBox().getCenter();
            double d = Math.max(0, c.distanceTo(at) - e.getBbWidth() * 0.5);
            if (d > WAND_RADIUS) {
                continue;
            }
            double k = 1.0 - d / WAND_RADIUS;
            Vec3 out = new Vec3(c.x - at.x, 0, c.z - at.z);
            out = out.lengthSqr() < 1e-4 ? new Vec3(level.random.nextDouble() - 0.5, 0, level.random.nextDouble() - 0.5).normalize() : out.normalize();
            if (e instanceof LivingEntity living) {
                living.hurt(damage, (float) (WAND_EDGE_DAMAGE + (WAND_DAMAGE - WAND_EDGE_DAMAGE) * k));
                boolean invulnerable = e instanceof Player p && p.getAbilities().invulnerable;
                if (!invulnerable && !e.fireImmune()) {
                    e.igniteForSeconds((float) Math.max(1.0, 4.0 * k));
                }
            }
            if (!(e instanceof Player p && p.getAbilities().flying)) {
                e.push(out.x * (0.4 + 1.3 * k), 0.3 + 0.55 * k, out.z * (0.4 + 1.3 * k));
                e.hurtMarked = true;
            }
        }
    }

    /**
     * A small scorched crater where a wand meteor struck `hit`: a bowl {@link #WAND_CRATER} blocks across and up to two
     * deep (sturdy blocks, fluids and blocks with contents are left alone), a hot magma heart, scorched blackstone
     * and basalt flecks round its floor and a few flames on the rim. Returns the heart.
     */
    public static BlockPos wandCrater(ServerLevel level, BlockPos hit) {
        var r = level.random;
        int R = (int) Math.ceil(WAND_CRATER);
        BlockPos heart = hit;
        for (int dx = -R; dx <= R; dx++) {
            for (int dz = -R; dz <= R; dz++) {
                double d = Math.sqrt(dx * dx + dz * dz);
                if (d > WAND_CRATER) {
                    continue;
                }
                int depth = (int) Math.round(2.0 * (1.0 - (d / WAND_CRATER) * (d / WAND_CRATER)) - 0.1 * r.nextDouble());
                // the column's surface near the struck block
                BlockPos floor = null;
                for (int dy = 2; dy >= -3; dy--) {
                    BlockPos p = hit.offset(dx, dy, dz);
                    if (!level.getBlockState(p).isAir()) {
                        floor = p;
                        break;
                    }
                }
                if (floor == null) {
                    continue;
                }
                // dig `depth` blocks out of it, stopping at anything sturdy
                for (int n = 0; n < depth && diggable(level, floor, level.getBlockState(floor)); n++) {
                    level.setBlock(floor, Blocks.AIR.defaultBlockState(), 3);
                    floor = floor.below();
                }
                if (dx == 0 && dz == 0) {
                    heart = floor;
                }
                if (!diggable(level, floor, level.getBlockState(floor))) {
                    continue;
                }
                if (dx == 0 && dz == 0) {
                    level.setBlock(floor, Blocks.MAGMA_BLOCK.defaultBlockState(), 3);
                } else if (d < 1.5 ? r.nextInt(3) > 0 : r.nextInt(3) == 0) {
                    level.setBlock(floor, (r.nextBoolean() ? Blocks.BLACKSTONE : Blocks.BASALT).defaultBlockState(), 3);
                }
            }
        }
        for (int i = 0; i < 5; i++) {   // flames licking the rim
            double a = r.nextDouble() * Math.PI * 2, d = WAND_CRATER - 0.3 + r.nextDouble() * 1.2;
            BlockPos column = heart.offset((int) Math.round(Math.cos(a) * d), 3, (int) Math.round(Math.sin(a) * d));
            for (int dy = 0; dy > -6; dy--) {
                BlockPos p = column.offset(0, dy, 0);
                if (!level.getBlockState(p).isAir() && level.getBlockState(p.above()).isAir()) {
                    if (level.getBlockState(p).isFaceSturdy(level, p, net.minecraft.core.Direction.UP)) {
                        level.setBlock(p.above(), BaseFireBlock.getState(level, p.above()), 11);
                    }
                    break;
                }
            }
        }
        return heart;
    }

    /** May a wand meteor dig this block? Not bedrock-hard, blast-proof, with contents, or a fluid. */
    public static boolean diggable(ServerLevel level, BlockPos p, BlockState s) {
        float hard = s.getDestroySpeed(level, p);
        return !s.isAir() && hard >= 0 && hard < 50f && s.getBlock().getExplosionResistance() < 1200f && !s.hasBlockEntity()
                && s.getFluidState().isEmpty() && !s.is(dev.lowpix.winterworks.registry.EndBlocks.IMPACT_LIGHT);
    }
}
