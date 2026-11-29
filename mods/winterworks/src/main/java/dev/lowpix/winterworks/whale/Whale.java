package dev.lowpix.winterworks.whale;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.ocean.CalmSeas;
import dev.lowpix.winterworks.ocean.Trust;
import dev.lowpix.winterworks.registry.OceanBlocks;
import dev.lowpix.winterworks.registry.OceanItems;
import dev.lowpix.winterworks.registry.OceanParticles;
import dev.lowpix.winterworks.registry.OceanSounds;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.tags.ItemTags;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.AnimationState;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.AbstractFish;
import net.minecraft.world.entity.animal.Squid;
import net.minecraft.world.entity.animal.WaterAnimal;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jetbrains.annotations.Nullable;

/**
 * The whale (docs/OCEAN_UPDATE.md section 8; ROUND_2.md 7.7, 7.8, 7.10): a natural sperm whale 37 blocks long that
 * swims the deep oceans with slow turns, surfaces to breathe and spouts, lunge-feeds on fish schools and food in the
 * water, and carries a buildable {@link WhaleDeck} on its flat back. Calves ({@link #isCalf}) follow their mother.
 * <p>
 * Steering is a small state machine ({@link Mode}) that sets a heading, a depth and a speed; the whale turns toward the
 * heading a degree or so a tick and moves itself (no pathfinding). While its deck has blocks it keeps its back at the
 * surface, level, and turns in 90-degree steps, carrying the grid (and everyone standing on it) round with it.
 * Its body beyond the 9 x 6 hitbox is {@link WhalePart} boxes. Damage from outside is cut by 90%; from inside (the
 * belly, {@link WhaleBelly}) it isn't. Care (irritation, barnacles, hunger, a dirty stomach) is separate from taming
 * (a lure and a goat-horn song, {@link Song}); a tamed whale answers its bound Nautilus Horn.
 */
public class Whale extends WaterAnimal implements CalmSeas.Calmable {
    // ---------------------------------------------------------------------------------------------- the art's points
    /** How far in front of the mouth the lunge's current reaches, and the throat where things are swallowed. */
    public static final double SUCTION_RANGE = 12, SWALLOW_RADIUS = 3.2;

    static final String[] VARIANTS = {"slate", "blue", "dusk", "white"};
    public static final int SLATE = 0, BLUE = 1, DUSK = 2, WHITE = 3;

