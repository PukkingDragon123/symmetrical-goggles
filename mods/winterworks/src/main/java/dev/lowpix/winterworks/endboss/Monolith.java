package dev.lowpix.winterworks.endboss;

import dev.lowpix.winterworks.end.Petrify;
import dev.lowpix.winterworks.endmob.MonolithBrute;
import dev.lowpix.winterworks.endmob.Obolisk;
import dev.lowpix.winterworks.net.CameraShakePayload;
import dev.lowpix.winterworks.registry.EndBlocks;
import dev.lowpix.winterworks.registry.EndEntities;
import dev.lowpix.winterworks.registry.EndItems;
import dev.lowpix.winterworks.registry.EndParticles;
import dev.lowpix.winterworks.registry.EndSounds;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.AnimationState;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityDimensions;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.control.BodyRotationControl;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import org.jetbrains.annotations.Nullable;
import org.joml.Vector3f;

/**
 * The Monolith (docs/END_UPDATE.md section 11): a living pillar of obsidian about 5 x 5 blocks and 16 tall, standing
 * on the arena atop the Monolith Tower. 600 health, armour 20, no knockback, fire immune, a purple boss bar.
 *
 * <p>It is a stack of block masses ({@link #MASSES}), each a solid {@link MonolithPart}: you collide with it, climb its
 * ledges (a fallen chunk at its foot is the first step) and hit it anywhere. It never moves or turns. Its eye stone has
 * an eye on every side, and every attack comes from the eyes that can see you:
 * <ul>
 * <li><b>Stare</b>: an eye that sees you (in front of its face, within 32 blocks, in sight) locks on: Slowness builds,
 *     and 4 s of unbroken stare from that eye (3 s in its last phase) petrifies you in obsidian for 3 s, and a hand
 *     comes for the statue. Duck behind a pillar or circle round the corner: the eye that loses you shuts to rest for
 *     a while, and the next one has to start over. Right under an eye, hugging the stone, it can't see you.</li>
 * <li><b>Its hands</b> ({@link MonolithHand}, up to 1 / 2 / 4 at once by phase) burst out of the floor round you:
 *     slams (the floor cracks, a hand rises 6 blocks off and topples onto you), sweeps (a hand falls flat by its foot
 *     and sweeps round it like a clock hand: jump it, or get up on a pillar or a ledge), grabs (from 66%: the floor
 *     cracks under your feet; stay and you are caught, crushed and thrown) and, below 33%, the quake: four hands rise
 *     on its four sides, topple outward together and a shockwave runs out across the floor (jump it).</li>
 * <li><b>The shrug</b>: stand on its ledges too long and it shudders and throws you off (4 damage).</li>
 * <li><b>Summons</b>: 2 Obolisks at 66% and 33% and every 45 s below 66% (at most 4 alive); in its second phase a
 *     Monolith Brute comes in place of one of them (one Brute at a time).</li>
 * <li><b>Its serpents</b> (the four cobras of its crown and the great serpent coiled round it; {@link #SNAKE_ROOT}): each
 *     attack is telegraphed (the hood flares, a hiss, motes and drops at the jaws). The <b>Cobra Strike</b>: the
 *     nearest serpent lunges at you when you are on or near the pillar (its ledges, up on a pillar of the arena, at its
 *     foot) and within its reach: 12 damage and a hard knock away from the stone (sidestep after the hood flares; it
 *     locks on 0.3 s before it lunges); the great serpent's head can lead it from the second phase. The <b>Venom
 *     Spit</b>: a cobra spits arcing globs of venom (1 / 2 / 3 by phase, {@link MonolithVenom}) at you from range. The
 *     <b>Coil Sweep</b> (last phase): the great serpent's coils tighten and pulse and all four cobras sweep round the
 *     crown: everyone on its ledges or up round its crown takes 8 and is flung off.</li>
 * </ul>
 * Its eyes are its weak spots: a hit on an open eye (arrow or blade) does double damage and makes it flinch shut.
 * Other projectiles do half. Dying it convulses, its eyes gutter out and the stack breaks apart and falls (4 s); then
 * it drops 4 Monolith Eyes, a Meteorite Core, a Monolith Crest, its loot table and 500 XP.
 */
