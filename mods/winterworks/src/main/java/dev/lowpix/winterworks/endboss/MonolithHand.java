package dev.lowpix.winterworks.endboss;

import dev.lowpix.winterworks.endmob.Obolisk;
import dev.lowpix.winterworks.registry.EndEntities;
import dev.lowpix.winterworks.registry.EndParticles;
import dev.lowpix.winterworks.registry.EndSounds;
import java.util.EnumSet;
import java.util.HashSet;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.RelativeMovement;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * One of the Monolith's four giant hands (docs/END_UPDATE.md section 11): it bursts up out of the arena floor, does
 * one thing and sinks back. The Monolith picks the move and the spot ({@link Monolith}); the hand runs it:
 * <ul>
 * <li><b>Slam</b>: the floor cracks (1 s), the hand bursts up 6 blocks from you, rears back while it turns to follow
 *     you, then topples forward and claps flat on the floor (14 damage, knockback) over a strip 3.4 to 8.7 blocks out
 *     from where it rose. Its shadow on the floor shows where.</li>
 * <li><b>Sweep</b>: it bursts up at the Monolith's foot, falls flat, and sweeps round the pole like the hand of a
 *     clock, a knee-high bar from the pole to the arena's edge (10 damage, knocked along): jump it, or be up on a
 *     pillar or a ledge.</li>
 * <li><b>Grab</b>: the floor cracks in a ring under your feet (1.2 s: step out); then the hand bursts up and, if you
 *     are still there, closes on you, lifts you, crushes you (2 every half second for 2 s) and hurls you away. Hit it
 *     three times to make it let go.</li>
 * <li><b>Quake</b>: (the Monolith sends four at once, one on each side) they rise, topple outward and slam together;
 *     the Monolith's shockwave runs out along the floor from there.</li>
 * </ul>
 * The model is the lowpix export {@code monolith_hand}; client.endboss.MonolithHandRenderer poses its clips from
 * {@link #state()} and how long it has been in it. Hands are not saved (a reload sinks them all).
 */
public class MonolithHand extends Entity {
    private static final EntityDataAccessor<Byte> STATE = SynchedEntityData.defineId(MonolithHand.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<Byte> KIND = SynchedEntityData.defineId(MonolithHand.class, EntityDataSerializers.BYTE);

    public static final byte SLAM = 0, SWEEP = 1, GRAB = 2, QUAKE = 3;
    public static final byte S_TELEGRAPH = 0, S_RISE = 1, S_STRIKE = 2, S_DOWN = 3, S_SWEEP = 4, S_CLOSE = 5, S_HOLD = 6,
            S_THROW = 7, S_IDLE = 8, S_SINK = 9;
    /** Ticks of each state (the clips' lengths at 20 fps): see examples/src/monolith_hand.py. */
    public static final int TELEGRAPH = 20, GRAB_TELEGRAPH = 24, RISE = 12, STRIKE_HIT = 16, STRIKE = 24, DOWN = 10,
            CLOSE = 10, CLOSE_SHUT = 6, HOLD = 40, THROW = 12, THROW_RELEASE = 8, MISS_IDLE = 14, SINK = 16, TRACK = 8;
    public static final float SLAM_DAMAGE = 14f, SWEEP_DAMAGE = 10f, CRUSH_DAMAGE = 2f, STRIKE_SWEEP_DAMAGE = 8f;
    /** The flat hand, in its own frame (blocks; z forward from where it rose, x to its left): palm to claws. */
    public static final double FLAT_NEAR = 3.4, FLAT_FAR = 8.7, FLAT_LEFT = 2.7, FLAT_RIGHT = -1.8, SLAM_REACH = 6.0,
            SWEEP_NEAR = -0.6, SWEEP_TOP = 0.85, GRAB_RADIUS = 1.7, SWEEP_RADIUS = 4.0;
    /** Where the fist holds its catch (blocks, its own frame: up, forward). */
    public static final double FIST_UP = 5.5, FIST_FORWARD = 0.8;
    public static final int ESCAPE_HITS = 3;

    // ---- server
    @Nullable
    private Monolith owner;
    private int ownerId = -1;
    @Nullable
    private LivingEntity target, victim;
    private int t, escapeHits, sweepTicks;
    private double floorY;
    private final Set<Integer> hit = new HashSet<>();
    /** Sweep: the pole's centre, the radius it sweeps at, its angle now (radians), the way it turns (+1/-1), speed. */
    private Vec3 pivot = Vec3.ZERO;
    private double angle, turn = 1, omega;
    private boolean landed;

    // ---- client
    public int clientSince;
    /** Client: when it last burst out of the floor (its flash outlasts the short rise). */
    public int riseAt = -1000;
    public byte clientState = -1;
    /** The pose the hand was in before it began to sink (0 upright, 1 flat, 2 a fist). */
    public int sinkFrom;

    public MonolithHand(EntityType<? extends MonolithHand> type, Level level) {
        super(type, level);
        noPhysics = true;
        setNoGravity(true);
    }

    /** A hand of `owner` at `at` (on the floor), facing `yaw`, doing `kind` to `target`. */
    public static MonolithHand create(ServerLevel level, Monolith owner, byte kind, Vec3 at, float yaw, @Nullable LivingEntity target) {
        MonolithHand h = new MonolithHand(EndEntities.MONOLITH_HAND, level);
        h.owner = owner;
        h.ownerId = owner.getId();
        h.target = target;
        h.floorY = at.y;
        h.moveTo(at.x, at.y, at.z, yaw, 0f);
        h.setYHeadRot(yaw);
        h.entityData.set(KIND, kind);
        h.omega = Math.toRadians(4.5) * owner.speed();
        return h;
    }

    /** The sweep goes round `centre` at `radius`, starting at `angle` (radians, world x/z), turning `dir` (+1/-1), for `ticks`. */
    public MonolithHand sweepAround(Vec3 centre, double radius, double angle, int dir, int ticks) {
        pivot = centre;
        this.angle = angle;
        turn = dir;
        sweepTicks = ticks;
        Vec3 p = centre.add(Math.cos(angle) * radius, 0, Math.sin(angle) * radius);
        moveTo(p.x, floorY, p.z, yawOut(angle), 0f);
        return this;
    }

    private static float yawOut(double angle) {
        return (float) (Mth.atan2(-Math.cos(angle), Math.sin(angle)) * Mth.RAD_TO_DEG);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        builder.define(STATE, S_TELEGRAPH);
        builder.define(KIND, SLAM);
    }

    public byte state() {
        return entityData.get(STATE);
    }

    public byte kind() {
        return entityData.get(KIND);
    }

    @Nullable
    public LivingEntity victim() {
        return victim;
    }

    /** The floor it rose from (it never leaves it: on the client, where floorY isn't synced, that is its own height). */
    public double floorY() {
        return level().isClientSide ? getY() : floorY;
    }

    private void set(byte s) {
        entityData.set(STATE, s);
        t = 0;
    }

    /** Ticks the telegraph lasts for this hand's move. */
    public int telegraphTicks() {
        return kind() == GRAB ? GRAB_TELEGRAPH : TELEGRAPH;
    }

    // ------------------------------------------------------------------------------------------------ frames

    /** The facing direction (world x, z) and its left. */
    private Vec3 forward() {
        float y = getYRot() * Mth.DEG_TO_RAD;
        return new Vec3(-Mth.sin(y), 0, Mth.cos(y));
    }

    private Vec3 left() {
        float y = getYRot() * Mth.DEG_TO_RAD;
        return new Vec3(Mth.cos(y), 0, Mth.sin(y));
    }

    /** A point in the hand's own frame (blocks: left, up, forward) in the world. */
    public Vec3 local(double l, double up, double f) {
        Vec3 fw = forward(), lf = left();
        return new Vec3(getX() + lf.x * l + fw.x * f, getY() + up, getZ() + lf.z * l + fw.z * f);
    }

    /** Is the entity's box over the flat hand's strip from `near` to FLAR_FAR (its own frame), low enough to be hit? */
    private boolean overStrip(LivingEntity e, double near, double top) {
        Vec3 d = e.position().subtract(position());
        double f = d.x * forward().x + d.z * forward().z, l = d.x * left().x + d.z * left().z;
        double r = e.getBbWidth() * 0.5;
        return f > near - r && f < FLAT_FAR + r && l > FLAT_RIGHT - r && l < FLAT_LEFT + r && e.getY() < floorY + top
                && e.getY() + e.getBbHeight() > floorY - 0.5;
    }

    // ------------------------------------------------------------------------------------------------ ticking

    @Override
    public void tick() {
        super.tick();
        if (level().isClientSide) {
            clientTick();
            return;
        }
        if (!(level() instanceof ServerLevel sl)) {
            return;
        }
        if (owner == null || owner.isRemoved()) {
            Entity e = ownerId >= 0 ? sl.getEntity(ownerId) : null;
            owner = e instanceof Monolith m ? m : null;
        }
        t++;
        byte s = state();
        if ((owner == null || owner.isDeadOrDying()) && s != S_SINK) {
            release(null);
            set(S_SINK);
            return;
        }
        switch (s) {
            case S_TELEGRAPH -> telegraph(sl);
            case S_RISE -> {
                if (t == 1) {
                    erupt(sl);
                }
                if (kind() == GRAB && t == 2) {
                    tryCatch(sl);
                }
                if (t >= RISE) {
                    set(kind() == GRAB ? victim != null ? S_CLOSE : S_IDLE : S_STRIKE);
                }
                if (victim != null) {
                    hold(victim, Math.min(1.0, t / (double) RISE));
                }
            }
            case S_STRIKE -> {
                if (t <= TRACK && valid(target) && kind() != QUAKE && kind() != SWEEP) {   // it turns to follow you as it rears back
                    turnTowards(target.position(), 12f);
                }
                if (t == STRIKE_HIT) {
                    strike(sl);
                }
                if (t >= STRIKE) {
                    set(kind() == SWEEP ? S_SWEEP : S_DOWN);
                }
            }
            case S_DOWN -> {
                if (t >= DOWN) {
                    set(S_SINK);
                }
            }
            case S_SWEEP -> sweep(sl);
            case S_CLOSE -> {
                if (victim == null || !valid(victim)) {
                    release(null);
                    set(S_SINK);
                    break;
                }
                hold(victim, 1.0);
                if (t >= CLOSE) {
                    set(S_HOLD);
                }
            }
            case S_HOLD -> {
                if (victim == null || !valid(victim)) {
                    release(null);
                    set(S_SINK);
                    break;
                }
                hold(victim, 1.0);
                if (t % 10 == 0) {
                    victim.invulnerableTime = 0;
                    victim.hurt(source(), CRUSH_DAMAGE);
                    Vec3 f = fist();
                    sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.OBSIDIAN.defaultBlockState()), f.x, f.y, f.z, 8,
                            0.5, 0.5, 0.5, 0.1);
                    sl.playSound(null, f.x, f.y, f.z, SoundEvents.DEEPSLATE_BREAK, SoundSource.HOSTILE, 1.5f, 0.6f);
                }
                if (t >= HOLD) {
                    set(S_THROW);
                }
            }
            case S_THROW -> {
                if (victim != null && t < THROW_RELEASE) {
                    hold(victim, 1.0);
                }
                if (t == THROW_RELEASE) {
                    hurl(sl);
                }
                if (t >= THROW) {
                    set(S_SINK);
                }
            }
            case S_IDLE -> {
                if (t >= MISS_IDLE) {
                    set(S_SINK);
                }
            }
            case S_SINK -> {
                if (t == 1) {
                    sl.playSound(null, getX(), getY(), getZ(), EndSounds.MONOLITH_ERUPT, SoundSource.HOSTILE, 2f, 0.6f);
                    dust(sl, 20, 1.2);
                }
                if (t >= SINK) {
                    discard();
                }
            }
            default -> set(S_SINK);
        }
    }

    static boolean valid(@Nullable LivingEntity e) {
        return Monolith.valid(e);
    }

    private DamageSource source() {
        return owner != null ? damageSources().mobAttack(owner) : damageSources().generic();
    }

    private void turnTowards(Vec3 at, float maxStep) {
        double dx = at.x - getX(), dz = at.z - getZ();
        if (dx * dx + dz * dz < 0.25) {
            return;
        }
        float want = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90f;
        setYRot(getYRot() + Mth.clamp(Mth.wrapDegrees(want - getYRot()), -maxStep, maxStep));
    }

    private void telegraph(ServerLevel sl) {
        if (t == 1) {
            sl.playSound(null, getX(), getY(), getZ(), EndSounds.MONOLITH_RUMBLE, SoundSource.HOSTILE, 2.5f, 0.8f + random.nextFloat() * 0.3f);
        }
        if (t % 3 == 0) {
            double r = kind() == GRAB ? GRAB_RADIUS : 1.8;
            BlockState ground = ground(sl);
            for (int i = 0; i < 4; i++) {
                double a = random.nextDouble() * Math.PI * 2, d = random.nextDouble() * r;
                sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground), getX() + Math.cos(a) * d, floorY + 0.05,
                        getZ() + Math.sin(a) * d, 2, 0.05, 0.05, 0.05, 0.05);
            }
            sl.sendParticles(EndParticles.OBSIDIAN_CRACK, getX(), floorY + 0.1, getZ(), 2, r * 0.4, 0.02, r * 0.4, 0.01);
        }
        if (t >= telegraphTicks()) {
            set(S_RISE);
        }
    }

    private BlockState ground(ServerLevel sl) {
        BlockState st = sl.getBlockState(BlockPos.containing(getX(), floorY - 0.5, getZ()));
        return st.isAir() ? Blocks.OBSIDIAN.defaultBlockState() : st;
    }

    private void dust(ServerLevel sl, int n, double spread) {
        sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground(sl)), getX(), floorY + 0.3, getZ(), n, spread, 0.3, spread, 0.15);
    }

    /** It bursts out of the floor: debris, a bang, a jolt; whoever stands right on the spot is knocked up. */
    private void erupt(ServerLevel sl) {
        dust(sl, 70, 1.1);
        sl.sendParticles(ParticleTypes.EXPLOSION, getX(), floorY + 0.5, getZ(), 2, 0.6, 0.2, 0.6, 0);
        sl.sendParticles(EndParticles.ECLIPSE_MOTE, getX(), floorY + 1, getZ(), 10, 1.0, 0.6, 1.0, 0.06);
        sl.sendParticles(EndParticles.MONOLITH_MOTE, getX(), floorY + 1.5, getZ(), 24, 0.9, 1.2, 0.9, 0.08);   // the flare
        sl.sendParticles(ParticleTypes.REVERSE_PORTAL, getX(), floorY + 0.5, getZ(), 30, 0.8, 0.4, 0.8, 0.12);
        if (owner != null) {
            owner.handErupted();
        }
        sl.playSound(null, getX(), floorY, getZ(), EndSounds.MONOLITH_ERUPT, SoundSource.HOSTILE, 3.5f, 0.8f + random.nextFloat() * 0.2f);
        Monolith.shake(sl, position(), 20, 1.0f, 10);
        if (kind() == GRAB) {
            return;
        }
        for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, new AABB(position(), position()).inflate(1.6, 2.5, 1.6), this::harmable)) {
            e.setDeltaMovement(e.getDeltaMovement().add(0, 0.6, 0));
            e.hurtMarked = true;
        }
    }

    private boolean harmable(LivingEntity e) {
        return e.isAlive() && !(e instanceof Monolith) && !(e instanceof Obolisk) && !e.isSpectator()
                && !(e instanceof net.minecraft.world.entity.player.Player p && p.getAbilities().invulnerable);
    }

    /** The slam (and the sweep's and quake's fall): everyone under the flat hand is hit. */
    private void strike(ServerLevel sl) {
        Vec3 c = local(0.45, 0, (FLAT_NEAR + FLAT_FAR) / 2);
        float dmg = kind() == SWEEP ? STRIKE_SWEEP_DAMAGE : SLAM_DAMAGE;
        AABB around = new AABB(c, c).inflate(FLAT_FAR, 3, FLAT_FAR);
        for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, around, this::harmable)) {
            if (!overStrip(e, FLAT_NEAR, 2.5)) {
                continue;
            }
            e.invulnerableTime = 0;
            if (e.hurt(source(), dmg)) {
                Vec3 away = e.position().subtract(c).multiply(1, 0, 1);
                away = away.lengthSqr() < 1.0E-3 ? forward() : away.normalize();
                e.setDeltaMovement(e.getDeltaMovement().add(away.x * 0.7, 0.45, away.z * 0.7));
                e.hurtMarked = true;
            }
        }
        BlockState g = ground(sl);
        for (int i = 0; i < 6; i++) {
            Vec3 p = local(0.45, 0, FLAT_NEAR + (FLAT_FAR - FLAT_NEAR) * i / 5.0);
            sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, g), p.x, floorY + 0.1, p.z, 14, 1.2, 0.1, 1.2, 0.2);
            sl.sendParticles(ParticleTypes.POOF, p.x, floorY + 0.2, p.z, 2, 1.0, 0.05, 1.0, 0.03);
        }
        sl.playSound(null, c.x, floorY, c.z, EndSounds.MONOLITH_SLAM, SoundSource.HOSTILE, 4f, 0.85f + random.nextFloat() * 0.2f);
        Monolith.shake(sl, c, 24, 1.6f, 14);
        landed = true;
        if (owner != null && kind() == QUAKE) {
            owner.quakeLanded(sl);
        }
    }

    /** Lying flat, it swings round the pole: everyone the bar passes over (and who isn't jumping) is hit and flung. */
    private void sweep(ServerLevel sl) {
        if (t == 1) {
            sl.playSound(null, getX(), floorY, getZ(), EndSounds.MONOLITH_SWEEP, SoundSource.HOSTILE, 4f, 0.8f);
        }
        double r = Math.sqrt((getX() - pivot.x) * (getX() - pivot.x) + (getZ() - pivot.z) * (getZ() - pivot.z));
        angle += turn * omega * Math.min(1.0, t / 8.0);   // it gets going
        Vec3 p = pivot.add(Math.cos(angle) * r, 0, Math.sin(angle) * r);
        setPos(p.x, floorY, p.z);
        setYRot(yawOut(angle));
        Vec3 tangent = new Vec3(-Math.sin(angle) * turn, 0, Math.cos(angle) * turn);
        AABB around = new AABB(position(), position()).inflate(FLAT_FAR + 1, 3, FLAT_FAR + 1);
        for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, around, this::harmable)) {
            if (hit.contains(e.getId()) || !overStrip(e, SWEEP_NEAR, SWEEP_TOP)) {
                continue;
            }
            hit.add(e.getId());
            e.invulnerableTime = 0;
            if (e.hurt(source(), SWEEP_DAMAGE)) {
                e.setDeltaMovement(e.getDeltaMovement().add(tangent.x * 1.1, 0.5, tangent.z * 1.1));
                e.hurtMarked = true;
            }
        }
        if (t % 2 == 0) {   // it ploughs the floor up
            BlockState g = ground(sl);
            for (int i = 0; i < 4; i++) {
                Vec3 q = local(FLAT_LEFT * turn * 0.6, 0, 1.5 + i * 1.9);
                sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, g), q.x, floorY + 0.2, q.z, 4, 0.3, 0.1, 0.3, 0.15);
            }
        }
        if (t >= sweepTicks) {
            set(S_SINK);
        }
    }

    /** The grab: whoever is still on the cracked ring is caught. */
    private void tryCatch(ServerLevel sl) {
        LivingEntity best = null;
        double bd = GRAB_RADIUS * GRAB_RADIUS;
        for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, new AABB(position(), position()).inflate(GRAB_RADIUS + 1, 3, GRAB_RADIUS + 1),
                this::harmable)) {
            double dx = e.getX() - getX(), dz = e.getZ() - getZ(), d = dx * dx + dz * dz;
            if (d <= bd && e.getY() < floorY + 2.5 && e.getY() > floorY - 1) {
                bd = d;
                best = e;
            }
        }
        if (best != null) {
            victim = best;
            escapeHits = 0;
            sl.playSound(null, getX(), floorY + 3, getZ(), EndSounds.MONOLITH_GRAB, SoundSource.HOSTILE, 3f, 0.7f);
        }
    }

    /** Where the fist holds its catch (world). */
    public Vec3 fist() {
        return local(0, FIST_UP, FIST_FORWARD);
    }

    /** Keeps the victim in the fist, `k` of the way up as the hand rises. */
    private void hold(LivingEntity v, double k) {
        Vec3 f = fist();
        Vec3 at = new Vec3(f.x, floorY + (f.y - floorY) * k - v.getBbHeight() * 0.5, f.z);
        v.resetFallDistance();
        v.setDeltaMovement(Vec3.ZERO);
        if (v instanceof ServerPlayer sp) {
            sp.connection.teleport(at.x, at.y, at.z, 0f, 0f, EnumSet.of(RelativeMovement.X_ROT, RelativeMovement.Y_ROT));
        } else {
            v.teleportTo(at.x, at.y, at.z);
        }
    }

    /** It flings its catch away from the Monolith, to land inside the arena. */
    private void hurl(ServerLevel sl) {
        LivingEntity v = victim;
        if (v == null || owner == null) {
            release(null);
            return;
        }
        Vec3 home = owner.home() != null ? owner.home() : owner.position();
        Vec3 away = new Vec3(v.getX() - home.x, 0, v.getZ() - home.z);
        away = away.lengthSqr() < 0.25 ? forward() : away.normalize();
        release(new Vec3(away.x * 0.75, 0.55, away.z * 0.75));
        sl.playSound(null, v.getX(), v.getY(), v.getZ(), EndSounds.MONOLITH_GRAB, SoundSource.HOSTILE, 2f, 1.4f);
    }

    private void release(@Nullable Vec3 velocity) {
        LivingEntity v = victim;
        victim = null;
        if (v != null && v.isAlive()) {
            v.setDeltaMovement(velocity != null ? velocity : new Vec3(0, 0.1, 0));
            v.hurtMarked = true;
            v.hasImpulse = true;
            v.resetFallDistance();
        }
    }

    /** Hit it three times to make it let go of you (hands don't take damage). */
    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (level().isClientSide || isInvulnerableTo(source)) {
            return false;
        }
        if (level() instanceof ServerLevel sl) {
            Vec3 at = source.getSourcePosition() != null ? source.getSourcePosition() : position().add(0, 3, 0);
            sl.playSound(null, at.x, at.y, at.z, SoundEvents.SHIELD_BLOCK, SoundSource.HOSTILE, 1.2f, 0.55f);
            if (victim != null && (state() == S_HOLD || state() == S_CLOSE || state() == S_RISE) && source.getEntity() instanceof LivingEntity) {
                if (++escapeHits >= ESCAPE_HITS) {
                    release(new Vec3(0, 0.2, 0));
                    set(S_SINK);
                    Vec3 f = fist();
                    sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.OBSIDIAN.defaultBlockState()), f.x, f.y, f.z, 30,
                            0.6, 0.6, 0.6, 0.2);
                }
            }
        }
        return false;
    }

    @Override
    public boolean isPickable() {
        byte s = state();
        return s != S_TELEGRAPH && s != S_SINK && s != S_SWEEP && s != S_DOWN && isAlive();
    }

    @Override
    public boolean isPushable() {
        return false;
    }

    @Override
    public boolean canBeCollidedWith() {
        return false;
    }

    @Override
    public boolean shouldBeSaved() {
        return false;
    }

    @Override
    public AABB getBoundingBoxForCulling() {
        return getBoundingBox().inflate(FLAT_FAR + 1, 2, FLAT_FAR + 1);
    }

    @Override
    public boolean shouldRenderAtSqrDistance(double d) {
        return d < 96 * 96;
    }

    @Override
    public void remove(RemovalReason reason) {
        release(null);
        super.remove(reason);
    }

    @Override
    protected void readAdditionalSaveData(CompoundTag tag) {}

    @Override
    protected void addAdditionalSaveData(CompoundTag tag) {}

    // ------------------------------------------------------------------------------------------------ client

    private void clientTick() {
        byte s = state();
        if (s != clientState) {
            if (s == S_SINK) {
                sinkFrom = clientState == S_DOWN || clientState == S_SWEEP || clientState == S_STRIKE ? 1
                        : clientState == S_HOLD || clientState == S_CLOSE ? 2 : 0;
            }
            if (s == S_RISE) {
                riseAt = tickCount;
            }
            clientState = s;
            clientSince = tickCount;
        }
        if (s == S_SWEEP && random.nextBoolean()) {
            Vec3 q = local(0, 0.3, 1 + random.nextDouble() * 7);
            level().addParticle(EndParticles.ECLIPSE_MOTE, q.x, q.y, q.z, 0, 0.05, 0);
        }
    }

    /** Client: ticks (with the partial tick) since the hand entered its current state. */
    public float stateAge(float partial) {
        return tickCount - clientSince + partial;
    }
}