    // ---------------------------------------------------------------------------------------------- synced state
    private static final EntityDataAccessor<Byte> VARIANT = SynchedEntityData.defineId(Whale.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<Byte> FLAGS = SynchedEntityData.defineId(Whale.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<Byte> SPECIES = SynchedEntityData.defineId(Whale.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<CompoundTag> DECK_SYNC = SynchedEntityData.defineId(Whale.class, EntityDataSerializers.COMPOUND_TAG);
    private static final int F_CALF = 1, F_MOUTH = 2, F_SING = 4, F_TAMED = 8, F_ANGRY = 16;
    /** Entity events (client animations). */
    public static final byte EV_BREATHE = 70, EV_LUNGE = 71, EV_SHAKE = 72, EV_TAMED = 73, EV_EAT = 74;

    // ---------------------------------------------------------------------------------------------- tuning
    public static final int MAX_BREATH = 2400, SURFACE_STAY = 200, GROW_TICKS = 72000;
    public static final int MOUTH_OPEN_TICKS = 200, LUNGE_TICKS = 30, SHAKE_TICKS = 40;
    public static final int BEAT = 40, BEAT_TOLERANCE = 14;
    public static final double LURE_RANGE = 96, HORN_RANGE = 96;
    static final float CRUISE = 0.11f, DECK_CRUISE = 0.07f, LUNGE_SPEED = 0.26f;

    public enum Mode { WANDER, SURFACE, LURED, SONG, FLEE, FOLLOW, COMMAND, HOLD, ANGRY }

    // ---------------------------------------------------------------------------------------------- client animation
    public final AnimationState breatheAnim = new AnimationState(), lungeAnim = new AnimationState(), shakeAnim = new AnimationState(),
            mouthCloseAnim = new AnimationState(), mouthOpenAnim = new AnimationState(), tamedAnim = new AnimationState();
    /** 0..1 swim blend (idle to swim), eased on the client. */
    public float swimBlend, swimBlendO;
    private boolean wasMouthOpen;

    // ---------------------------------------------------------------------------------------------- server state
    public final WhaleDeck deck = new WhaleDeck(WhaleSpecies.BLUE.shape(false).deck);
    /** The shape the parts were made for. */
    private WhaleShape partsShape;
    private WhalePart[] parts;
    private boolean deckDirty, registered, inTick;
    private int syncedVersion = -1;
    private WhaleFrame frame;
    private AABB reach;
    private long frameTick = Long.MIN_VALUE;

    Mode mode = Mode.WANDER;
    private float speed, wanderYaw;
    private int wanderTimer, probeTimer, turnCooldown, modeTicks;
    private double surfaceTop = Double.NaN, floorY = Double.NaN;
    private int breath = MAX_BREATH, surfaceTicks, spoutTimer;
    private float irritation, hunger = 20, dirt;
    private int barnacleTimer = 3000, ambergrisTimer = 24000, mouthTimer = 7200, mouthOpenTicks, lungeTicks, lungeCooldown = 200,
            shakeTicks, shakeCooldown = 600, age, lureCooldown, angerTicks;
    @Nullable private UUID mother, owner, horn, angerTarget;
    @Nullable private BlockPos lure;
    @Nullable private Vec3 home;
    private float commandYaw;
    private long commandUntil;
    @Nullable Song song;
    /** Entities just spat out (no re-swallowing for a while): id -> game time. */
    final java.util.Map<Integer, Long> ejected = new java.util.HashMap<>();
    /** Set while damage comes from inside (the belly): not cut. */
    private boolean insideHurt;

    public Whale(EntityType<? extends WaterAnimal> type, Level level) {
        super(type, level);
        noCulling = true;
        parts = makeParts(WhaleSpecies.BLUE.shape(false));
        partsShape = WhaleSpecies.BLUE.shape(false);
    }

    private WhalePart[] makeParts(WhaleShape shape) {
        WhalePart[] out = new WhalePart[shape.slices.length];
        for (int i = 0; i < out.length; i++) {
            double[] sl = shape.slices[i];
            out[i] = new WhalePart(this, shape.model + "_" + i, sl[0], sl[1], sl[2], sl[3], sl[4]);
        }
        return out;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Mob.createMobAttributes().add(Attributes.MAX_HEALTH, 600.0).add(Attributes.ATTACK_DAMAGE, 8.0)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1.0).add(Attributes.MOVEMENT_SPEED, 1.0).add(Attributes.FOLLOW_RANGE, 48.0);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder b) {
        super.defineSynchedData(b);
        b.define(VARIANT, (byte) 0);
        b.define(FLAGS, (byte) 0);
        b.define(SPECIES, (byte) 0);
        b.define(DECK_SYNC, new CompoundTag());
    }

    // ---------------------------------------------------------------------------------------------- accessors

    public int getVariant() {
        return Mth.clamp(entityData.get(VARIANT), 0, 3);
    }

    public void setVariant(int v) {
        entityData.set(VARIANT, (byte) Mth.clamp(v, 0, 3));
    }

    public String variantName() {
        return VARIANTS[getVariant()];
    }

    private boolean flag(int f) {
        return (entityData.get(FLAGS) & f) != 0;
    }

    private void flag(int f, boolean on) {
        byte b = entityData.get(FLAGS);
        entityData.set(FLAGS, (byte) (on ? b | f : b & ~f));
    }

    public boolean isCalf() {
        return flag(F_CALF);
    }

    public void setCalf(boolean calf) {
        flag(F_CALF, calf);
        refreshDimensions();
        matchParts();
    }

    /** Matches the part boxes and the deck to the species' and age's body. */
    private void matchParts() {
        WhaleShape want = shape();
        if (parts == null || partsShape != want) {
            parts = makeParts(want);
            partsShape = want;
            reach = null;
        }
        deck.setOrigin(species().shape(false).deck);
    }

    public WhaleSpecies species() {
        return WhaleSpecies.byIndex(entityData.get(SPECIES));
    }

    public void setSpecies(WhaleSpecies s) {
        entityData.set(SPECIES, (byte) s.ordinal());
        refreshDimensions();
        matchParts();
    }

    /** A calf's hitbox against the adult's 9 x 6 (it is drawn at its own size): its height against its mother's. */
    public float calfScale() {
        WhaleSpecies s = species();
        return (float) Mth.clamp(s.shape(true).maxY / Math.max(1, s.shape(false).maxY), 0.25, 0.7);
    }

    /** How long it holds its breath (a sperm whale dives deep and long). */
    public int maxBreath() {
        return species() == WhaleSpecies.SPERM ? MAX_BREATH * 2 : MAX_BREATH;
    }

    @Override
    public boolean isBaby() {
        return isCalf();
    }

    @Override
    public float getAgeScale() {
        return isCalf() ? calfScale() : 1f;
    }

    public boolean isMouthOpen() {
        return flag(F_MOUTH);
    }

    public boolean isSinging() {
        return flag(F_SING);
    }

    public boolean isTamed() {
        return flag(F_TAMED);
    }

    public boolean isAngry() {
        return flag(F_ANGRY);
    }

    @Nullable
    public UUID owner() {
        return owner;
    }

    @Nullable
    public UUID hornId() {
        return horn;
    }

    @Nullable
    public UUID mother() {
        return mother;
    }

    public void setMother(@Nullable UUID m) {
        mother = m;
    }

    public float irritation() {
        return irritation;
    }

    public void setIrritation(float v) {
        irritation = Mth.clamp(v, 0f, 100f);
    }

    public float hunger() {
        return hunger;
    }

    public void setHunger(float v) {
        hunger = Mth.clamp(v, 0f, 100f);
    }

    public float dirt() {
        return dirt;
    }

    public void setDirt(float v) {
        dirt = Mth.clamp(v, 0f, 100f);
    }

    public int breath() {
        return breath;
    }

    public void setBreath(int b) {
        breath = Mth.clamp(b, 0, maxBreath());
    }

    public Mode mode() {
        return mode;
    }

    @Nullable
    public Song song() {
        return song;
    }

    public WhalePart[] parts() {
        return parts;
    }

    /** True while the deck has blocks other than barnacles: level at the surface, turning in 90-degree steps. */
    public boolean decked() {
        return deck.built() > 0;
    }

    /** The body shape and the art's points for this whale (the calf's model is its own). */
    public WhaleShape shape() {
        return species().shape(isCalf());
    }

    Vec3 pivot() {
        return shape().pivot;
    }

    public Vec3 mouthLocal() {
        return shape().mouth;
    }

    public Vec3 spoutLocal() {
        return shape().spout;
    }

    // ---------------------------------------------------------------------------------------------- frames

    /** This tick's body frame (cached per tick). */
    public WhaleFrame frame() {
        long t = level().getGameTime();
        if (frame == null || frameTick != t || frame.x() != getX() || frame.y() != getY() || frame.z() != getZ()
                || frame.yawDeg() != getYRot() || frame.pitchDeg() != getXRot()) {
            Vec3 p = pivot();
            frame = WhaleFrame.of(getX(), getY(), getZ(), getYRot(), getXRot(), p.y, p.z);
            frameTick = t;
        }
        return frame;
    }

    /** The frame between the last tick and this one (rendering, picking). */
    public WhaleFrame frame(float partial) {
        Vec3 p = pivot();
        return WhaleFrame.of(Mth.lerp(partial, xo, getX()), Mth.lerp(partial, yo, getY()), Mth.lerp(partial, zo, getZ()),
                Mth.rotLerp(partial, yRotO, getYRot()), Mth.lerp(partial, xRotO, getXRot()), p.y, p.z);
    }

    /** The last tick's frame (for carrying riders from one tick to the next). */
    public WhaleFrame prevFrame() {
        Vec3 p = pivot();
        return WhaleFrame.of(xo, yo, zo, yRotO, xRotO, p.y, p.z);
    }

    /** Everything the whale covers (its box, its parts, its deck), for quick rejection. */
    public AABB reach() {
        if (reach == null) {
            placeParts();
        }
        return reach;
    }

    /** Moves the parts onto the body and recomputes {@link #reach}. */
    void placeParts() {
        WhaleFrame f = frame();
        AABB r = getBoundingBox();
        for (WhalePart p : parts) {
            p.place(f, 1.0);
            r = r.minmax(p.getBoundingBox());
        }
        if (!isCalf()) {
            r = r.minmax(f.toWorld(deck.localBounds()));
        }
        reach = r;
    }

    /** The box nearest `eye` among the whale's own and its parts' (the server's reach check for hits and uses). */
    public AABB nearestBox(Vec3 eye) {
        AABB best = getBoundingBox();
        double d = best.distanceToSqr(eye);
        for (WhalePart p : parts) {
            double e = p.getBoundingBox().distanceToSqr(eye);
            if (e < d) {
                d = e;
                best = p.getBoundingBox();
            }
        }
        if (!isCalf()) {
            WhaleFrame f = frame();
            Vec3 l = f.toLocal(eye);
            Vec3 c = new Vec3(Mth.clamp(l.x, deck.x0, deck.x0 + WhaleDeck.W), Mth.clamp(l.y, deck.y0 - 1, deck.y0 + WhaleDeck.H),
                    Mth.clamp(l.z, deck.z0, deck.z0 + WhaleDeck.L));
            Vec3 w = f.toWorld(c);
            if (w.distanceToSqr(eye) < d) {
                best = new AABB(w, w).inflate(0.5);
            }
        }
        return best;
    }

    /** The deck's collision shapes meeting `query` (for mixin.whale.DeckCollisionMixin). */
    public void deckCollisions(AABB query, List<VoxelShape> out) {
        if (isCalf() || !reach().intersects(query)) {
            return;
        }
        deck.collect(frame(), query, out, true);
    }

    public Vec3 mouthWorld() {
        return frame().toWorld(mouthLocal());
    }

    /** The point in front of the jaws where the lunge's current runs to. */
    public Vec3 throatWorld() {
        return frame().toWorld(shape().throat());
    }

    public Vec3 forward() {
        return frame().dirToWorld(0, 0, 1);
    }

    // ---------------------------------------------------------------------------------------------- spawning

    @Nullable
    @Override
    public SpawnGroupData finalizeSpawn(ServerLevelAccessor level, DifficultyInstance diff, MobSpawnType type, @Nullable SpawnGroupData data) {
        RandomSource r = level.getRandom();
        if (data instanceof Pod pod) {
            setVariant(pod.variant);
            setSpecies(pod.species);
        } else {
            BlockPos at = blockPosition();
            int floor = level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.OCEAN_FLOOR, at.getX(), at.getZ());
            int surface = level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, at.getX(), at.getZ());
            boolean trench = level.getBiome(at).is(dev.lowpix.winterworks.ocean.OceanWorldgen.ABYSSAL_TRENCH);
            setSpecies(WhaleSpecies.forDepth(surface - floor, trench, r));
            setVariant(species().variants ? rollVariant(r) : SLATE);
            data = new Pod(getVariant(), species());
        }
        wanderYaw = getYRot();
        age = r.nextInt(GROW_TICKS / 2);
        barnacleTimer = 1200 + r.nextInt(4800);
        ambergrisTimer = 12000 + r.nextInt(24000);
        if (!isCalf()) {
            // a wild adult wears a few barnacles from its years at sea
            int n = 2 + r.nextInt(6);
            for (int k = 0; k < n; k++) {
                growBarnacle(r);
            }
        }
        SpawnGroupData out = super.finalizeSpawn(level, diff, type, data);
        if (type == MobSpawnType.NATURAL || type == MobSpawnType.CHUNK_GENERATION) {
            if (!isCalf() && r.nextFloat() < 0.5f && level instanceof ServerLevel sl) {
                Whale calf = WhaleSpawns.spawnCalf(sl, this);
                if (calf != null) {
                    level.addFreshEntity(calf);
                }
            }
        }
        return out;
    }

    /** slate 40%, blue 30%, dusk 27%, white 3% (rare). */
    public static int rollVariant(RandomSource r) {
        int n = r.nextInt(100);
        return n < 40 ? SLATE : n < 70 ? BLUE : n < 97 ? DUSK : WHITE;
    }

    record Pod(int variant, WhaleSpecies species) implements SpawnGroupData {}

    @Override
    public boolean removeWhenFarAway(double d) {
        return !keep() && d > 64 * 64;
    }

    @Override
    public boolean requiresCustomPersistence() {
        return keep() || super.requiresCustomPersistence();
    }

    private boolean keep() {
        return isTamed() || decked() || hasCustomName() || (level() instanceof ServerLevel sl && WhaleBelly.occupied(sl.getServer(), getUUID()));
    }

    // ---------------------------------------------------------------------------------------------- ticking