public class Monolith extends Monster {
    // ---- synced
    private static final EntityDataAccessor<Boolean> AWAKE = SynchedEntityData.defineId(Monolith.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Byte> PHASE = SynchedEntityData.defineId(Monolith.class, EntityDataSerializers.BYTE);
    /** The entity id its eyes are locked on (-1: not staring), and which eye stares (-1: none). */
    private static final EntityDataAccessor<Integer> STARE = SynchedEntityData.defineId(Monolith.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Byte> STARE_EYE = SynchedEntityData.defineId(Monolith.class, EntityDataSerializers.BYTE);
    /** 0..100: how far the current unbroken stare is towards petrification. */
    private static final EntityDataAccessor<Byte> STARE_PROGRESS = SynchedEntityData.defineId(Monolith.class, EntityDataSerializers.BYTE);
    /** One bit per eye: shut (resting or flinching). */
    private static final EntityDataAccessor<Byte> EYES_SHUT = SynchedEntityData.defineId(Monolith.class, EntityDataSerializers.BYTE);
    /** The quake's shockwave centre (relative to the body, on the floor). */
    private static final EntityDataAccessor<Vector3f> RING = SynchedEntityData.defineId(Monolith.class, EntityDataSerializers.VECTOR3);
    /** The serpents' attack: kind * 8 + the serpent (0 none; kinds COBRA_STRIKE, COBRA_SPIT, COBRA_COIL), and where it strikes. */
    private static final EntityDataAccessor<Byte> COBRA = SynchedEntityData.defineId(Monolith.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<Vector3f> COBRA_AT = SynchedEntityData.defineId(Monolith.class, EntityDataSerializers.VECTOR3);

    public static final float MAX_HEALTH = 600f, QUAKE_DAMAGE = 10f, SHRUG_DAMAGE = 4f, EYE_HEIGHT = 11.5f;
    public static final double STARE_RANGE = 32, AGGRO_RANGE = 22, LEASH = 40, ARENA = 11.5, RING_START = 3.8, RING_SPEED = 0.55,
            RING_MAX = 13.5, RING_WIDTH = 0.85, RING_JUMP = 0.6, HALF = 2.5, EYE_OUT = 2.56, EYE_HALF_W = 1.3, EYE_HALF_H = 0.62;
    public static final int STARE_PETRIFY = 80, STARE_PETRIFY_FAST = 60, STARE_GRACE = 8, EYE_REST = 100, EYE_FLINCH = 60,
            PETRIFY_TICKS = 60, SUMMON_TICKS = 40, SUMMON_AT = 28, SUMMON_EVERY = 900, MAX_OBOLISKS = 4, DEATH_TICKS = 80, XP = 500,
            SHRUG_WARN = 16, WAKE_TICKS = 40, MAX_HANDS = 4;
    public static final byte EVENT_SUMMON = 74, EVENT_RING = 75, EVENT_STARE = 76, EVENT_PETRIFY = 77, EVENT_WAKE = 79,
            EVENT_SHUDDER = 80, EVENT_EYE_HIT = 81, EVENT_ERUPT = 86;
    /** Its aura (client particles) only spawns while a player is this close. */
    public static final double AURA_RANGE = 48;
    /** The block masses (blocks, from its position; see examples/src/monolith.py). */
    public static final String[] MASS_NAMES = {"base", "step", "lower", "middle", "head", "cap"};
    public static final AABB[] MASSES = {
            new AABB(-2.5, 0, -2.5, 2.5, 2, 2.5),
            new AABB(2.5, 0, 0.75, 3.625, 1, 2.0),
            new AABB(-2.25, 2, -1.75, 1.75, 6.5, 2.25),
            new AABB(-1.75, 6.5, -2.25, 2.25, 9.5, 1.75),
            new AABB(-2.5, 9.5, -2.5, 2.5, 13.5, 2.5),
            new AABB(-1.75, 13.5, -1.75, 1.75, 15.5, 1.75)};
    /** Eye k looks out along (EYE_X[k], EYE_Z[k]): 0 south, 1 east, 2 north, 3 west. */
    public static final int[] EYE_X = {0, 1, 0, -1}, EYE_Z = {1, 0, -1, 0};
    /** How far round from straight out an eye still sees you (cosine). */
    public static final double EYE_COS = 0.6;
    /**
     * The serpents (blocks from its feet, world axes; examples/src/monolith.py LOCATORS): 0..3 the cobras rising from the
     * cap's corners (south-east, north-east, north-west, south-west), {@link #GREAT} the great serpent's neck; where each
     * rises from, and where its head is at rest.
     */
    public static final Vec3[] SNAKE_ROOT = {new Vec3(0.928, 15.375, 0.928), new Vec3(0.928, 15.375, -0.928),
            new Vec3(-0.928, 15.375, -0.928), new Vec3(-0.928, 15.375, 0.928), new Vec3(0.0, 17.227, -2.315)};
    public static final Vec3[] SNAKE_HEAD = {new Vec3(3.136, 19.767, 3.136), new Vec3(3.136, 19.767, -3.136),
            new Vec3(-3.136, 19.767, -3.136), new Vec3(-3.136, 19.767, 3.136), new Vec3(0.0, 20.625, 0.849)};
    public static final int GREAT = 4, COBRA_STRIKE = 1, COBRA_SPIT = 2, COBRA_COIL = 3;
    public static final float STRIKE_DAMAGE = 12f, COIL_DAMAGE = 8f;
    public static final double STRIKE_REACH = 16, STRIKE_RADIUS = 1.8, NEAR_POLE = 5.5, CROWN_REACH = 7.0;
    /** The strike: hood flared (it locks on {@link #STRIKE_LOCK} before it lunges), the lunge, the bite, the recoil. */
    public static final int STRIKE_WARN = 22, STRIKE_LOCK = 6, STRIKE_LUNGE = 5, STRIKE_HOLD = 6, STRIKE_BACK = 10, SPIT_WARN = 16,
            SPIT_GAP = 6, COIL_WARN = 24, COIL_TICKS = 32, COIL_HIT = 14;

    // ---- client animation
    public final AnimationState wakeState = new AnimationState();
    public final AnimationState shudderState = new AnimationState();
    public final AnimationState summonState = new AnimationState();
    /** Client: when the quake ring went off, and when each eye was last hit. */
    public int ringStart = -1000;
    /** Client: when an eye last locked on (its flare) and when a hand last burst out of the floor (the veins' surge). */
    public int stareFlareAt = -1000, eruptFlareAt = -1000;
    public final int[] eyeHitAt = {-1000, -1000, -1000, -1000};

    // ---- parts (client and server)
    private final MonolithPart[] parts;
    private boolean listed;

    // ---- server
    private final ServerBossEvent bossEvent = (ServerBossEvent) new ServerBossEvent(getDisplayName(), BossEvent.BossBarColor.PURPLE,
            BossEvent.BossBarOverlay.NOTCHED_6).setDarkenScreen(false);
    @Nullable
    private Vec3 home;
    private double floorY = Double.NaN;
    @Nullable
    private LivingEntity target;
    private int lostTicks, sleepTicks, wakeTicks, actionCooldown = 40, stareCooldown = 50, stareSeen, stareMiss, summonTimer = SUMMON_EVERY;
    private int reachedPhase = 1, ringAge = -1, shrugTimer = -1, stareEye = -1;
    private final int[] eyeRest = new int[4];
    private boolean summonQueued, provoked, eyeHitNow;
    @Nullable
    private LivingEntity staring, crushNext;
    private Vec3 ringCentre = Vec3.ZERO;
    private final Set<Integer> ringHit = new HashSet<>();
    private final List<UUID> obolisks = new ArrayList<>();   // its summons, Obolisks and Brutes
    private final List<MonolithHand> hands = new ArrayList<>();
    private final Map<UUID, Integer> standing = new HashMap<>();
    private int summonAt = -1;
    @Nullable
    private DamageSource pendingLoot;
    private boolean lootPending;
    /** Tests: how often it petrified, asked for Obolisks, sent each kind of hand, and was hit in the eye. */
    private int petrifyCalls, summonCalls, eyeHits, shrugs;
    // ---- the serpents' attacks (server): which, by whom, how far in, at whom and where; and the tests' counters
    private int cobraKind, cobraSnake, cobraTicks, cobraCooldown = 60, strikeHits, spits, coilHits;
    @Nullable
    private LivingEntity cobraTarget;
    private Vec3 cobraPoint = Vec3.ZERO;
    /** Client: when the serpents' current attack began. */
    public int cobraStart = -1000;
    private final int[] handCalls = new int[4];

    public Monolith(EntityType<? extends Monster> type, Level level) {
        super(type, level);
        this.xpReward = XP;
        setPersistenceRequired();
        setNoGravity(true);
        parts = new MonolithPart[MASSES.length];
        for (int i = 0; i < MASSES.length; i++) {
            parts[i] = new MonolithPart(this, MASS_NAMES[i], MASSES[i]);
        }
        refreshDimensions();
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, MAX_HEALTH).add(Attributes.ARMOR, 20)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1.0).add(Attributes.FOLLOW_RANGE, 48).add(Attributes.MOVEMENT_SPEED, 0)
                .add(Attributes.ATTACK_DAMAGE, MonolithHand.SLAM_DAMAGE).add(Attributes.GRAVITY, 0);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(AWAKE, false);
        builder.define(PHASE, (byte) 1);
        builder.define(STARE, -1);
        builder.define(STARE_EYE, (byte) -1);
        builder.define(STARE_PROGRESS, (byte) 0);
        builder.define(EYES_SHUT, (byte) 0);
        builder.define(RING, new Vector3f());
        builder.define(COBRA, (byte) 0);
        builder.define(COBRA_AT, new Vector3f());
    }

    // ------------------------------------------------------------------------------------------------ synced views

    public boolean isAwake() {
        return entityData.get(AWAKE);
    }

    public int phase() {
        return entityData.get(PHASE);
    }

    /** The entity it stares at (client and server), or -1. */
    public int stareTarget() {
        return entityData.get(STARE);
    }

    /** The eye that stares (0 south, 1 east, 2 north, 3 west), or -1. */
    public int stareEye() {
        return entityData.get(STARE_EYE);
    }

    public float stareProgress() {
        return (entityData.get(STARE_PROGRESS) & 0xFF) / 100f;
    }

    public boolean eyeShut(int k) {
        return level().isClientSide ? (entityData.get(EYES_SHUT) >> k & 1) != 0 : eyeRest[k] > 0;
    }

    /** The serpents' attack now (0 none, COBRA_STRIKE, COBRA_SPIT, COBRA_COIL). */
    public int cobraKind() {
        return level().isClientSide ? entityData.get(COBRA) >> 3 : cobraKind;
    }

    /** The serpent attacking (0..3 a cobra, GREAT the great serpent). */
    public int cobraSnake() {
        return level().isClientSide ? entityData.get(COBRA) & 7 : cobraSnake;
    }

    /** Where the strike lands (relative to its feet). */
    public Vec3 cobraPointOffset() {
        Vector3f v = entityData.get(COBRA_AT);
        return new Vec3(v.x, v.y, v.z);
    }

    public int strikeHits() {
        return strikeHits;
    }

    public int spits() {
        return spits;
    }

    public int coilHits() {
        return coilHits;
    }

    public Vec3 ringCentreOffset() {
        Vector3f v = entityData.get(RING);
        return new Vec3(v.x, v.y, v.z);
    }

    public MonolithPart[] parts() {
        return parts;
    }

    public Optional<MonolithPart> part(String name) {
        for (MonolithPart p : parts) {
            if (p.name.equals(name)) {
                return Optional.of(p);
            }
        }
        return Optional.empty();
    }

    public int petrifyCalls() {
        return petrifyCalls;
    }

    public int summonCalls() {
        return summonCalls;
    }

    public int eyeHits() {
        return eyeHits;
    }

    public int shrugs() {
        return shrugs;
    }

    public int handCalls(byte kind) {
        return handCalls[kind];
    }

    public List<MonolithHand> hands() {
        return hands;
    }

    @Nullable
    public Vec3 home() {
        return home;
    }

    public double floorY() {
        return floorY;
    }

    @Nullable
    public LivingEntity target() {
        return target;
    }

    /** The middle of eye k's face (world). */
    public Vec3 eyePos(int k) {
        return position().add(EYE_X[k] * EYE_OUT, EYE_HEIGHT, EYE_Z[k] * EYE_OUT);
    }

    // ------------------------------------------------------------------------------------------------ it stays put

    @Override
    protected BodyRotationControl createBodyControl() {
        return new BodyRotationControl(this) {
            @Override
            public void clientTick() {}
        };
    }

    @Override
    public void travel(Vec3 input) {
        setDeltaMovement(Vec3.ZERO);
    }

    @Override
    public void setPos(double x, double y, double z) {
        super.setPos(x, y, z);
        if (parts != null) {
            for (MonolithPart p : parts) {
                p.place();
            }
        }
    }

    @Override
    public boolean isPickable() {
        return false;   // its parts are
    }

    @Override
    public boolean canBeCollidedWith() {
        return false;   // its parts are
    }

    @Override
    public boolean isPushable() {
        return false;
    }

    @Override
    protected void pushEntities() {}

    @Override
    public void push(Entity entity) {}

    @Override
    public void push(double x, double y, double z) {}

    @Override
    public boolean isPushedByFluid() {
        return false;
    }

    @Override
    public void knockback(double strength, double x, double z) {}

    @Override
    public boolean causeFallDamage(float distance, float multiplier, DamageSource source) {
        return false;
    }

    @Override
    public boolean removeWhenFarAway(double distance) {
        return false;
    }

    @Override
    public boolean canBeLeashed() {
        return false;
    }

    @Override
    protected boolean canRide(Entity entity) {
        return false;
    }

    @Override
    public boolean canChangeDimensions(Level from, Level to) {
        return false;
    }

    @Override
    public boolean addEffect(MobEffectInstance effect, @Nullable Entity source) {
        return false;   // no potions, no petrification: it is the one that petrifies
    }

    @Override
    protected EntityDimensions getDefaultDimensions(Pose pose) {
        return super.getDefaultDimensions(pose).withEyeHeight(EYE_HEIGHT);
    }

    private void initHome(ServerLevel sl) {
        home = position();
        floorY = findFloor(sl, home.add(0, 0.5, 0));
    }

    /** The top of the floor under `at` (up to 24 below), or `at`'s own height. */
    static double findFloor(Level level, Vec3 at) {
        BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
        for (int dy = 0; dy < 24; dy++) {
            m.set(Mth.floor(at.x), Mth.floor(at.y) - dy, Mth.floor(at.z));
            if (level.getBlockState(m).isFaceSturdy(level, m, Direction.UP)) {
                return m.getY() + 1;
            }
        }
        return Double.NaN;
    }

    // ------------------------------------------------------------------------------------------------ ticking

    @Override
    public void tick() {
        if (!listed && !isRemoved()) {
            listed = true;
            MonolithPart.LIVE.add(this);
        }
        super.tick();
        for (MonolithPart p : parts) {
            p.place();
        }
        if (level().isClientSide) {
            clientTick();
            return;
        }
        if (level() instanceof ServerLevel sl) {
            if (home == null) {
                initHome(sl);
            }
            if (position().distanceToSqr(home) > 1.0E-4 || getYRot() != 0f) {
                moveTo(home.x, home.y, home.z, 0f, 0f);
                yBodyRot = yHeadRot = 0f;
            }
            bossEvent.setProgress(getHealth() / getMaxHealth());
            bossEvent.setVisible(isAwake() && isAlive());
            if (tickCount % 10 == 0) {
                for (ServerPlayer p : sl.players()) {
                    boolean near = isAwake() && isAlive() && p.distanceToSqr(this) < 48 * 48;
                    if (near && !bossEvent.getPlayers().contains(p)) {
                        bossEvent.addPlayer(p);
                    } else if (!near && bossEvent.getPlayers().contains(p)) {
                        bossEvent.removePlayer(p);
                    }
                }
            }
        }
    }

    @Override
    protected void customServerAiStep() {
        if (!(level() instanceof ServerLevel sl) || home == null) {
            return;
        }
        hands.removeIf(h -> h.isRemoved());
        updateTarget(sl);
        tickEyes();
        if (!isAwake()) {
            if (target != null && (provoked || tickCount % 5 == 0 && (seenByAnyEye(target) || target.distanceToSqr(home) < 49))) {
                provoked = false;
                wake(sl);
            }
            return;
        }
        if (target == null) {
            if (++sleepTicks > 300 && hands.isEmpty()) {
                sleep();
            }
        } else {
            sleepTicks = 0;
        }
        updatePhase();
        tickRing(sl);
        tickShrug(sl);
        if (wakeTicks > 0) {
            wakeTicks--;
            return;
        }
        tickStare(sl);
        tickSummon(sl);
        tickCobras(sl);
        chooseAction(sl);
    }

    static boolean valid(@Nullable LivingEntity e) {
        return e != null && e.isAlive() && !e.isRemoved() && !e.isSpectator() && e.canBeSeenAsEnemy() && !(e instanceof Monolith)
                && !(e instanceof Obolisk) && !(e instanceof MonolithBrute);
    }

    private void updateTarget(ServerLevel sl) {
        if (target != null && (!valid(target) || target.level() != level() || target.distanceToSqr(home) > LEASH * LEASH)) {
            target = null;
        }
        if (target != null) {
            lostTicks = seenByAnyEye(target) || target.distanceToSqr(home) < 64 ? 0 : lostTicks + 1;
        }
        if (target == null || lostTicks > 100 || tickCount % 40 == 0) {
            Player best = null;
            double bd = Double.MAX_VALUE;
            for (ServerPlayer p : sl.players()) {
                if (!valid(p)) {
                    continue;
                }
                double dx = p.getX() - home.x, dz = p.getZ() - home.z, dy = p.getY() - home.y;
                double h = dx * dx + dz * dz;
                boolean near = h < AGGRO_RANGE * AGGRO_RANGE && dy > -12 && dy < 20;
                if (!near && !(isAwake() && h < LEASH * LEASH)) {
                    continue;
                }
                if (score(p, h) < bd) {
                    bd = score(p, h);
                    best = p;
                }
            }
            if (best != null && (target == null || lostTicks > 100 || best != target && bd + 64 < score(target, target.distanceToSqr(home)))) {
                target = best;
                lostTicks = 0;
            }
        }
    }

    private double score(LivingEntity e, double h) {
        return h + (seenByAnyEye(e) ? 0 : 400);
    }

    /** Tests and the screenshot harness: no stares, hands or summons of its own for `ticks` (forced ones still run). */
    public void holdActions(int ticks) {
        actionCooldown = ticks;
        stareCooldown = ticks;
        cobraCooldown = ticks;
        summonTimer = Math.max(summonTimer, ticks);
    }

    /** Tests and the screenshot harness: its eyes may look for prey again in `ticks` (its hands stay held). */
    public void holdStares(int ticks) {
        stareCooldown = ticks;
    }

    /** Wakes it with a target (tests and the screenshot harness: no wait for a player to walk up). */
    public void wakeFor(LivingEntity t) {
        target = t;
        if (level() instanceof ServerLevel sl) {
            if (home == null) {
                initHome(sl);
            }
            if (!isAwake()) {
                wake(sl);
            }
            wakeTicks = 0;
        }
    }

    private void wake(ServerLevel sl) {
        entityData.set(AWAKE, true);
        level().broadcastEntityEvent(this, EVENT_WAKE);
        sl.playSound(null, getX(), getY() + 11, getZ(), EndSounds.MONOLITH_STARE, SoundSource.HOSTILE, 4f, 0.6f);
        wakeTicks = WAKE_TICKS;
        actionCooldown = Math.max(actionCooldown, 30);
        stareCooldown = Math.max(stareCooldown, 50);
        shake(sl, position(), 40, 1.0f, 30);
        sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.OBSIDIAN.defaultBlockState()), getX(), getY() + 9, getZ(), 60,
                2.4, 4, 2.4, 0.1);
    }

    private void sleep() {
        endCobra(0);
        entityData.set(AWAKE, false);
        endStare(false);
        sleepTicks = 0;
        ringAge = -1;
    }

    private void updatePhase() {
        float f = getHealth() / getMaxHealth();
        int p = f > 0.66f ? 1 : f > 0.33f ? 2 : 3;
        if (p > reachedPhase) {
            reachedPhase = p;
            summonQueued = true;
            summonTimer = SUMMON_EVERY;
        }
        if (phase() != reachedPhase) {
            entityData.set(PHASE, (byte) reachedPhase);
        }
    }

    /** How fast its hands move: 1, 1.15, 1.3 by phase. */
    public double speed() {
        return switch (reachedPhase) {
            case 1 -> 1.0;
            case 2 -> 1.15;
            default -> 1.3;
        };
    }

    // ------------------------------------------------------------------------------------------------ the eyes

    private void tickEyes() {
        int shut = 0;
        for (int k = 0; k < 4; k++) {
            if (eyeRest[k] > 0) {
                eyeRest[k]--;
            }
            if (eyeRest[k] > 0) {
                shut |= 1 << k;
            }
        }
        if (entityData.get(EYES_SHUT) != (byte) shut) {
            entityData.set(EYES_SHUT, (byte) shut);
        }
    }

    /**
     * Does eye k (open or not) see `e`: in front of its face and within 53 degrees of straight out (seen from above),
     * not right under it (hugging the stone), within range and in sight?
     */
    public boolean sees(int k, LivingEntity e) {
        Vec3 eye = eyePos(k);
        Vec3 to = e.getEyePosition().subtract(eye);
        double out = to.x * EYE_X[k] + to.z * EYE_Z[k];
        double flat = Math.sqrt(to.x * to.x + to.z * to.z);
        if (out < 0.6 || to.lengthSqr() > STARE_RANGE * STARE_RANGE || out / flat < EYE_COS || -to.y > out * 5.0) {
            return false;
        }
        Vec3 from = eye.add(EYE_X[k] * 0.3, 0, EYE_Z[k] * 0.3);
        return level().clip(new ClipContext(from, e.getEyePosition(), ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE,
                CollisionContext.empty())).getType() == HitResult.Type.MISS;
    }

    public boolean seenByAnyEye(LivingEntity e) {
        for (int k = 0; k < 4; k++) {
            if (sees(k, e)) {
                return true;
            }
        }
        return false;
    }

    /** The open eye that sees `e` best, or -1. */
    private int eyeFor(LivingEntity e) {
        int best = -1;
        double bc = -1;
        for (int k = 0; k < 4; k++) {
            if (eyeRest[k] > 0 || !sees(k, e)) {
                continue;
            }
            Vec3 to = e.getEyePosition().subtract(eyePos(k)).normalize();
            double c = to.x * EYE_X[k] + to.z * EYE_Z[k];
            if (c > bc) {
                bc = c;
                best = k;
            }
        }
        return best;
    }

    private void tickStare(ServerLevel sl) {
        if (stareEye >= 0) {
            LivingEntity t = staring;
            if (valid(t) && sees(stareEye, t)) {
                stareSeen++;
                stareMiss = 0;
                int amp = Math.min(3, stareSeen / 20);   // Slowness I..IV, a step each second
                if (stareSeen % 5 == 1 || stareSeen % 20 == 0) {
                    t.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 30, amp, false, true, true), this);
                }
                if (stareSeen >= (reachedPhase >= 3 ? STARE_PETRIFY_FAST : STARE_PETRIFY)) {
                    petrify(sl, t);
                    endStare(true);
                    return;
                }
            } else if (++stareMiss > STARE_GRACE || !valid(t)) {   // it lost you round the corner or behind cover
                endStare(true);
                return;
            }
            entityData.set(STARE_PROGRESS, (byte) Mth.clamp(stareSeen * 100 / (reachedPhase >= 3 ? STARE_PETRIFY_FAST : STARE_PETRIFY), 0, 100));
            return;
        }
        if (--stareCooldown > 0 || !valid(target)) {
            return;
        }
        int k = eyeFor(target);
        if (k >= 0) {
            startStare(k, target);
        }
    }

    /** The eye that sees `t` best locks on (tests and the harness can force it); false if none can. */
    public boolean startStare(LivingEntity t) {
        int k = eyeFor(t);
        if (k < 0) {
            return false;
        }
        startStare(k, t);
        return true;
    }

    /** Eye k locks on `t`. */
    public void startStare(int k, LivingEntity t) {
        staring = t;
        stareEye = k;
        stareSeen = 0;
        stareMiss = 0;
        entityData.set(STARE, t.getId());
        entityData.set(STARE_EYE, (byte) k);
        entityData.set(STARE_PROGRESS, (byte) 0);
        level().broadcastEntityEvent(this, EVENT_STARE);
        Vec3 e = eyePos(k);
        level().playSound(null, e.x, e.y, e.z, EndSounds.MONOLITH_STARE, SoundSource.HOSTILE, 3f, 1f);
    }

    /** The stare ends; `rest`: that eye shuts for a while. */
    private void endStare(boolean rest) {
        if (rest && stareEye >= 0) {
            eyeRest[stareEye] = Math.max(eyeRest[stareEye], EYE_REST);
        }
        stareEye = -1;
        stareSeen = 0;
        stareMiss = 0;
        staring = null;
        entityData.set(STARE, -1);
        entityData.set(STARE_EYE, (byte) -1);
        entityData.set(STARE_PROGRESS, (byte) 0);
        stareCooldown = switch (reachedPhase) {
            case 1 -> 40;
            case 2 -> 30;
            default -> 20;
        };
    }

    private void petrify(ServerLevel sl, LivingEntity t) {
        petrifyCalls++;
        Petrify.freeze(t, PETRIFY_TICKS, false);
        level().broadcastEntityEvent(this, EVENT_PETRIFY);
        sl.playSound(null, t.getX(), t.getY(), t.getZ(), EndSounds.MONOLITH_STARE, SoundSource.HOSTILE, 3f, 0.5f);
        crushNext = t;   // a hand comes for the statue
        actionCooldown = Math.min(actionCooldown, 2);
    }

    // ------------------------------------------------------------------------------------------------ the shrug

    /** Is `e` standing on the stone (any ledge or the top), not on the floor round it? */
    public boolean onPole(LivingEntity e) {
        if (home == null || Double.isNaN(floorY) || e.getY() < floorY + 0.9) {
            return false;
        }
        AABB foot = e.getBoundingBox().move(0, -0.2, 0);
        for (MonolithPart p : parts) {
            AABB top = p.getBoundingBox();
            if (foot.intersects(top.minX, top.maxY - 0.3, top.minZ, top.maxX, top.maxY + 0.3, top.maxZ)) {
                return true;
            }
        }
        return false;
    }

    private void tickShrug(ServerLevel sl) {
        int after = switch (reachedPhase) {
            case 1 -> 100;
            case 2 -> 70;
            default -> 50;
        };
        boolean any = false;
        for (ServerPlayer p : sl.players()) {
            if (valid(p) && p.distanceToSqr(this) < 20 * 20 && onPole(p)) {
                int n = standing.merge(p.getUUID(), 1, Integer::sum);
                any |= n >= after;
            } else {
                standing.remove(p.getUUID());
            }
        }
        if (shrugTimer < 0 && any) {
            shrug(sl);
        }
        if (shrugTimer >= 0 && --shrugTimer == 0) {
            shrugs++;
            for (ServerPlayer p : sl.players()) {
                if (valid(p) && onPole(p)) {
                    throwOff(p);
                }
            }
            for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(0.5),
                    e -> !(e instanceof Player) && valid(e) && onPole(e))) {
                throwOff(e);
            }
            standing.clear();
            shrugTimer = -1;
            sl.playSound(null, getX(), getY() + 8, getZ(), EndSounds.MONOLITH_SHRUG, SoundSource.HOSTILE, 4f, 0.7f);
            shake(sl, position(), 24, 1.4f, 14);
        }
    }

    /** It shudders (0.8 s warning) and then throws everyone off its ledges. */
    public void shrug(ServerLevel sl) {
        shrugTimer = SHRUG_WARN;
        level().broadcastEntityEvent(this, EVENT_SHUDDER);
        sl.playSound(null, getX(), getY() + 8, getZ(), EndSounds.MONOLITH_RUMBLE, SoundSource.HOSTILE, 4f, 0.6f);
        sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.OBSIDIAN.defaultBlockState()), getX(), getY() + 8, getZ(), 50,
                2.6, 6, 2.6, 0.05);
    }

    private void throwOff(LivingEntity e) {
        Vec3 away = new Vec3(e.getX() - getX(), 0, e.getZ() - getZ());
        away = away.lengthSqr() < 1.0E-3 ? new Vec3(1, 0, 0) : away.normalize();
        e.invulnerableTime = 0;
        e.hurt(damageSources().mobAttack(this), SHRUG_DAMAGE);
        e.setDeltaMovement(away.x * 1.1, 0.55, away.z * 1.1);
        e.hurtMarked = true;
        e.hasImpulse = true;
    }

    // ------------------------------------------------------------------------------------------------ the hands

    private void tickSummon(ServerLevel sl) {
        if (summonAt >= 0 && ++summonAt == SUMMON_AT) {
            summonObolisks(sl);
            shake(sl, position(), 32, 1.2f, 16);
        }
        if (summonAt >= SUMMON_TICKS) {
            summonAt = -1;
        }
    }

    private void chooseAction(ServerLevel sl) {
        if (reachedPhase >= 2 && summonTimer > 0) {
            summonTimer--;
        }
        if (summonAt < 0 && (summonQueued || reachedPhase >= 2 && summonTimer <= 0 && actionCooldown <= 0)) {
            summonQueued = false;
            summonTimer = SUMMON_EVERY;
            startSummon(sl);
            actionCooldown = Math.max(actionCooldown, SUMMON_TICKS);
            return;
        }
        if (--actionCooldown > 0) {
            return;
        }
        if (crushNext != null) {   // the statue
            LivingEntity v = crushNext;
            crushNext = null;
            if (valid(v) && hands.size() < MAX_HANDS) {
                startGrab(sl, v);
                actionCooldown = 20;
                return;
            }
        }
        if (!valid(target) || target.distanceToSqr(home) > (ARENA + 6) * (ARENA + 6)) {
            return;
        }
        int maxHands = switch (reachedPhase) {
            case 1 -> 1;
            case 2 -> 2;
            default -> 4;
        };
        if (hands.size() >= maxHands || onPole(target)) {
            return;   // on its ledges, the hands can't reach you (the shrug will)
        }
        boolean onFloor = Math.abs(target.getY() - floorY) < 1.3;
        int roll = random.nextInt(100);
        int cool = switch (reachedPhase) {
            case 1 -> 46;
            case 2 -> 34;
            default -> 24;
        };
        if (reachedPhase >= 3 && hands.isEmpty() && roll < 22 && onFloor) {
            startQuake(sl);
            actionCooldown = cool + 50;
        } else if (reachedPhase >= 2 && roll >= 62 && onFloor) {
            startGrab(sl, target);
            actionCooldown = cool;
        } else if (roll >= (reachedPhase >= 2 ? 40 : 66) && onFloor && !sweeping()) {
            startSweep(sl, target);
            actionCooldown = cool + 20;
        } else {
            startSlam(sl, target);
            actionCooldown = cool;
        }
    }

    private boolean sweeping() {
        for (MonolithHand h : hands) {
            if (h.kind() == MonolithHand.SWEEP || h.kind() == MonolithHand.QUAKE) {
                return true;
            }
        }
        return false;
    }

    private MonolithHand spawnHand(ServerLevel sl, byte kind, Vec3 at, float yaw, @Nullable LivingEntity t) {
        MonolithHand h = MonolithHand.create(sl, this, kind, at, yaw, t);
        handCalls[kind]++;
        return h;
    }

    private void add(ServerLevel sl, MonolithHand h) {
        sl.addFreshEntity(h);
        hands.add(h);
    }

    /** Is `p` a clear spot of arena floor for a hand to rise at (off the stone, inside the arena)? */
    private boolean handSpot(ServerLevel sl, Vec3 p) {
        double dx = p.x - home.x, dz = p.z - home.z;
        if (dx * dx + dz * dz > ARENA * ARENA || Math.abs(dx) < HALF + 1.4 && Math.abs(dz) < HALF + 1.4) {
            return false;
        }
        double f = findFloor(sl, new Vec3(p.x, floorY + 1.5, p.z));
        if (Double.isNaN(f) || Math.abs(f - floorY) > 1.01) {
            return false;
        }
        return sl.noCollision(new AABB(p.x - 0.7, f + 0.05, p.z - 0.7, p.x + 0.7, f + 2.5, p.z + 0.7));
    }

    private static float yawTowards(Vec3 from, Vec3 to) {
        return (float) (Mth.atan2(to.z - from.z, to.x - from.x) * Mth.RAD_TO_DEG) - 90f;
    }

    /** A hand rises 6 blocks from `t` (preferably between it and you) and topples onto you. */
    public void startSlam(ServerLevel sl, LivingEntity t) {
        Vec3 tp = new Vec3(t.getX(), floorY, t.getZ());
        double base = Math.atan2(home.z - tp.z, home.x - tp.x);
        for (int i = 0; i < 16; i++) {
            double a = base + (i % 2 == 0 ? 1 : -1) * ((i + 1) / 2) * (Math.PI / 8);
            Vec3 p = tp.add(Math.cos(a) * MonolithHand.SLAM_REACH, 0, Math.sin(a) * MonolithHand.SLAM_REACH);
            if (handSpot(sl, p)) {
                add(sl, spawnHand(sl, MonolithHand.SLAM, new Vec3(p.x, floorY, p.z), yawTowards(p, tp), t));
                return;
            }
        }
        startGrab(sl, t);   // no room for a slam: it comes up under you instead
    }

    /** A hand bursts up at its foot, falls flat and sweeps round it through where you are. */
    public void startSweep(ServerLevel sl, LivingEntity t) {
        startSweep(sl, t, random.nextBoolean() ? 1 : -1);
    }

    /** The sweep, turning `dir` (+1: from north towards east). */
    public void startSweep(ServerLevel sl, LivingEntity t, int dir) {
        double at = Math.atan2(t.getZ() - home.z, t.getX() - home.x);
        double start = at - dir * 1.7, span = 4.1;
        MonolithHand h = spawnHand(sl, MonolithHand.SWEEP, new Vec3(home.x, floorY, home.z), 0f, t);
        int ticks = (int) Math.ceil(span / (Math.toRadians(4.5) * speed())) + 8;
        h.sweepAround(new Vec3(home.x, floorY, home.z), MonolithHand.SWEEP_RADIUS, start, dir, ticks);
        add(sl, h);
    }

    /** The floor cracks under `t`; a hand bursts up there and grabs whoever is still on it. */
    public void startGrab(ServerLevel sl, LivingEntity t) {
        Vec3 p = new Vec3(t.getX(), floorY, t.getZ());
        double f = findFloor(sl, t.position().add(0, 0.5, 0));
        if (!Double.isNaN(f)) {
            p = new Vec3(p.x, f, p.z);
        }
        add(sl, spawnHand(sl, MonolithHand.GRAB, p, yawTowards(p, home), t));
    }

    /** Four hands rise on its four sides and topple outward together; the shockwave runs out from there. */
    public void startQuake(ServerLevel sl) {
        for (int k = 0; k < 4; k++) {
            Vec3 p = new Vec3(home.x + EYE_X[k] * (HALF + 1.9), floorY, home.z + EYE_Z[k] * (HALF + 1.9));
            add(sl, spawnHand(sl, MonolithHand.QUAKE, p, yawTowards(home, p), target));
        }
        sl.playSound(null, getX(), getY() + 8, getZ(), EndSounds.MONOLITH_CLAP, SoundSource.HOSTILE, 3f, 0.6f);
    }

    /** A hand burst out of the floor: the clients flare its veins and eyes. */
    void handErupted() {
        level().broadcastEntityEvent(this, EVENT_ERUPT);
    }

    /** A quake hand hit the floor: the first one sets off the shockwave. */
    void quakeLanded(ServerLevel sl) {
        if (ringAge >= 0) {
            return;
        }
        ringAge = 0;
        ringHit.clear();
        ringCentre = new Vec3(home.x, floorY, home.z);
        entityData.set(RING, new Vector3f((float) (ringCentre.x - getX()), (float) (ringCentre.y - getY()), (float) (ringCentre.z - getZ())));
        level().broadcastEntityEvent(this, EVENT_RING);
        sl.playSound(null, ringCentre.x, ringCentre.y, ringCentre.z, EndSounds.MONOLITH_CLAP, SoundSource.HOSTILE, 5f, 1f);
        shake(sl, ringCentre, 32, 2.2f, 18);
    }

    /** The quake's shockwave runs out along the floor; whoever is on the floor where it passes is hit (jump it). */
    private void tickRing(ServerLevel sl) {
        if (ringAge < 0) {
            return;
        }
        ringAge++;
        double r = RING_START + RING_SPEED * ringAge;
        if (r > RING_MAX) {
            ringAge = -1;
            return;
        }
        Vec3 c = ringCentre;
        AABB box = new AABB(c.x - r - 1, c.y - 1, c.z - r - 1, c.x + r + 1, c.y + 3, c.z + r + 1);
        for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, box, e -> valid(e) || e instanceof Player && e.isAlive())) {
            if (ringHit.contains(e.getId()) || e instanceof Player p && p.getAbilities().invulnerable) {
                continue;
            }
            double dx = e.getX() - c.x, dz = e.getZ() - c.z;
            double d = Math.sqrt(dx * dx + dz * dz);
            if (Math.abs(d - r) > RING_WIDTH + e.getBbWidth() * 0.5 || e.getY() - c.y > RING_JUMP || e.getY() < c.y - 1) {
                continue;
            }
            ringHit.add(e.getId());
            e.invulnerableTime = 0;
            if (e.hurt(damageSources().mobAttack(this), QUAKE_DAMAGE)) {
                Vec3 away = d < 1.0E-3 ? new Vec3(1, 0, 0) : new Vec3(dx / d, 0, dz / d);
                e.setDeltaMovement(e.getDeltaMovement().add(away.x * 0.6, 0.35, away.z * 0.6));
                e.hurtMarked = true;
            }
        }
        if (ringAge % 2 == 0) {
            int n = (int) (r * 3);
            for (int i = 0; i < n; i++) {
                double a = Math.PI * 2 * i / n;
                if (random.nextInt(3) == 0) {
                    sl.sendParticles(ParticleTypes.CLOUD, c.x + Math.cos(a) * r, c.y + 0.1, c.z + Math.sin(a) * r, 1, 0, 0.02, 0, 0.01);
                }
            }
        }
    }

    public boolean ringActive() {
        return ringAge >= 0;
    }

    public void startSummon(ServerLevel sl) {
        summonAt = 0;
        level().broadcastEntityEvent(this, EVENT_SUMMON);
        sl.playSound(null, getX(), getY() + 11, getZ(), EndSounds.MONOLITH_SUMMON, SoundSource.HOSTILE, 4f, 1f);
    }

    private void summonObolisks(ServerLevel sl) {
        obolisks.removeIf(id -> {
            Entity e = sl.getEntity(id);
            return e == null || !e.isAlive();
        });
        int n = Math.min(2, MAX_OBOLISKS - obolisks.size());
        boolean brute = reachedPhase == 2 && obolisks.stream().noneMatch(id -> sl.getEntity(id) instanceof MonolithBrute);
        for (int i = 0; i < n; i++) {
            BlockPos at = summonSpot(sl);
            if (at == null) {
                continue;
            }
            summonCalls++;
            sl.sendParticles(ParticleTypes.REVERSE_PORTAL, at.getX() + 0.5, at.getY() + 1, at.getZ() + 0.5, 50, 0.7, 1.4, 0.7, 0.1);
            sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.CRYING_OBSIDIAN.defaultBlockState()), at.getX() + 0.5,
                    at.getY() + 0.2, at.getZ() + 0.5, 30, 0.8, 0.1, 0.8, 0.2);
            Entity minion = brute && i == 0 ? MonolithBrute.spawnAwake(sl, at, valid(target) ? target : null)
                    : Obolisk.spawnAwake(sl, at, valid(target) ? target : null);
            if (minion != null) {
                obolisks.add(minion.getUUID());
            }
        }
    }

    /** A clear spot on the arena floor 6-10 blocks out. */
    @Nullable
    private BlockPos summonSpot(ServerLevel sl) {
        for (int i = 0; i < 16; i++) {
            double a = random.nextDouble() * Math.PI * 2, dist = 6 + random.nextDouble() * 4;
            double x = home.x + Math.cos(a) * dist, z = home.z + Math.sin(a) * dist;
            BlockPos at = BlockPos.containing(x, floorY, z);
            AABB room = new AABB(at.getX() - 0.4, at.getY(), at.getZ() - 0.4, at.getX() + 1.4, at.getY() + 3.7, at.getZ() + 1.4);
            if (sl.getBlockState(at.below()).isFaceSturdy(sl, at.below(), Direction.UP) && sl.noCollision(room)) {
                return at;
            }
        }
        return null;
    }

    // ------------------------------------------------------------------------------------------------ the serpents

    /** Is `t` on or near the pillar, where a serpent strikes: its ledges, up off the floor round it, or at its foot? */
    public boolean nearPole(LivingEntity t) {
        if (home == null || Double.isNaN(floorY)) {
            return false;
        }
        double dx = t.getX() - home.x, dz = t.getZ() - home.z;
        return onPole(t) || Math.max(Math.abs(dx), Math.abs(dz)) < NEAR_POLE || t.getY() > floorY + 2.5 && dx * dx + dz * dz < 12 * 12;
    }

    /** World position of serpent k's root and its head at rest. */
    public Vec3 snakeRoot(int k) {
        return position().add(SNAKE_ROOT[k]);
    }

    public Vec3 snakeHead(int k) {
        return position().add(SNAKE_HEAD[k]);
    }

    /** The serpent that strikes `t` (the nearest one that reaches; the great serpent only from the second phase), or -1. */
    public int strikerFor(LivingEntity t) {
        int best = -1;
        double bd = Double.MAX_VALUE;
        Vec3 at = t.position().add(0, t.getBbHeight() * 0.5, 0);
        for (int k = 0; k <= GREAT; k++) {
            if (k == GREAT && reachedPhase < 2) {
                continue;
            }
            double reach = snakeRoot(k).distanceTo(at);
            double d = snakeHead(k).distanceToSqr(at) * (k == GREAT ? 0.8 : 1.0);   // the great serpent likes to lead
            if (reach <= STRIKE_REACH && d < bd) {
                bd = d;
                best = k;
            }
        }
        return best;
    }

    /** The cobra whose head is nearest `t` (it spits). */
    private int spitterFor(LivingEntity t) {
        int best = 0;
        double bd = Double.MAX_VALUE;
        for (int k = 0; k < GREAT; k++) {
            double d = snakeHead(k).distanceToSqr(t.position());
            if (d < bd) {
                bd = d;
                best = k;
            }
        }
        return best;
    }

    private boolean anyoneUp(ServerLevel sl) {
        for (ServerPlayer p : sl.players()) {
            if (valid(p) && (onPole(p) || aroundCrown(p))) {
                return true;
            }
        }
        return false;
    }

    /** Up round its crown, where the cobras sweep. */
    public boolean aroundCrown(LivingEntity e) {
        if (home == null) {
            return false;
        }
        double dx = e.getX() - home.x, dz = e.getZ() - home.z;
        return e.getY() > floorY + 12.5 && dx * dx + dz * dz < CROWN_REACH * CROWN_REACH;
    }

    private void tickCobras(ServerLevel sl) {
        if (cobraKind != 0) {
            tickCobraAttack(sl);
            return;
        }
        if (--cobraCooldown > 0 || !valid(target)) {
            return;
        }
        LivingEntity t = target;
        if (reachedPhase >= 3 && anyoneUp(sl) && random.nextInt(2) == 0) {
            startCoilSweep(sl);
            return;
        }
        int k = nearPole(t) ? strikerFor(t) : -1;
        if (k >= 0) {
            startCobraStrike(sl, k, t);
            return;
        }
        double dx = t.getX() - home.x, dz = t.getZ() - home.z;
        if (dx * dx + dz * dz > 6 * 6 && hasLineOfSightFrom(snakeHead(spitterFor(t)), t)) {
            startVenomSpit(sl, spitterFor(t), t);
        } else {
            cobraCooldown = 20;
        }
    }

    private boolean hasLineOfSightFrom(Vec3 from, LivingEntity t) {
        return level().clip(new ClipContext(from, t.getEyePosition(), ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE,
                CollisionContext.empty())).getType() == HitResult.Type.MISS;
    }

    private void setCobra(int kind, int snake, Vec3 point) {
        cobraKind = kind;
        cobraSnake = snake;
        cobraTicks = 0;
        cobraPoint = point;
        entityData.set(COBRA_AT, new Vector3f((float) (point.x - getX()), (float) (point.y - getY()), (float) (point.z - getZ())));
        entityData.set(COBRA, (byte) (kind << 3 | snake));
    }

    private void aim(Vec3 point) {
        cobraPoint = point;
        entityData.set(COBRA_AT, new Vector3f((float) (point.x - getX()), (float) (point.y - getY()), (float) (point.z - getZ())));
    }

    private void endCobra(int cooldown) {
        cobraKind = 0;
        cobraTarget = null;
        cobraCooldown = Math.max(cobraCooldown, cooldown);
        entityData.set(COBRA, (byte) 0);
    }

    /** Serpent k flares its hood and strikes at `t` (tests and the harness can force it). */
    public void startCobraStrike(ServerLevel sl, int k, LivingEntity t) {
        cobraTarget = t;
        setCobra(COBRA_STRIKE, k, t.position());
        Vec3 h = snakeHead(k);
        sl.playSound(null, h.x, h.y, h.z, EndSounds.COBRA_HISS, SoundSource.HOSTILE, 3f, k == GREAT ? 0.6f : 0.9f);
    }

    /** Cobra k flares its hood and spits venom at `t`. */
    public void startVenomSpit(ServerLevel sl, int k, LivingEntity t) {
        cobraTarget = t;
        setCobra(COBRA_SPIT, k, t.position());
        Vec3 h = snakeHead(k);
        sl.playSound(null, h.x, h.y, h.z, EndSounds.COBRA_HISS, SoundSource.HOSTILE, 3f, 1.1f);
    }

    /** All its serpents flare at once; then the coils tighten and the cobras sweep the crown. */
    public void startCoilSweep(ServerLevel sl) {
        setCobra(COBRA_COIL, 0, position());
        sl.playSound(null, getX(), getY() + 16, getZ(), EndSounds.COBRA_HISS, SoundSource.HOSTILE, 5f, 0.5f);
        sl.playSound(null, getX(), getY() + 8, getZ(), EndSounds.MONOLITH_RUMBLE, SoundSource.HOSTILE, 4f, 0.7f);
    }

    private void tickCobraAttack(ServerLevel sl) {
        cobraTicks++;
        int k = cobraSnake;
        Vec3 head = snakeHead(Math.min(k, GREAT));
        if (cobraKind != COBRA_COIL && cobraTicks % 3 == 0 && cobraTicks < (cobraKind == COBRA_STRIKE ? STRIKE_WARN : SPIT_WARN)) {
            sl.sendParticles(EndParticles.MONOLITH_MOTE, head.x, head.y, head.z, 3, 0.4, 0.3, 0.4, 0.02);
            sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.CRYING_OBSIDIAN.defaultBlockState()), head.x, head.y - 0.3,
                    head.z, 2, 0.2, 0.1, 0.2, 0.0);
        }
        switch (cobraKind) {
            case COBRA_STRIKE -> {
                LivingEntity t = cobraTarget;
                if (cobraTicks <= STRIKE_WARN - STRIKE_LOCK && valid(t)) {   // it follows you until it locks on
                    aim(t.position());
                }
                if (cobraTicks == STRIKE_WARN) {
                    sl.playSound(null, head.x, head.y, head.z, EndSounds.COBRA_STRIKE, SoundSource.HOSTILE, 3f, k == GREAT ? 0.7f : 1f);
                }
                if (cobraTicks == STRIKE_WARN + STRIKE_LUNGE) {
                    strikeLands(sl);
                }
                if (cobraTicks >= STRIKE_WARN + STRIKE_LUNGE + STRIKE_HOLD + STRIKE_BACK) {
                    endCobra(switch (reachedPhase) {
                        case 1 -> 80;
                        case 2 -> 60;
                        default -> 45;
                    });
                }
            }
            case COBRA_SPIT -> {
                int globs = reachedPhase;
                int n = cobraTicks - SPIT_WARN;
                if (n >= 0 && n % SPIT_GAP == 0 && n / SPIT_GAP < globs && valid(cobraTarget)) {
                    spit(sl, k, cobraTarget);
                }
                if (n >= SPIT_GAP * globs + 8) {
                    endCobra(switch (reachedPhase) {
                        case 1 -> 120;
                        case 2 -> 90;
                        default -> 70;
                    });
                }
            }
            case COBRA_COIL -> {
                if (cobraTicks == COIL_WARN) {
                    sl.playSound(null, getX(), getY() + 14, getZ(), EndSounds.COIL_SWEEP, SoundSource.HOSTILE, 5f, 0.8f);
                    shake(sl, position(), 32, 1.6f, 20);
                }
                if (cobraTicks < COIL_WARN && cobraTicks % 4 == 0) {   // light runs up its coils
                    double y = getY() + 2 + cobraTicks / (double) COIL_WARN * 12;
                    for (int i = 0; i < 8; i++) {
                        double a = random.nextDouble() * Math.PI * 2;
                        sl.sendParticles(EndParticles.MONOLITH_MOTE, getX() + Math.cos(a) * 3, y, getZ() + Math.sin(a) * 3, 1, 0, 0.05, 0, 0.02);
                    }
                }
                if (cobraTicks == COIL_WARN + COIL_HIT) {
                    coilHits(sl);
                }
                if (cobraTicks >= COIL_WARN + COIL_TICKS) {
                    endCobra(100);
                }
            }
            default -> endCobra(20);
        }
    }

    /** The bite: everyone within STRIKE_RADIUS of where it struck takes 12 and is knocked hard away from the stone. */
    private void strikeLands(ServerLevel sl) {
        Vec3 at = cobraPoint;
        sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.OBSIDIAN.defaultBlockState()), at.x, at.y + 0.5, at.z, 30, 0.6,
                0.4, 0.6, 0.2);
        sl.sendParticles(ParticleTypes.CRIT, at.x, at.y + 1, at.z, 16, 0.5, 0.5, 0.5, 0.3);
        sl.sendParticles(EndParticles.MONOLITH_MOTE, at.x, at.y + 0.6, at.z, 12, 0.6, 0.4, 0.6, 0.06);
        shake(sl, at, 16, 0.8f, 8);
        AABB box = new AABB(at, at).inflate(STRIKE_RADIUS + 1, 2.5, STRIKE_RADIUS + 1);
        for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, box, e -> valid(e) || e instanceof Player && e.isAlive())) {
            if (e instanceof Player p && p.getAbilities().invulnerable) {
                continue;
            }
            Vec3 c = e.position().add(0, e.getBbHeight() * 0.5, 0);
            double dx = c.x - at.x, dz = c.z - at.z, dy = c.y - (at.y + 0.9);
            if (dx * dx + dz * dz > STRIKE_RADIUS * STRIKE_RADIUS || Math.abs(dy) > 2.0) {
                continue;
            }
            e.invulnerableTime = 0;
            if (e.hurt(damageSources().mobAttack(this), STRIKE_DAMAGE)) {
                strikeHits++;
                Vec3 away = new Vec3(e.getX() - getX(), 0, e.getZ() - getZ());
                away = away.lengthSqr() < 1.0E-3 ? new Vec3(1, 0, 0) : away.normalize();
                e.setDeltaMovement(away.x * 1.3, 0.55, away.z * 1.3);
                e.hurtMarked = true;
                e.hasImpulse = true;
            }
        }
    }

    /** A glob of venom from cobra k's jaws, lobbed to land on `t`. */
    private void spit(ServerLevel sl, int k, LivingEntity t) {
        MonolithVenom v = EndEntities.MONOLITH_VENOM.create(sl);
        if (v == null) {
            return;
        }
        spits++;
        Vec3 from = snakeHead(k);
        Vec3 to = t.position().add(t.getDeltaMovement().scale(10)).add((random.nextDouble() - 0.5) * 0.8, 0.4, (random.nextDouble() - 0.5) * 0.8);
        double g = 0.05, flat = Math.sqrt((to.x - from.x) * (to.x - from.x) + (to.z - from.z) * (to.z - from.z));
        double T = Mth.clamp(flat / 0.9, 14, 40);
        Vec3 vel = new Vec3((to.x - from.x) / T, (to.y - from.y + 0.5 * g * T * T) / T, (to.z - from.z) / T).scale(1.06);
        v.setOwner(this);
        v.moveTo(from.x, from.y, from.z, 0f, 0f);
        v.setDeltaMovement(vel);
        sl.addFreshEntity(v);
        sl.playSound(null, from.x, from.y, from.z, EndSounds.COBRA_SPIT, SoundSource.HOSTILE, 2.5f, 0.9f + random.nextFloat() * 0.2f);
    }

    /** The sweep: everyone on its ledges or up round its crown takes 8 and is flung off. */
    private void coilHits(ServerLevel sl) {
        for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(4, 4, 4),
                e -> (valid(e) || e instanceof Player && e.isAlive()) && (onPole(e) || aroundCrown(e)))) {
            if (e instanceof Player p && p.getAbilities().invulnerable) {
                continue;
            }
            Vec3 away = new Vec3(e.getX() - getX(), 0, e.getZ() - getZ());
            away = away.lengthSqr() < 1.0E-3 ? new Vec3(1, 0, 0) : away.normalize();
            e.invulnerableTime = 0;
            if (e.hurt(damageSources().mobAttack(this), COIL_DAMAGE)) {
                coilHits++;
            }
            e.setDeltaMovement(away.x * 1.6, 0.6, away.z * 1.6);
            e.hurtMarked = true;
            e.hasImpulse = true;
        }
    }

    static void shake(ServerLevel sl, Vec3 at, double radius, float strength, int ticks) {
        for (ServerPlayer p : sl.players()) {
            double d = p.position().distanceTo(at);
            if (d < radius && ServerPlayNetworking.canSend(p, CameraShakePayload.TYPE)) {
                ServerPlayNetworking.send(p, new CameraShakePayload(strength * (float) (1 - d / radius * 0.7), ticks));
            }
        }
    }

    // ------------------------------------------------------------------------------------------------ damage

    /** A hit on one of its masses: an open eye takes double and flinches shut; everything else is the body. */
    boolean hurtPart(MonolithPart part, DamageSource source, float amount) {
        int k = "head".equals(part.name) ? eyeAt(hitPoint(part, source)) : -1;
        if (k >= 0 && !level().isClientSide && isAlive()) {
            eyeHitNow = true;
            boolean hurt = hurt(source, amount * 2f);
            eyeHitNow = false;
            if (hurt) {
                eyeHits++;
                eyeRest[k] = Math.max(eyeRest[k], EYE_FLINCH);
                if (stareEye == k) {
                    endStare(false);
                }
                level().broadcastEntityEvent(this, (byte) (EVENT_EYE_HIT + k));
            }
            return hurt;
        }
        return hurt(source, amount);
    }

    /** Where the blow landed: the projectile, or the attacker's line of sight into the part. */
    @Nullable
    private Vec3 hitPoint(MonolithPart part, DamageSource source) {
        Entity direct = source.getDirectEntity();
        if (direct != null && direct != source.getEntity()) {
            Vec3 from = direct.position(), to = from.add(direct.getDeltaMovement().scale(2));
            return part.getBoundingBox().inflate(0.4).clip(from.subtract(direct.getDeltaMovement()), to).orElse(from);
        }
        if (source.getEntity() instanceof LivingEntity a) {
            Vec3 eye = a.getEyePosition();
            return part.getBoundingBox().clip(eye, eye.add(a.getLookAngle().scale(8))).orElse(null);
        }
        return null;
    }

    /** The open eye at `p` (on its face), or -1. */
    public int eyeAt(@Nullable Vec3 p) {
        if (p == null) {
            return -1;
        }
        for (int k = 0; k < 4; k++) {
            if (eyeRest[k] > 0) {
                continue;
            }
            Vec3 c = eyePos(k);
            Vec3 d = p.subtract(c);
            double out = d.x * EYE_X[k] + d.z * EYE_Z[k];
            double lat = d.x * EYE_Z[k] - d.z * EYE_X[k];
            if (out > -0.35 && out < 0.9 && Math.abs(lat) < EYE_HALF_W && Math.abs(d.y) < EYE_HALF_H + 0.15) {
                return k;
            }
        }
        return -1;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (isInvulnerableTo(source)) {
            return false;
        }
        if (source.is(DamageTypeTags.IS_PROJECTILE) && !eyeHitNow) {
            amount *= 0.5f;
        }
        if (!level().isClientSide && source.getEntity() instanceof LivingEntity attacker && valid(attacker) && !isAwake()) {
            target = attacker;   // hit while it slept
            provoked = true;
        }
        boolean hurt = super.hurt(source, amount);
        if (hurt && !level().isClientSide && random.nextInt(3) == 0 && isAlive()) {
            level().broadcastEntityEvent(this, EVENT_SHUDDER);
        }
        return hurt;
    }

    @Override
    public boolean isInvulnerableTo(DamageSource source) {
        return source.is(DamageTypeTags.IS_FALL) || source.is(DamageTypeTags.IS_DROWNING) || source.is(DamageTypeTags.IS_FIRE)
                || source.is(DamageTypes.IN_WALL) || source.is(DamageTypes.CRAMMING) || super.isInvulnerableTo(source);
    }

    // ------------------------------------------------------------------------------------------------ death

    @Override
    public void die(DamageSource source) {
        endStare(false);
        endCobra(0);
        ringAge = -1;
        super.die(source);
    }

    @Override
    protected void tickDeath() {
        deathTime++;
        if (!(level() instanceof ServerLevel sl)) {
            return;
        }
        if (deathTime == 1) {
            bossEvent.setProgress(0f);
            shake(sl, position(), 40, 1.2f, DEATH_TICKS);
        }
        if (deathTime % 3 == 0 && deathTime < DEATH_TICKS) {   // it cracks and crumbles; from 1.7 s the stack falls
            double y = getY() + 2 + random.nextDouble() * (deathTime < 34 ? 13 : 6);
            sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.OBSIDIAN.defaultBlockState()), getX(), y, getZ(), 24,
                    2.2, 1.0, 2.2, 0.2);
            sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.CRYING_OBSIDIAN.defaultBlockState()), getX(), y, getZ(), 6,
                    2.0, 0.8, 2.0, 0.1);
            sl.sendParticles(EndParticles.ECLIPSE_MOTE, getX(), y, getZ(), 4, 2.4, 1.2, 2.4, 0.05);
            sl.playSound(null, getX(), y, getZ(), SoundEvents.DEEPSLATE_BREAK, SoundSource.HOSTILE, 2f, 0.5f + deathTime / 160f);
        }
        if (deathTime == 47 || deathTime == 55 || deathTime == 58) {   // the cap, then the eye stone, crash down
            sl.playSound(null, getX(), getY(), getZ(), EndSounds.MONOLITH_SLAM, SoundSource.HOSTILE, 4f, 0.6f);
            shake(sl, position(), 32, 2.4f, 16);
            sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.OBSIDIAN.defaultBlockState()), getX(), getY() + 0.5, getZ(),
                    80, 3.5, 0.3, 3.5, 0.3);
        }
        if (deathTime >= DEATH_TICKS && !isRemoved()) {
            Vec3 c = position().add(0, 1.5, 0);
            sl.sendParticles(ParticleTypes.EXPLOSION_EMITTER, c.x, c.y, c.z, 1, 0, 0, 0, 0);
            sl.sendParticles(ParticleTypes.REVERSE_PORTAL, c.x, c.y + 1, c.z, 120, 2.5, 2, 2.5, 0.2);
            sl.playSound(null, c.x, c.y, c.z, SoundEvents.GENERIC_EXPLODE.value(), SoundSource.HOSTILE, 3f, 0.6f);
            shake(sl, c, 40, 3f, 30);
            if (lootPending) {
                lootPending = false;
                dropAllDeathLoot(sl, pendingLoot != null ? pendingLoot : damageSources().generic());
                pendingLoot = null;
            }
            level().broadcastEntityEvent(this, (byte) 60);
            remove(RemovalReason.KILLED);
        }
    }

    /** The loot waits for the end of the collapse. */
    @Override
    protected void dropAllDeathLoot(ServerLevel level, DamageSource source) {
        if (deathTime < DEATH_TICKS) {
            pendingLoot = source;
            lootPending = true;
            return;
        }
        super.dropAllDeathLoot(level, source);
    }

    @Override
    protected void dropCustomDeathLoot(ServerLevel level, DamageSource source, boolean recentlyHit) {
        super.dropCustomDeathLoot(level, source, recentlyHit);
        spawnAtLocation(new ItemStack(EndItems.MONOLITH_EYE, 4), 1.5f);
        spawnAtLocation(new ItemStack(EndBlocks.METEORITE_CORE), 1.0f);
        spawnAtLocation(new ItemStack(EndItems.MONOLITH_CREST), 1.0f);   // the Bulwark's template: only the Monolith drops it
    }

    @Override
    public void remove(RemovalReason reason) {
        super.remove(reason);
        bossEvent.removeAllPlayers();
        MonolithPart.LIVE.remove(this);
    }

    @Override
    public void onClientRemoval() {
        super.onClientRemoval();
        MonolithPart.LIVE.remove(this);
    }

    @Override
    public void stopSeenByPlayer(ServerPlayer player) {
        super.stopSeenByPlayer(player);
        bossEvent.removePlayer(player);
    }

    @Override
    public void setCustomName(@Nullable Component name) {
        super.setCustomName(name);
        bossEvent.setName(getDisplayName());
    }

    // ------------------------------------------------------------------------------------------------ sounds

    @Nullable
    @Override
    protected SoundEvent getAmbientSound() {
        return isAwake() ? EndSounds.MONOLITH_AMBIENT : null;
    }

    @Override
    public int getAmbientSoundInterval() {
        return 160;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return EndSounds.MONOLITH_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return EndSounds.MONOLITH_DEATH;
    }

    @Override
    protected float getSoundVolume() {
        return 3f;
    }

    // ------------------------------------------------------------------------------------------------ client

    private void clientTick() {
        if (!isDeadOrDying() && playerNear(AURA_RANGE)) {
            aura();
        }
        int k = stareEye();
        if (k >= 0 && stareTarget() >= 0 && tickCount % 2 == 0) {   // the gaze: motes stream from the staring eye to you
            Entity t = level().getEntity(stareTarget());
            if (t != null) {
                Vec3 eye = eyePos(k).add(EYE_X[k] * 0.2, 0, EYE_Z[k] * 0.2);
                Vec3 d = t.getEyePosition().subtract(eye).normalize().scale(0.6);
                level().addParticle(EndParticles.ECLIPSE_MOTE, eye.x, eye.y, eye.z, d.x, d.y, d.z);
            }
        }
    }

    /** Is any player (spectators too: they watch) within `range` of its middle? */
    private boolean playerNear(double range) {
        for (Player p : level().players()) {
            if (p.distanceToSqr(getX(), getY() + 8, getZ()) < range * range) {
                return true;
            }
        }
        return false;
    }

    /**
     * Client, near players only: its aura. Violet motes rise off the stone and smoulder off the crown, a dark violet
     * haze pools round its foot, ender sparks rise from its foot and are drawn into its open eyes; denser by phase,
     * and only a whisper of it while it sleeps.
     */
    private void aura() {
        Level lv = level();
        boolean awake = isAwake();
        int ph = awake ? phase() : 0;
        double x = getX(), y = getY(), z = getZ();
        int motes = awake ? ph : tickCount % 6 == 0 ? 1 : 0;
        for (int i = 0; i < motes; i++) {
            double a = random.nextDouble() * Math.PI * 2, rad = 2.7 + random.nextDouble() * 1.4;
            lv.addParticle(EndParticles.MONOLITH_MOTE, x + Math.cos(a) * rad, y + 0.3 + random.nextDouble() * 15.5, z + Math.sin(a) * rad,
                    Math.cos(a) * 0.01, 0.025 + random.nextDouble() * 0.035, Math.sin(a) * 0.01);
        }
        if (awake && random.nextInt(4 - ph) == 0) {   // the crown smoulders
            lv.addParticle(EndParticles.MONOLITH_MOTE, x + (random.nextDouble() - 0.5) * 3.2, y + 15.6 + random.nextDouble() * 2.5,
                    z + (random.nextDouble() - 0.5) * 3.2, 0, 0.04 + random.nextDouble() * 0.04, 0);
        }
        if (tickCount % (awake ? 5 - ph : 8) == 0) {   // the haze at its foot
            double a = random.nextDouble() * Math.PI * 2, rad = 2.9 + random.nextDouble() * 2.3;
            lv.addParticle(EndParticles.MONOLITH_HAZE, x + Math.cos(a) * rad, y + 0.2 + random.nextDouble() * 0.5, z + Math.sin(a) * rad,
                    Math.cos(a) * 0.012, 1.3 + random.nextDouble() * 1.0 + 0.25 * ph, Math.sin(a) * 0.012);
        }
        if (!awake) {
            return;
        }
        if (random.nextInt(3) < ph) {   // ender sparks rising off its foot
            double a = random.nextDouble() * Math.PI * 2, rad = 2.7 + random.nextDouble();
            lv.addParticle(ParticleTypes.REVERSE_PORTAL, x + Math.cos(a) * rad, y + random.nextDouble() * 2, z + Math.sin(a) * rad,
                    0, 0.04 + random.nextDouble() * 0.04, 0);
        }
        if (tickCount % (6 - ph) == 0) {   // and drawn into its open eyes
            int k = random.nextInt(4);
            if (!eyeShut(k)) {
                Vec3 e = eyePos(k);
                lv.addParticle(ParticleTypes.PORTAL, e.x + EYE_X[k] * 0.15, e.y, e.z + EYE_Z[k] * 0.15,
                        (random.nextDouble() - 0.5) * 2.4 + EYE_X[k] * 1.6, (random.nextDouble() - 0.5) * 1.4,
                        (random.nextDouble() - 0.5) * 2.4 + EYE_Z[k] * 1.6);
            }
        }
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (COBRA.equals(key) && level().isClientSide) {
            if (entityData.get(COBRA) != 0 && cobraKindSeen != entityData.get(COBRA)) {
                cobraStart = tickCount;
            }
            cobraKindSeen = entityData.get(COBRA);
        }
    }

    private byte cobraKindSeen;

    @Override
    public void handleEntityEvent(byte id) {
        if (id >= EVENT_EYE_HIT && id < EVENT_EYE_HIT + 4) {
            int k = id - EVENT_EYE_HIT;
            eyeHitAt[k] = tickCount;
            Vec3 e = eyePos(k);
            for (int i = 0; i < 12; i++) {
                level().addParticle(EndParticles.ECLIPSE_MOTE, e.x + EYE_X[k] * 0.3, e.y + (random.nextDouble() - 0.5), e.z + EYE_Z[k] * 0.3,
                        EYE_X[k] * 0.15 + (random.nextDouble() - 0.5) * 0.1, 0.05, EYE_Z[k] * 0.15 + (random.nextDouble() - 0.5) * 0.1);
            }
            return;
        }
        switch (id) {
            case EVENT_WAKE -> wakeState.start(tickCount);
            case EVENT_SHUDDER -> shudderState.start(tickCount);
            case EVENT_SUMMON -> summonState.start(tickCount);
            case EVENT_RING -> ringStart = tickCount;
            case EVENT_STARE, EVENT_PETRIFY -> {
                int k = Math.max(0, stareEye());
                Vec3 eye = eyePos(k);
                if (id == EVENT_STARE) {
                    stareFlareAt = tickCount;
                }
                for (int i = 0; i < 16; i++) {
                    level().addParticle(EndParticles.ECLIPSE_MOTE, eye.x + (random.nextDouble() - 0.5) * 2, eye.y + (random.nextDouble() - 0.5),
                            eye.z + (random.nextDouble() - 0.5) * 2, 0, 0.05, 0);
                }
                for (int i = 0; i < 20; i++) {   // ender light pulled into the eye
                    level().addParticle(ParticleTypes.PORTAL, eye.x + EYE_X[k] * 0.15, eye.y, eye.z + EYE_Z[k] * 0.15,
                            (random.nextDouble() - 0.5) * 3 + EYE_X[k] * 2.2, (random.nextDouble() - 0.5) * 2,
                            (random.nextDouble() - 0.5) * 3 + EYE_Z[k] * 2.2);
                }
            }
            case EVENT_ERUPT -> {   // a hand broke the floor: light surges up its veins
                eruptFlareAt = tickCount;
                for (int i = 0; i < 24; i++) {
                    double a = random.nextDouble() * Math.PI * 2, rad = 2.6 + random.nextDouble() * 0.6;
                    level().addParticle(EndParticles.MONOLITH_MOTE, getX() + Math.cos(a) * rad, getY() + random.nextDouble() * 4,
                            getZ() + Math.sin(a) * rad, Math.cos(a) * 0.02, 0.12 + random.nextDouble() * 0.12, Math.sin(a) * 0.02);
                }
            }
            default -> super.handleEntityEvent(id);
        }
    }

    // ------------------------------------------------------------------------------------------------ saving

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (home != null) {
            tag.putDouble("HomeX", home.x);
            tag.putDouble("HomeY", home.y);
            tag.putDouble("HomeZ", home.z);
            tag.putDouble("FloorY", floorY);
        }
        tag.putBoolean("Awake", isAwake());
        tag.putInt("Phase", reachedPhase);
        tag.putInt("SummonTimer", summonTimer);
        ListTag ids = new ListTag();
        for (UUID id : obolisks) {
            ids.add(NbtUtils.createUUID(id));
        }
        tag.put("Obolisks", ids);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.contains("HomeX")) {
            home = new Vec3(tag.getDouble("HomeX"), tag.getDouble("HomeY"), tag.getDouble("HomeZ"));
            floorY = tag.getDouble("FloorY");
        }
        entityData.set(AWAKE, tag.getBoolean("Awake"));
        reachedPhase = Math.max(1, tag.getInt("Phase"));
        entityData.set(PHASE, (byte) reachedPhase);
        if (tag.contains("SummonTimer")) {
            summonTimer = tag.getInt("SummonTimer");
        }
        obolisks.clear();
        for (Tag id : tag.getList("Obolisks", Tag.TAG_INT_ARRAY)) {
            obolisks.add(NbtUtils.loadUUID(id));
        }
        bossEvent.setName(getDisplayName());
    }

    /** The Monolith's hand entity type (so the tests and the harness don't need the registry). */
    public static EntityType<MonolithHand> handType() {
        return EndEntities.MONOLITH_HAND;
    }
}