    @Override
    public void tick() {
        if (!registered) {
            registered = true;
            WhalePart.LIVE.add(this);
        }
        boolean server = !level().isClientSide;
        // riders are found on the frame before this tick's move (and turn), then carried to the frame after it
        WhaleFrame before = server ? frame() : null;
        List<Entity> riders = server && !isCalf() ? findRiders(before) : List.of();
        inTick = true;
        try {
            super.tick();
        } finally {
            inTick = false;
        }
        setYBodyRot(getYRot());
        yBodyRotO = yRotO;
        setYHeadRot(getYRot());
        yHeadRotO = yRotO;
        reach = null;
        placeParts();
        if (server) {
            if (!riders.isEmpty()) {
                carry(riders, before, frame());
            }
            if (deckDirty || deck.version != syncedVersion) {
                deckDirty = false;
                syncedVersion = deck.version;
                entityData.set(DECK_SYNC, deck.syncTag());
            }
        } else {
            clientTick();
        }
    }

    /** Entities standing on the whale's back, its deck or the blocks on it (server side; players carry themselves). */
    List<Entity> findRiders(@Nullable WhaleFrame f) {
        if (f == null) {
            return List.of();
        }
        List<Entity> out = new ArrayList<>();
        for (Entity e : level().getEntities(this, reach().inflate(0.5, 3, 0.5), e -> e != this && !(e instanceof Whale)
                && !(e instanceof WhalePart) && !(e instanceof ServerPlayer) && !e.isPassenger() && !e.isSpectator())) {
            if (standsOn(e, f)) {
                out.add(e);
            }
        }
        return out;
    }

    /** Is `e` standing on this whale (its deck, deck blocks, or a body part), against frame `f`? */
    public boolean standsOn(Entity e, WhaleFrame f) {
        AABB b = e.getBoundingBox();
        AABB feet = new AABB(b.minX + 0.01, b.minY - 0.12, b.minZ + 0.01, b.maxX - 0.01, b.minY + 0.06, b.maxZ - 0.01);
        if (!isCalf()) {
            List<VoxelShape> l = new ArrayList<>(2);
            deck.collect(f, feet, l, true);
            for (VoxelShape s : l) {
                if (s.bounds().maxY <= b.minY + 0.06) {
                    return true;
                }
            }
        }
        if (getBoundingBox().intersects(feet) && getBoundingBox().maxY <= b.minY + 0.06) {
            return true;
        }
        for (WhalePart p : parts) {
            if (p.getBoundingBox().intersects(feet) && p.getBoundingBox().maxY <= b.minY + 0.06) {
                return true;
            }
        }
        return false;
    }

    /** Moves `riders` from where they stood on frame `from` to the same place on frame `to` (and turns them with it). */
    public static void carry(List<Entity> riders, WhaleFrame from, WhaleFrame to) {
        float dyaw = Mth.wrapDegrees(to.yawDeg() - from.yawDeg());
        for (Entity e : riders) {
            Vec3 l = from.toLocal(e.position());
            Vec3 w = to.toWorld(l);
            e.setPos(w.x, w.y + 0.001, w.z);
            if (dyaw != 0) {
                e.setYRot(e.getYRot() + dyaw);
                if (e instanceof LivingEntity le) {
                    le.setYHeadRot(le.getYHeadRot() + dyaw);
                    le.yBodyRot += dyaw;
                }
            }
        }
    }

    /** Turns the whale (and everything standing on it) by `deg` at once: a 90-degree step of a decked whale. */
    public void turnBy(float deg) {
        WhaleFrame before = frame();
        List<Entity> riders = inTick ? List.of() : findRiders(before);   // in a tick, tick() carries them
        setYRot(Mth.wrapDegrees(getYRot() + deg));
        yRotO = getYRot();
        reach = null;
        placeParts();
        if (!riders.isEmpty()) {
            carry(riders, before, frame());
        }
    }

    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        ServerLevel sl = (ServerLevel) level();
        long now = sl.getGameTime();
        modeTicks++;
        if (lureCooldown > 0) {
            lureCooldown--;
        }
        if (turnCooldown > 0) {
            turnCooldown--;
        }
        if (lungeCooldown > 0) {
            lungeCooldown--;
        }
        if (shakeCooldown > 0) {
            shakeCooldown--;
        }
        if (--probeTimer <= 0) {
            probeTimer = 20;
            probeWater();
        }
        if (tickCount % 20 == 0) {
            careTick(sl);
        }
        breatheTick(sl);
        mouthTick(sl, now);
        lungeTick(sl);
        shakeTick(sl);
        if (isCalf() && ++age >= GROW_TICKS) {
            setCalf(false);
            mother = null;
            mode = Mode.WANDER;
        }
        if (!isCalf() && --ambergrisTimer <= 0) {
            ambergrisTimer = 18000 + random.nextInt(18000);
            dropAmbergris(sl);
        }
        if (!isCalf() && --barnacleTimer <= 0) {
            barnacleTimer = 2400 + random.nextInt(3600);
            if (growBarnacle(random)) {
                deckDirty = true;
            }
        }
        if (song != null) {
            song.tick(this, sl, now);
        }
        chooseMode(sl, now);
        WhaleBelly.tickWhale(this, sl);
    }

    // ---------------------------------------------------------------------------------------------- the water round it

    /** Finds the surface above and the floor below (every second; a column of block reads). */
    private void probeWater() {
        BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
        int x = Mth.floor(getX()), z = Mth.floor(getZ());
        int y = Mth.floor(getY() + 2);
        int top = level().getMaxBuildHeight();
        int k = y;
        if (level().getFluidState(m.set(x, k, z)).is(FluidTags.WATER)) {
            while (k < top && k < y + 64 && level().getFluidState(m.set(x, k + 1, z)).is(FluidTags.WATER)) {
                k++;
            }
            surfaceTop = k + 1;
        } else {
            // the probe is above the water: look down for it (a whale at the surface)
            while (k > y - 12 && !level().getFluidState(m.set(x, k, z)).is(FluidTags.WATER)) {
                k--;
            }
            surfaceTop = level().getFluidState(m.set(x, k, z)).is(FluidTags.WATER) ? k + 1 : Double.NaN;
        }
        int f = Mth.floor(getY());
        int min = level().getMinBuildHeight();
        while (f > min && f > getY() - 64 && level().getBlockState(m.set(x, f, z)).getCollisionShape(level(), m).isEmpty()) {
            f--;
        }
        floorY = f + 1;
    }

    /** Feet height that puts the back (the deck plate) just above the water. */
    public double surfaceY() {
        double top = Double.isNaN(surfaceTop) ? getY() + 6 : surfaceTop;
        return top + 0.05 - (isCalf() ? shape().maxY - 0.1 : deck.y0);
    }

    double cruiseY() {
        double s = surfaceY();
        if (Double.isNaN(floorY)) {
            return s - 8;
        }
        double depth = isCalf() ? 6 : species() == WhaleSpecies.SPERM ? 24 : 10;   // sperm whales cruise deep
        return Mth.clamp(s - depth, floorY + 2.5, s);
    }

    public boolean atSurface() {
        return Math.abs(getY() - surfaceY()) < 0.6;
    }

    // ---------------------------------------------------------------------------------------------- steering

    private void chooseMode(ServerLevel sl, long now) {
        // calming and anger
        if (angerTicks > 0 && --angerTicks == 0) {
            setAngry(null);
        }
        LivingEntity target = angerTarget == null ? null : sl.getEntity(angerTarget) instanceof LivingEntity le ? le : null;
        if (angerTarget != null && (target == null || !target.isAlive() || CalmSeas.isCalm(target) || target.distanceToSqr(this) > 64 * 64
                || target instanceof Player p && (p.isCreative() || p.isSpectator()))) {
            setAngry(null);
            target = null;
        }
        Mode want;
        if (target != null) {
            want = Mode.ANGRY;
        } else if (song != null) {
            want = Mode.SONG;
        } else if (decked() || breath < 400 || (mode == Mode.SURFACE && (breath < maxBreath() || surfaceTicks < SURFACE_STAY))) {
            want = isCalf() ? Mode.FOLLOW : Mode.SURFACE;
            if (decked() && isTamed()) {
                want = now < commandUntil ? Mode.COMMAND : Mode.HOLD;
            } else if (decked() && lure != null) {
                want = Mode.LURED;
            }
        } else if (isCalf()) {
            want = Mode.FOLLOW;
        } else if (mode == Mode.FLEE && modeTicks < 600) {
            want = Mode.FLEE;
        } else if (isTamed()) {
            want = now < commandUntil ? Mode.COMMAND : Mode.HOLD;
        } else {
            want = lure != null && WhaleLureBlockEntity.isActive(sl, lure) ? Mode.LURED : Mode.WANDER;
        }
        if (want != mode) {
            mode = want;
            modeTicks = 0;
            if (want == Mode.SURFACE) {
                surfaceTicks = 0;
            }
        }
        if (!isTamed() && !isCalf() && song == null && lureCooldown == 0 && tickCount % 40 == 0 && target == null) {
            BlockPos l = WhaleLureBlockEntity.nearest(sl, position(), LURE_RANGE);
            if (l != null && (lure == null || !lure.equals(l))) {
                lure = l;
            } else if (l == null) {
                lure = null;
            }
        }

        double ty;
        float tspeed;
        float tyaw = getYRot();
        switch (mode) {
            case ANGRY -> {
                Vec3 to = target.position().subtract(position());
                tyaw = yawTo(to);
                ty = Mth.clamp(target.getY() - (isCalf() ? 1 : 3), cruiseY() - 12, surfaceY());
                tspeed = 0.2f;
                attackTick(sl, target);
            }
            case SONG -> {
                tyaw = lure != null ? circleYaw(Vec3.atCenterOf(lure), 16) : getYRot();
                ty = lure != null ? Mth.clamp(lure.getY() + 4, floorOr(lure.getY()) + 2, surfaceY()) : getY();
                tspeed = 0.05f;
            }
            case LURED -> {
                Vec3 c = Vec3.atCenterOf(lure);
                double d = Math.sqrt(distanceToSqr(c));
                tyaw = d > 30 ? yawTo(c.subtract(position())) : circleYaw(c, 16);
                ty = decked() ? surfaceY() : Mth.clamp(lure.getY() + 4, floorOr(lure.getY()) + 2, surfaceY());
                tspeed = d > 30 ? CRUISE * 1.4f : 0.07f;
                if (d < 32 && modeTicks > 100 && !decked()) {
                    song = Song.start(this, sl, now);
                    mode = Mode.SONG;
                    modeTicks = 0;
                }
            }
            case FLEE -> {
                tyaw = wanderYaw;
                ty = cruiseY();
                tspeed = CRUISE * 1.5f;
            }
            case FOLLOW -> {
                Whale mom = mother == null ? null : sl.getEntity(mother) instanceof Whale w && w.isAlive() ? w : null;
                if (mom == null) {
                    if (modeTicks > 1200) {
                        mother = null;
                    }
                    wander();
                    tyaw = wanderYaw;
                    ty = breath < 400 ? surfaceY() : cruiseY();
                    tspeed = CRUISE;
                } else {
                    // swim at her side, by her flipper, a little behind
                    WhaleFrame mf = mom.frame();
                    Vec3 spot = mf.toWorld(7.5, 1.5, -1.0);
                    Vec3 to = spot.subtract(position());
                    double d = to.horizontalDistance();
                    tyaw = d > 2.5 ? yawTo(to) : mom.getYRot();
                    ty = breath < 400 || mom.atSurface() ? surfaceY() : spot.y;
                    tspeed = (float) Mth.clamp(d * 0.03, mom.speed * 0.9, 0.3);
                    if (d < 2.5) {
                        tspeed = mom.speed;
                    }
                }
            }
            case COMMAND -> {
                tyaw = commandYaw;
                ty = decked() ? surfaceY() : breath < 400 ? surfaceY() : cruiseY();
                tspeed = decked() ? DECK_CRUISE : CRUISE * 1.3f;
            }
            case HOLD -> {
                if (home == null) {
                    home = position();
                }
                Vec3 to = home.subtract(position());
                double d = to.horizontalDistance();
                tyaw = d > 10 ? yawTo(to) : decked() ? getYRot() : circleYaw(home, 10);
                ty = decked() || breath < 400 ? surfaceY() : Mth.clamp(home.y, cruiseY(), surfaceY());
                tspeed = decked() ? (d > 10 ? DECK_CRUISE : 0f) : d > 10 ? CRUISE : 0.04f;
            }
            case SURFACE -> {
                ty = surfaceY();
                wander();
                tyaw = wanderYaw;
                tspeed = atSurface() ? (decked() ? 0.03f : 0.04f) : CRUISE * 0.8f;
            }
            default -> {
                wander();
                tyaw = wanderYaw;
                ty = cruiseY();
                tspeed = CRUISE;
            }
        }
        if (lungeTicks > 0) {
            tspeed = LUNGE_SPEED;
        }
        if (shakeTicks > 0) {
            tspeed = 0.02f;
        }
        steer(tyaw, ty, tspeed);
    }

    private double floorOr(double fallback) {
        return Double.isNaN(floorY) ? fallback - 8 : floorY;
    }

    private void wander() {
        if (--wanderTimer <= 0) {
            wanderTimer = 600 + random.nextInt(900);
            wanderYaw = Mth.wrapDegrees(wanderYaw + (random.nextBoolean() ? 1 : -1) * (30 + random.nextInt(90)));
        }
    }

    static float yawTo(Vec3 d) {
        return (float) (Mth.atan2(d.z, d.x) * Mth.RAD_TO_DEG) - 90f;
    }

    /** The heading that circles `c` at `radius` (anticlockwise), easing in or out to the circle. */
    private float circleYaw(Vec3 c, double radius) {
        Vec3 r = position().subtract(c);
        double d = Math.max(0.1, r.horizontalDistance());
        float out = yawTo(r);
        float tangent = out + 90f;
        float correction = (float) Mth.clamp((d - radius) * 4, -60, 60);
        return tangent + correction;
    }

    private void steer(float tyaw, double ty, float tspeed) {
        boolean inWater = isInWater();
        if (decked()) {
            float snapped = Math.round(tyaw / 90f) * 90f;
            if (Math.abs(Mth.wrapDegrees(getYRot() - Math.round(getYRot() / 90f) * 90f)) > 0.01f) {
                turnBy(Mth.wrapDegrees(Math.round(getYRot() / 90f) * 90f - getYRot()));   // just got its first block: square up
            }
            float diff = Mth.wrapDegrees(snapped - getYRot());
            if (Math.abs(diff) > 45f) {
                tspeed = 0f;
                if (speed < 0.02f && turnCooldown == 0) {
                    turnBy(Math.signum(diff) * 90f);
                    turnCooldown = 60;
                }
            }
            setXRot(0f);
        } else {
            float turn = lungeTicks > 0 ? 2.2f : mode == Mode.FOLLOW ? 2.0f : 1.1f;
            float diff = Mth.wrapDegrees(tyaw - getYRot());
            setYRot(getYRot() + Mth.clamp(diff, -turn, turn));
            if (Math.abs(diff) > 60f) {
                tspeed *= 0.6f;
            }
        }
        if (!inWater) {
            tspeed *= 0.3f;
        }
        speed += Mth.clamp(tspeed - speed, -0.006f, 0.006f);
        if (Math.abs(speed) < 0.002f && tspeed == 0f) {
            speed = 0f;
        }
        double dy = Mth.clamp((ty - getY()) * 0.05, -0.1, decked() ? 0.06 : 0.1);
        if (Math.abs(ty - getY()) < 0.02) {
            dy = ty - getY();
        }
        if (!decked()) {
            float wantPitch = (float) Mth.clamp(-Math.atan2(dy, Math.max(0.05, speed)) * Mth.RAD_TO_DEG * 0.6, -18, 18);
            setXRot(getXRot() + Mth.clamp(wantPitch - getXRot(), -0.6f, 0.6f));
        }
        Vec3 fwd = new Vec3(-Mth.sin(getYRot() * Mth.DEG_TO_RAD), 0, Mth.cos(getYRot() * Mth.DEG_TO_RAD)).scale(speed);
        Vec3 v = inWater ? new Vec3(fwd.x, dy, fwd.z) : new Vec3(fwd.x, getDeltaMovement().y - 0.08, fwd.z);
        if (!inWater && atSurface()) {
            v = new Vec3(fwd.x, dy, fwd.z);   // the back is out of the water but the belly is in it
        }
        setDeltaMovement(v);
        // obstacles: look ahead along the heading for rock, and turn away
        if (!decked() && tickCount % 10 == 0 && blockedAhead(getYRot())) {
            for (int k : new int[]{60, -60, 120, -120, 180}) {
                if (!blockedAhead(getYRot() + k)) {
                    wanderYaw = Mth.wrapDegrees(getYRot() + k);
                    if (mode == Mode.COMMAND) {
                        commandYaw = wanderYaw;
                    }
                    break;
                }
            }
        }
    }

    private boolean blockedAhead(float yaw) {
        WhaleShape sh = shape();
        Vec3 dir = new Vec3(-Mth.sin(yaw * Mth.DEG_TO_RAD), 0, Mth.cos(yaw * Mth.DEG_TO_RAD));
        BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
        for (double d : new double[]{sh.maxZ + 3, sh.maxZ + 10}) {
            for (double h : new double[]{sh.maxY * 0.25, sh.maxY * 0.75}) {
                Vec3 p = position().add(dir.scale(d)).add(0, h, 0);
                m.set(p.x, p.y, p.z);
                BlockState st = level().getBlockState(m);
                if (!st.getCollisionShape(level(), m).isEmpty()) {
                    return true;
                }
            }
        }
        return false;
    }

    @Override
    public void travel(Vec3 input) {
        if (level().isClientSide) {
            return;
        }
        move(MoverType.SELF, getDeltaMovement());
        if (horizontalCollision && !decked()) {
            wanderYaw = Mth.wrapDegrees(getYRot() + 150 + random.nextInt(60));
            speed *= 0.5f;
        }
    }

    @Override
    protected void pushEntities() {}

    @Override
    public boolean isPushable() {
        return false;
    }

    @Override
    public boolean canBeCollidedWith() {
        return isAlive();
    }

    @Override
    protected void handleAirSupply(int air) {
        setAirSupply(getMaxAirSupply());
    }

    @Override
    public int getMaxHeadXRot() {
        return 1;
    }

    // ---------------------------------------------------------------------------------------------- breathing

    private void breatheTick(ServerLevel sl) {
        boolean up = atSurface();
        if (up) {
            surfaceTicks++;
            breath = Math.min(maxBreath(), breath + 30);
            if (--spoutTimer <= 0) {
                spoutTimer = decked() || isTamed() ? 900 + random.nextInt(900) : 110 + random.nextInt(60);
                spout(sl);
            }
        } else {
            surfaceTicks = 0;
            spoutTimer = Math.min(spoutTimer, 20);
            breath = Math.max(0, breath - 1);
        }
    }

    /** Breathes out through the blowhole (the `breathe` clip and its spout, drawn by the client). */
    public void spout(ServerLevel sl) {
        sl.broadcastEntityEvent(this, EV_BREATHE);
        playSound(OceanSounds.WHALE_BREATHE, isCalf() ? 1.5f : 4f, isCalf() ? 1.3f : 0.9f + random.nextFloat() * 0.15f);
        gameEvent(GameEvent.ENTITY_ACTION);
    }

    // ---------------------------------------------------------------------------------------------- care: hunger, barnacles, irritation

    /** Care, once a second: hunger, irritation, shakes, eating food in the water, lunging at fish (public for tests). */
    public void careTick(ServerLevel sl) {
        if (tickCount % 800 == 0) {
            hunger = Math.min(100f, hunger + 1f);
        }
        dirt = Math.max(0f, dirt - 0.02f);
        int barn = deck.barnacles();
        float rise = barn * 0.004f + (hunger > 60 ? 0.06f : 0f) + dirt * 0.0005f;
        float fall = barn < 4 && hunger < 35 && dirt < 20 ? 0.05f : 0f;
        setIrritation(irritation + rise - fall);
        if (!isCalf() && irritation > 70 && shakeCooldown == 0 && shakeTicks == 0 && random.nextInt(30) == 0) {
            startShake(sl);
        }
        // feeding: food in the water near the head is gulped down
        if (!isCalf() || hunger > 10) {
            Vec3 m = throatWorld();
            AABB near = new AABB(m, m).inflate(isCalf() ? 3 : 8);
            for (ItemEntity it : sl.getEntitiesOfClass(ItemEntity.class, near, i -> i.isAlive() && isFood(i.getItem()) && i.isInWater())) {
                eat(sl, it.getItem(), true);
                it.discard();
                break;
            }
        }
        // a hungry whale lunges at a school of fish in front of it
        if (!isCalf() && hunger > 25 && lungeCooldown == 0 && lungeTicks == 0 && shakeTicks == 0 && !isMouthOpen() && tickCount % 40 == 0) {
            Vec3 m = throatWorld();
            Vec3 ahead = m.add(forward().scale(6));
            List<AbstractFish> fish = sl.getEntitiesOfClass(AbstractFish.class, new AABB(ahead, ahead).inflate(8), Entity::isAlive);
            if (!fish.isEmpty()) {
                startLunge(sl);
            }
        }
    }

    public static boolean isFood(ItemStack s) {
        return !s.is(OceanItems.AMBERGRIS) && (s.is(ItemTags.FISHES) || s.has(net.minecraft.core.component.DataComponents.FOOD));
    }

    /** Eats a food item: hunger and irritation fall (a fish most of all). */
    public void eat(ServerLevel sl, ItemStack food, boolean whole) {
        int n = whole ? food.getCount() : 1;
        var fp = food.get(net.minecraft.core.component.DataComponents.FOOD);
        float worth = food.is(ItemTags.FISHES) ? 10f : fp != null ? Math.max(3f, fp.nutrition() * 1.5f) : 3f;
        setHunger(hunger - worth * n);
        setIrritation(irritation - 4f * n);
        sl.broadcastEntityEvent(this, EV_EAT);
        playSound(OceanSounds.WHALE_EAT, isCalf() ? 1f : 3f, isCalf() ? 1.3f : 1f);
    }

    /** Grows a barnacle on an empty deck cell (on the plate), mostly next to others; false if none could grow. */
    public boolean growBarnacle(RandomSource r) {
        if (isCalf() || deck.barnacles() >= 40) {
            return false;
        }
        BlockState b = OceanBlocks.BARNACLES.defaultBlockState();
        List<int[]> next = new ArrayList<>();
        if (deck.barnacles() > 0 && r.nextFloat() < 0.75f) {
            for (int i : deck.filled()) {
                BlockState s = deck.get(i);
                if (s != null && s.is(OceanBlocks.BARNACLES)) {
                    int x = WhaleDeck.ix(i), z = WhaleDeck.iz(i);
                    for (Direction d : Direction.Plane.HORIZONTAL) {
                        int nx = x + d.getStepX(), nz = z + d.getStepZ();
                        if (WhaleDeck.inside(nx, 0, nz) && deck.get(nx, 0, nz) == null) {
                            next.add(new int[]{nx, nz});
                        }
                    }
                }
            }
        }
        for (int tries = 0; next.isEmpty() && tries < 20; tries++) {
            int x = r.nextInt(WhaleDeck.W), z = r.nextInt(WhaleDeck.L);
            if (deck.get(x, 0, z) == null) {
                next.add(new int[]{x, z});
            }
        }
        if (next.isEmpty()) {
            return false;
        }
        int[] c = next.get(r.nextInt(next.size()));
        deck.set(c[0], 0, c[1], b);
        deckDirty = true;
        return true;
    }

    /** A deck block was mined (by WhaleDeckActions): barnacles off clean the whale. */
    void onDeckBroken(BlockState s) {
        if (s.is(OceanBlocks.BARNACLES)) {
            setIrritation(irritation - 3f);
        }
        deckDirty = true;
    }

    public void markDeckDirty() {
        deckDirty = true;
    }

    public void dropAmbergris(ServerLevel sl) {
        Vec3 at = frame().toWorld(shape().tail);
        ItemEntity it = new ItemEntity(sl, at.x, at.y, at.z, new ItemStack(OceanItems.AMBERGRIS));
        it.setDeltaMovement(0, 0.1, 0);
        it.setPickUpDelay(20);
        sl.addFreshEntity(it);
    }

    // ---------------------------------------------------------------------------------------------- the mouth (belly escapes)

    private void mouthTick(ServerLevel sl, long now) {
        if (isCalf()) {
            return;
        }
        if (mouthOpenTicks > 0) {
            mouthOpenTicks--;
            WhaleBelly.tickOpenMouth(this, sl, MOUTH_OPEN_TICKS - mouthOpenTicks);
            if (mouthOpenTicks == 0) {
                setMouthOpen(false);
                playSound(OceanSounds.WHALE_MOUTH_CLOSE, 4f, 0.9f);
                WhaleBelly.onMouthClosed(this, sl);
                mouthTimer = irritation < 50 ? 6000 + random.nextInt(3600) : 24000 + random.nextInt(24000);
            }
        } else if (lungeTicks == 0 && --mouthTimer <= 0) {
            openMouth(sl);
        }
    }

    /** Opens the mouth for {@link #MOUTH_OPEN_TICKS}: the belly floods and a current runs to the mouth. */
    public void openMouth(ServerLevel sl) {
        mouthOpenTicks = MOUTH_OPEN_TICKS;
        setMouthOpen(true);
        playSound(OceanSounds.WHALE_MOUTH_OPEN, 4f, 0.9f);
        setDirt(dirt - 30f);
        WhaleBelly.onMouthOpened(this, sl);
    }

    public int mouthOpenTicks() {
        return mouthOpenTicks;
    }

    private void setMouthOpen(boolean open) {
        flag(F_MOUTH, open);
    }

    // ---------------------------------------------------------------------------------------------- the lunge (feeding, swallowing)

    public void startLunge(ServerLevel sl) {
        if (isCalf() || lungeTicks > 0 || isMouthOpen()) {
            return;
        }
        lungeTicks = LUNGE_TICKS;
        lungeCooldown = 600 + random.nextInt(600);
        sl.broadcastEntityEvent(this, EV_LUNGE);
        playSound(OceanSounds.WHALE_MOUTH_OPEN, 4f, 1.0f);
    }

    public int lungeTicks() {
        return lungeTicks;
    }

    private void lungeTick(ServerLevel sl) {
        if (lungeTicks <= 0) {
            return;
        }
        int t = LUNGE_TICKS - lungeTicks;   // 0..29: gape .3-.85 s (ticks 6-17), jaws shut at ~1.05 s (tick 21)
        lungeTicks--;
        if (t >= 6 && t <= 18) {
            suck(sl, t == 18);
        }
        if (t == 21) {
            playSound(OceanSounds.WHALE_MOUTH_CLOSE, 4f, 1.1f);
        }
    }

    /** The current: pulls what is in front of the mouth in, and swallows what reaches the throat. */
    private void suck(ServerLevel sl, boolean last) {
        Vec3 throat = throatWorld();
        Vec3 fwd = forward();
        AABB box = new AABB(throat, throat).inflate(SUCTION_RANGE).move(fwd.scale(SUCTION_RANGE * 0.5));
        for (Entity e : sl.getEntities(this, box, this::canBeSucked)) {
            Vec3 to = throat.subtract(e.position().add(0, e.getBbHeight() / 2, 0));
            double d = to.length();
            if (d > SUCTION_RANGE + 1 || to.normalize().dot(fwd) > -0.2) {
                continue;   // only what is in front of the jaws
            }
            if (d < SWALLOW_RADIUS) {
                swallow(sl, e);
                continue;
            }
            Vec3 pull = to.normalize().scale(Math.min(0.5, 0.18 + 1.2 / d));
            e.setDeltaMovement(e.getDeltaMovement().scale(0.5).add(pull).add(getDeltaMovement()));
            e.hurtMarked = true;
            if (e instanceof ServerPlayer sp && random.nextInt(4) == 0) {
                sl.sendParticles(sp, ParticleTypes.BUBBLE_COLUMN_UP, true, e.getX(), e.getY() + 1, e.getZ(), 4, 0.3, 0.3, 0.3, 0.2);
            }
        }
    }

    /** May the lunge's current take `e`? Never a calm player, its owner's friends, other whales, bosses or spectators. */
    public boolean canBeSucked(Entity e) {
        if (!e.isAlive() || e instanceof Whale || e instanceof WhalePart || e.isSpectator() || e.isPassenger() || e.isVehicle()) {
            return false;
        }
        if (e instanceof ItemEntity it) {
            return isFood(it.getItem());
        }
        if (!(e instanceof LivingEntity le)) {
            return false;
        }
        if (le instanceof Player p && (p.isCreative() || CalmSeas.isCalm(p) || isFriend(p))) {
            return false;
        }
        if (Long.valueOf(level().getGameTime()).compareTo(ejected.getOrDefault(e.getId(), Long.MIN_VALUE / 2) + 300) < 0) {
            return false;
        }
        return le.getBbWidth() <= 2.6f && !le.getType().is(net.minecraft.tags.EntityTypeTags.REDIRECTABLE_PROJECTILE)
                && le.canChangeDimensions(level(), level()) && !(le instanceof net.minecraft.world.entity.boss.enderdragon.EnderDragon);
    }

    /** Is `p` its owner or trusted by its owner (a tamed whale doesn't swallow them)? */
    public boolean isFriend(Player p) {
        return owner != null && (owner.equals(p.getUUID()) || Trust.isTrusted(owner, p));
    }

    /** Swallows `e`: fish and food are eaten, players and mobs go to the belly. */
    public void swallow(ServerLevel sl, Entity e) {
        if (e instanceof ItemEntity it) {
            eat(sl, it.getItem(), true);
            it.discard();
            return;
        }
        if (e instanceof AbstractFish || e instanceof Squid) {
            setHunger(hunger - 6f);
            setIrritation(irritation - 1f);
            e.discard();
            sl.broadcastEntityEvent(this, EV_EAT);
            playSound(OceanSounds.WHALE_EAT, 3f, 1f);
            return;
        }
        if (WhaleBelly.swallow(this, e)) {
            setDirt(dirt + 3f);
            playSound(OceanSounds.WHALE_SWALLOW, 4f, 1f);
        }
    }

    // ---------------------------------------------------------------------------------------------- shaking

    public void startShake(ServerLevel sl) {
        if (shakeTicks > 0 || isCalf()) {
            return;
        }
        shakeTicks = SHAKE_TICKS;
        shakeCooldown = 600 + random.nextInt(1200);
        sl.broadcastEntityEvent(this, EV_SHAKE);
        playSound(OceanSounds.WHALE_SHAKE, 5f, 0.9f);
    }

    public int shakeTicks() {
        return shakeTicks;
    }

    private void shakeTick(ServerLevel sl) {
        if (shakeTicks <= 0) {
            return;
        }
        int t = SHAKE_TICKS - shakeTicks;
        shakeTicks--;
        if (t == 10) {
            shakeOff(sl);
        }
    }

    /** The shake's heave: throws everyone off, knocks a few deck blocks loose and hurts those inside. */
    public void shakeOff(ServerLevel sl) {
        WhaleFrame f = frame();
        for (Entity e : sl.getEntities(this, reach().inflate(1, 4, 1), e -> !(e instanceof Whale) && !(e instanceof WhalePart) && !e.isSpectator())) {
            boolean on = standsOn(e, f) || e instanceof Player && reach().inflate(0, 2, 0).contains(e.position());
            if (!on) {
                continue;
            }
            Vec3 side = f.dirToWorld(f.toLocal(e.position()).x >= 0 ? 1 : -1, 0, 0);
            e.setDeltaMovement(side.scale(1.1).add(0, 0.75, 0));
            e.hurtMarked = true;
        }
        List<Integer> built = new ArrayList<>();
        for (int i : deck.filled()) {
            BlockState s = deck.get(i);
            if (s != null && !s.is(OceanBlocks.BARNACLES)) {
                built.add(i);
            }
        }
        int loose = Math.min(built.size(), 1 + random.nextInt(3));
        for (int k = 0; k < loose; k++) {
            int i = built.remove(random.nextInt(built.size()));
            WhaleDeckActions.dropCell(sl, this, i, null, ItemStack.EMPTY);
        }
        if (loose > 0) {
            deckDirty = true;
        }
        WhaleBelly.shakeInside(this, sl);
        setIrritation(irritation - 10f);
    }

    // ---------------------------------------------------------------------------------------------- attacking (when angered)

    /** Angers the whale at `target` (null calms it). */
    public void setAngry(@Nullable LivingEntity target) {
        angerTarget = target == null ? null : target.getUUID();
        angerTicks = target == null ? 0 : 600;
        flag(F_ANGRY, target != null);
    }

    @Nullable
    public UUID angerTarget() {
        return angerTarget;
    }

    /** Is the whale angry at `e` (and so will lunge at or slap it)? */
    public boolean isAngryAt(Entity e) {
        return angerTarget != null && angerTarget.equals(e.getUUID());
    }

    private void attackTick(ServerLevel sl, LivingEntity target) {
        if (CalmSeas.isCalm(target)) {
            setAngry(null);
            return;
        }
        Vec3 throat = throatWorld();
        Vec3 to = target.position().subtract(throat);
        if (to.length() < SUCTION_RANGE && to.normalize().dot(forward()) > 0.6 && lungeCooldown == 0) {
            startLunge(sl);
            lungeCooldown = 120;
        }
        if (!isCalf() && tickCount % 20 == 0) {
            Vec3 tail = frame().toWorld(shape().fluke);
            if (target.position().distanceTo(tail) < 6) {
                target.hurt(damageSources().mobAttack(this), (float) getAttributeValue(Attributes.ATTACK_DAMAGE));
                Vec3 k = target.position().subtract(tail).normalize().scale(1.6);
                target.push(k.x, 0.5, k.z);
                target.hurtMarked = true;
                startShake(sl);
            }
        }
    }

    @Override
    public void calmSeas(@Nullable Entity source, boolean splash) {
        if (level().isClientSide) {
            return;
        }
        boolean wasAngry = angerTarget != null;
        setAngry(null);
        setIrritation(irritation - (splash ? 25f : 10f));
        if ((splash || wasAngry) && level() instanceof ServerLevel sl) {
            sl.sendParticles(ParticleTypes.HAPPY_VILLAGER, getX(), getY() + 6, getZ(), 30, 4, 1, 4, 0.1);
            playSound(OceanSounds.WHALE_CALL, 3f, 1.1f);
        }
    }

    // ---------------------------------------------------------------------------------------------- damage

    @Override
    public boolean isInvulnerableTo(DamageSource s) {
        return s.is(DamageTypes.IN_WALL) || s.is(DamageTypes.DROWN) || s.is(DamageTypes.CRAMMING) || s.is(DamageTypes.FALL)
                || s.is(DamageTypes.FLY_INTO_WALL) || super.isInvulnerableTo(s);
    }

    @Override
    public boolean hurt(DamageSource s, float amount) {
        if (level().isClientSide || isInvulnerableTo(s)) {
            return false;
        }
        if (!insideHurt && !s.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            amount *= 0.1f;   // mostly blubber
        }
        boolean hit = super.hurt(s, amount);
        if (hit) {
            setIrritation(irritation + amount * (insideHurt ? 1f : 0.3f));
            if (s.getEntity() instanceof LivingEntity attacker && attacker != this && !(attacker instanceof Whale) && !CalmSeas.isCalm(attacker)
                    && !(attacker instanceof Player p && (p.isCreative() || isFriend(p)))) {
                setAngry(attacker);
            }
        }
        return hit;
    }

    /** Damage from inside the belly (mined flesh): not cut, and it irritates and may set off a shake. */
    public void hurtFromInside(@Nullable Player by, float amount) {
        insideHurt = true;
        try {
            hurt(by == null ? damageSources().generic() : damageSources().playerAttack(by), amount);
        } finally {
            insideHurt = false;
        }
        setIrritation(irritation + 8f);
        if (level() instanceof ServerLevel sl && (irritation > 50 || random.nextInt(3) == 0)) {
            startShake(sl);
        }
    }

    @Override
    public void die(DamageSource s) {
        if (!level().isClientSide && level() instanceof ServerLevel sl) {
            for (int i : deck.filled()) {
                WhaleDeckActions.dropCell(sl, this, i, null, ItemStack.EMPTY);
            }
            WhaleBelly.onWhaleGone(this, sl);
        }
        super.die(s);
    }

    @Override
    protected void dropCustomDeathLoot(ServerLevel sl, DamageSource s, boolean byPlayer) {
        super.dropCustomDeathLoot(sl, s, byPlayer);
        if (!isCalf()) {
            spawnAtLocation(new ItemStack(OceanItems.AMBERGRIS), 3f);   // killed whales always drop one
        }
    }

    @Override
    public void remove(RemovalReason r) {
        WhalePart.LIVE.remove(this);
        super.remove(r);
    }

    @Override
    public void onClientRemoval() {
        WhalePart.LIVE.remove(this);
        super.onClientRemoval();
    }

    // ---------------------------------------------------------------------------------------------- taming and the horn

    /** Tamed to `owner` (no song, no advancement: tests and commands). */
    public void tameTo(UUID owner) {
        this.owner = owner;
        flag(F_TAMED, true);
        song = null;
        setSinging(false);
        lure = null;
        home = position();
        setAngry(null);
        mode = Mode.HOLD;
        setPersistenceRequired();
    }

    public void tame(ServerPlayer p) {
        owner = p.getUUID();
        flag(F_TAMED, true);
        song = null;
        flag(F_SING, false);
        lure = null;
        home = position();
        setAngry(null);
        mode = Mode.HOLD;
        setPersistenceRequired();
        level().broadcastEntityEvent(this, EV_TAMED);
        playSound(OceanSounds.WHALE_TAMED, 6f, 1f);
        var adv = p.server.getAdvancements().get(Winterworks.id("ocean/whale_song"));
        if (adv != null) {
            p.getAdvancements().award(adv, "tamed");
        }
    }

    /** Binds a new horn to this whale (older horns stop working). */
    public void bindHorn(UUID hornId) {
        horn = hornId;
    }

    /** A blown Nautilus Horn: swim the way `look` points (horizontal), or (stop) hold here. */
    public void hornCommand(Vec3 look, boolean stop) {
        if (stop) {
            commandUntil = 0;
            home = position();
            mode = Mode.HOLD;
        } else {
            commandYaw = yawTo(new Vec3(look.x, 0, look.z));
            commandUntil = level().getGameTime() + 2400;
            mode = Mode.COMMAND;
            home = null;
        }
        modeTicks = 0;
        playSound(OceanSounds.WHALE_CALL, 4f, 1f);
    }

    public float commandYaw() {
        return commandYaw;
    }

    public boolean commanded() {
        return level().getGameTime() < commandUntil;
    }

    @Override
    protected InteractionResult mobInteract(Player p, InteractionHand hand) {
        ItemStack held = p.getItemInHand(hand);
        if (held.is(OceanItems.NAUTILUS_HORN)) {
            if (level().isClientSide) {
                return InteractionResult.SUCCESS;
            }
            if (!isTamed() || !isFriend(p)) {
                p.displayClientMessage(Component.translatable(isTamed() ? "message.winterworks.whale.not_yours" : "message.winterworks.whale.wild"), true);
                return InteractionResult.CONSUME;
            }
            NautilusHornItem.bind(held, this);
            playSound(OceanSounds.HORN_BIND, 2f, 1f);
            p.displayClientMessage(Component.translatable("message.winterworks.whale.bound"), true);
            return InteractionResult.CONSUME;
        }
        if (isFood(held)) {
            if (!level().isClientSide && level() instanceof ServerLevel sl) {
                eat(sl, held, false);
                held.consume(1, p);
            }
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        return super.mobInteract(p, hand);
    }

    // ---------------------------------------------------------------------------------------------- the song

    /** A goat horn was blown near the whale (WhaleFeature's use-item hook). */
    public void hearHorn(ServerPlayer p, int note) {
        if (song != null && level() instanceof ServerLevel sl) {
            song.hear(this, sl, p, note, sl.getGameTime());
        }
    }

    void setSinging(boolean on) {
        flag(F_SING, on);
    }

    /** The song ended badly: swim off and ignore lures for a while. */
    void songFailed(ServerLevel sl) {
        song = null;
        setSinging(false);
        lureCooldown = 2400;
        if (lure != null) {
            wanderYaw = yawTo(position().subtract(Vec3.atCenterOf(lure)));
        }
        lure = null;
        mode = Mode.FLEE;
        modeTicks = 0;
        playSound(OceanSounds.WHALE_CALL, 4f, 0.7f);
    }

    /**
     * The song (section 8): 4-6 notes, each one of the 8 goat horns, sung on a {@link #BEAT}; then the player answers
     * with the same horns in the same rhythm, each note within {@link #BEAT_TOLERANCE} ticks of its beat.
     */
    public static final class Song {
        public final int[] notes;
        public final long start;
        /** When the whale's last note sounds; answers are heard after it. */
        public final long sungUntil;
        @Nullable public UUID singer;
        public long answerStart;
        public int answered;

        Song(int[] notes, long start) {
            this.notes = notes;
            this.start = start;
            this.sungUntil = start + 20 + (long) (notes.length - 1) * BEAT;
        }

        static Song start(Whale w, ServerLevel sl, long now) {
            int n = 4 + w.random.nextInt(3);
            int[] notes = new int[n];
            for (int i = 0; i < n; i++) {
                notes[i] = w.random.nextInt(8);
            }
            w.setSinging(true);
            w.playSound(OceanSounds.WHALE_CALL, 5f, 1f);
            return new Song(notes, now);
        }

        public static Song forTest(Whale w, int[] notes, long now) {
            w.setSinging(true);
            w.song = new Song(notes, now);
            w.mode = Mode.SONG;
            return w.song;
        }

        public boolean listening(long now) {
            return now > sungUntil;
        }

        void tick(Whale w, ServerLevel sl, long now) {
            long t = now - start - 20;
            if (t >= 0 && t % BEAT == 0 && t / BEAT < notes.length) {
                int i = (int) (t / BEAT);
                sing(w, sl, notes[i]);
            }
            if (singer == null && now > sungUntil + 200) {
                w.songFailed(sl);   // nobody answered
            } else if (singer != null && now > answerStart + (long) answered * BEAT + BEAT_TOLERANCE) {
                fail(w, sl);   // missed a beat
            }
        }

        static void sing(Whale w, ServerLevel sl, int note) {
            Vec3 h = w.frame().toWorld(w.shape().head());
            SoundEvent horn = SoundEvents.GOAT_HORN_SOUND_VARIANTS.get(note).value();
            sl.playSound(null, h.x, h.y, h.z, horn, SoundSource.NEUTRAL, 6f, 0.85f);
            sl.sendParticles(OceanParticles.SONG_NOTE, h.x, h.y + 1, h.z, 0, note / 8.0, 0, 0, 1);
            for (int k = 0; k < 6; k++) {
                sl.sendParticles(OceanParticles.SONG_NOTE, h.x + (w.random.nextDouble() - 0.5) * 4, h.y + w.random.nextDouble() * 2,
                        h.z + (w.random.nextDouble() - 0.5) * 4, 0, note / 8.0, 0, 0, 1);
            }
        }

        public void hear(Whale w, ServerLevel sl, ServerPlayer p, int note, long now) {
            if (!listening(now)) {
                return;
            }
            if (singer == null) {
                singer = p.getUUID();
                answerStart = now;
            } else if (!singer.equals(p.getUUID())) {
                return;
            }
            long due = answerStart + (long) answered * BEAT;
            if (note != notes[answered] || Math.abs(now - due) > BEAT_TOLERANCE) {
                fail(w, sl);
                p.displayClientMessage(Component.translatable("message.winterworks.whale.song_failed"), true);
                return;
            }
            answered++;
            Vec3 h = w.frame().toWorld(w.shape().head());
            sl.sendParticles(OceanParticles.SONG_NOTE, h.x, h.y + 2, h.z, 0, note / 8.0, 0, 0, 1);
            if (answered == notes.length) {
                w.tame(p);
                Vec3 c = w.position().add(0, 6, 0);
                sl.sendParticles(ParticleTypes.END_ROD, c.x, c.y, c.z, 80, 4, 2, 8, 0.15);
                for (int k = 0; k < 24; k++) {
                    sl.sendParticles(OceanParticles.SONG_NOTE, c.x + (w.random.nextDouble() - 0.5) * 10, c.y + w.random.nextDouble() * 4,
                            c.z + (w.random.nextDouble() - 0.5) * 16, 0, w.random.nextInt(8) / 8.0, 0, 0, 1);
                }
                p.displayClientMessage(Component.translatable("message.winterworks.whale.tamed"), true);
            }
        }

        private void fail(Whale w, ServerLevel sl) {
            w.songFailed(sl);
        }
    }

    // ---------------------------------------------------------------------------------------------- client

    private void clientTick() {
        swimBlendO = swimBlend;
        double v = new Vec3(getX() - xo, getY() - yo, getZ() - zo).length();
        float want = (float) Mth.clamp(v / 0.1, 0, 1);
        swimBlend += (want - swimBlend) * 0.05f;
        boolean open = isMouthOpen();
        if (open && !wasMouthOpen) {
            mouthOpenAnim.start(tickCount);
            mouthCloseAnim.stop();
        } else if (!open && wasMouthOpen) {
            mouthOpenAnim.stop();
            mouthCloseAnim.start(tickCount);
        }
        wasMouthOpen = open;
        if (breatheAnim.isStarted()) {
            int t = (int) (breatheAnim.getAccumulatedTime() / 50);
            if (t >= 11 && t <= 20) {
                WhaleFx.spout(this);
            }
        }
    }

    @Override
    public void handleEntityEvent(byte id) {
        switch (id) {
            case EV_BREATHE -> breatheAnim.start(tickCount);
            case EV_LUNGE -> lungeAnim.start(tickCount);
            case EV_SHAKE -> shakeAnim.start(tickCount);
            case EV_TAMED -> tamedAnim.start(tickCount);
            case EV_EAT -> WhaleFx.eat(this);
            default -> super.handleEntityEvent(id);
        }
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (level().isClientSide && DECK_SYNC.equals(key)) {
            deck.readSync(entityData.get(DECK_SYNC));
        }
        if ((FLAGS.equals(key) || SPECIES.equals(key)) && parts != null) {
            refreshDimensions();
            matchParts();
        }
    }

    // ---------------------------------------------------------------------------------------------- sounds

    @Nullable
    @Override
    protected SoundEvent getAmbientSound() {
        return isSinging() ? null : OceanSounds.WHALE_CALL;
    }

    @Override
    public int getAmbientSoundInterval() {
        return 600;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource s) {
        return OceanSounds.WHALE_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return OceanSounds.WHALE_DEATH;
    }

    @Override
    protected float getSoundVolume() {
        return isCalf() ? 1.5f : 4f;
    }

    @Override
    public float getVoicePitch() {
        return isCalf() ? 1.35f + (random.nextFloat() - 0.5f) * 0.1f : 0.95f + (random.nextFloat() - 0.5f) * 0.1f;
    }

    // ---------------------------------------------------------------------------------------------- saving

    @Override
    public void addAdditionalSaveData(CompoundTag t) {
        super.addAdditionalSaveData(t);
        t.putString("Species", species().id);
        t.putByte("Variant", (byte) getVariant());
        t.putBoolean("Calf", isCalf());
        t.putBoolean("Tamed", isTamed());
        t.putInt("Age", age);
        if (mother != null) {
            t.putUUID("Mother", mother);
        }
        if (owner != null) {
            t.putUUID("Owner", owner);
        }
        if (horn != null) {
            t.putUUID("Horn", horn);
        }
        t.putFloat("Irritation", irritation);
        t.putFloat("Hunger", hunger);
        t.putFloat("Dirt", dirt);
        t.putInt("Breath", breath);
        t.putInt("BarnacleTimer", barnacleTimer);
        t.putInt("AmbergrisTimer", ambergrisTimer);
        t.putInt("MouthTimer", mouthTimer);
        t.putFloat("WanderYaw", wanderYaw);
        if (home != null) {
            t.putDouble("HomeX", home.x);
            t.putDouble("HomeY", home.y);
            t.putDouble("HomeZ", home.z);
        }
        if (commanded()) {
            t.putFloat("CommandYaw", commandYaw);
            t.putLong("CommandUntil", commandUntil);
        }
        t.put("Deck", deck.save(registryAccess()));
    }

    @Override
    public void readAdditionalSaveData(CompoundTag t) {
        super.readAdditionalSaveData(t);
        setVariant(t.getByte("Variant"));
        flag(F_CALF, t.getBoolean("Calf"));
        entityData.set(SPECIES, (byte) WhaleSpecies.byId(t.getString("Species")).ordinal());
        matchParts();
        flag(F_TAMED, t.getBoolean("Tamed"));
        age = t.getInt("Age");
        mother = t.hasUUID("Mother") ? t.getUUID("Mother") : null;
        owner = t.hasUUID("Owner") ? t.getUUID("Owner") : null;
        horn = t.hasUUID("Horn") ? t.getUUID("Horn") : null;
        irritation = t.getFloat("Irritation");
        hunger = t.contains("Hunger") ? t.getFloat("Hunger") : 20f;
        dirt = t.getFloat("Dirt");
        breath = t.contains("Breath") ? t.getInt("Breath") : maxBreath();
        if (t.contains("BarnacleTimer")) {
            barnacleTimer = t.getInt("BarnacleTimer");
            ambergrisTimer = t.getInt("AmbergrisTimer");
            mouthTimer = t.getInt("MouthTimer");
        }
        wanderYaw = t.getFloat("WanderYaw");
        home = t.contains("HomeX") ? new Vec3(t.getDouble("HomeX"), t.getDouble("HomeY"), t.getDouble("HomeZ")) : null;
        if (t.contains("CommandUntil")) {
            commandYaw = t.getFloat("CommandYaw");
            commandUntil = t.getLong("CommandUntil");
        }
        if (t.contains("Deck")) {
            deck.load(t.getCompound("Deck"), registryAccess());
        }
        deckDirty = true;
        refreshDimensions();
    }
}
