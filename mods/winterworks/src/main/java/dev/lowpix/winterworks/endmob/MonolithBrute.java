package dev.lowpix.winterworks.endmob;

import dev.lowpix.winterworks.registry.EndEntities;
import dev.lowpix.winterworks.registry.EndParticles;
import dev.lowpix.winterworks.registry.EndSounds;
import java.util.EnumSet;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.game.ClientboundSetEntityMotionPacket;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.AnimationState;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.RelativeMovement;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The Monolith Brute (docs/END_UPDATE.md section 18): the first Monolith restored as a mini-boss, about 2 x 4 blocks:
 * a hovering obsidian slab with three gem eyes under heavy lids, a crown of spires, a ring of floating debris that
 * whirls faster while it fights, and two great floating stone gauntlets. 240 health, armour 16, a purple boss bar
 * while it fights.
 *
 * <p>Its fight alternates guard and punish. In its <b>guard</b> its gauntlets lock together before it as a shield
 * wall: it glides forward,
 * turning slowly (circle it), and every hit and projectile from the front (within 70 degrees of where it faces) is
 * blocked (arrows bounce off; melee attackers are pushed back). Hits from the sides or the back get through. The guard
 * breaks like a vanilla shield: an axe blow (or any blow of 10 or more) staggers it for 1.2 s, open and taking half
 * again as much damage, and it can't raise its guard for 5 s. Its guard also drops on its own after 4 s, or when it has
 * blocked two blows and you are in reach (the wall rams forward: a bash). Then it <b>punishes</b>, each blow after a
 * heavy wind-up: a punch (12), a bash of the locked gauntlets (9 and a hard shove), a slam of both fists that sends a
 * shockwave over the floor (14, radius 4, knocks you up), or a grab (from close in front): it crushes you in its fist
 * (3 every half second) and throws you away (6).
 *
 * <p>It runs on violet energy (client.endmob.MonolithBruteRenderer draws it): a core pulsing in its chest, veins to its
 * flanks, arcs of energy from them to the floating gauntlets, an energy barrier between the gauntlets in its guard
 * (it flickers when struck and shatters when an axe breaks the guard), the core and veins surging on every wind-up,
 * sputtering and leaking arcs when it is hurt, overloading in a flare when it dies. Each slam cracks the floor with a
 * glowing decal under a flash and a shockwave ring. Particles (client, only where a player sees it): wisps trailing the
 * gauntlets, sparks off the debris ring while it fights, arcs leaking when it is hurt, the barrier's shards.
 *
 * <p>It guards the Monolith's tower and the Obsidian Ruins, is rare in the Dead End, and joins the Monolith's fight in
 * its second phase. Drops 2-3 Monolith Plates and sometimes a Monolith Eye (loot table); 120 XP. (The Monolith Crest,
 * the Bulwark's template, drops only from the Monolith: docs/END_UPDATE.md section 19.)
 */
public class MonolithBrute extends Monster {
    public enum Act { IDLE, GUARD, PUNCH, BASH, SLAM, GRAB, HOLD, THROW, STAGGER }

    private static final EntityDataAccessor<Byte> ACT = SynchedEntityData.defineId(MonolithBrute.class, EntityDataSerializers.BYTE);
    /** Fighting: its debris ring whirls faster. */
    private static final EntityDataAccessor<Boolean> ANGRY = SynchedEntityData.defineId(MonolithBrute.class, EntityDataSerializers.BOOLEAN);
    public static final float MAX_HEALTH = 240f, PUNCH_DAMAGE = 12f, BASH_DAMAGE = 9f, SLAM_DAMAGE = 14f, CRUSH_DAMAGE = 3f,
            THROW_DAMAGE = 6f, HEAVY_HIT = 10f, STAGGER_TAKES = 1.5f, GUARD_TURN = 4f;
    public static final double PUNCH_RANGE = 4.0, SLAM_RADIUS = 4.0, GRAB_RANGE = 3.4, GUARD_RANGE = 16, GUARD_COS = 0.34,
            BOSS_BAR_RANGE = 32;
    // (in step with the clips of examples/src/monolith_brute.py)
    public static final int GUARD_TICKS = 80, OPEN_TICKS = 40, STAGGER_TICKS = 24, BROKEN_TICKS = 100, PUNCH_TICKS = 16, PUNCH_HIT = 8,
            BASH_TICKS = 18, BASH_HIT = 9, SLAM_TICKS = 24, SLAM_HIT = 15, GRAB_TICKS = 12, GRAB_CATCH = 8, HOLD_TICKS = 30,
            THROW_TICKS = 16, THROW_RELEASE = 8, DEATH_TICKS = 50, XP = 120;
    public static final byte EVENT_BLOCK = 90, EVENT_BREAK = 91, EVENT_SLAM = 92;

    // ---- client animation (clips in assets/winterworks/lowpix/monolith_brute.anim.json)
    public final AnimationState actState = new AnimationState();
    public final AnimationState blockState = new AnimationState();
    /** Client: the act whose clip actState plays, and the tick it started. */
    public Act shownAct = Act.IDLE;
    public int actStart;
    /** Client: where its gauntlets were last drawn (world; the renderer sets them) and when, for their wisps. */
    public final Vec3[] handAt = new Vec3[2];
    public int handAtTick = -100;
    /** Client: its last guard blow, broken guard and slam (ticks), and where the slam landed. */
    public int blockTick = -100, breakTick = -100, slamTick = -100;
    public Vec3 slamAt = Vec3.ZERO;

    private int actTicks, guardCooldown = 10, attackCooldown, grabCooldown = 60, blocked, punches, guardHold;
    private final ServerBossEvent bossEvent = (ServerBossEvent) new ServerBossEvent(getDisplayName(), BossEvent.BossBarColor.PURPLE,
            BossEvent.BossBarOverlay.NOTCHED_10).setDarkenScreen(false);
    @Nullable
    private LivingEntity victim;
    /** Tests: blocked blows, broken guards, landed punches, slams, throws. */
    private int blocks, breaks, hits, slams, throwsDone;

    public MonolithBrute(EntityType<? extends Monster> type, Level level) {
        super(type, level);
        this.xpReward = XP;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, MAX_HEALTH).add(Attributes.ARMOR, 16.0)
                .add(Attributes.ARMOR_TOUGHNESS, 6.0).add(Attributes.MOVEMENT_SPEED, 0.22).add(Attributes.ATTACK_DAMAGE, PUNCH_DAMAGE)
                .add(Attributes.FOLLOW_RANGE, 32.0).add(Attributes.KNOCKBACK_RESISTANCE, 0.95).add(Attributes.STEP_HEIGHT, 1.5);
    }

    // ------------------------------------------------------------------------------------------------ the API

    /** Spawns a Brute standing guard at `pos` (structures; persistent). */
    @Nullable
    public static MonolithBrute spawnGuard(ServerLevel level, BlockPos pos) {
        MonolithBrute b = create(level, pos, MobSpawnType.STRUCTURE);
        if (b != null) {
            b.setPersistenceRequired();
            level.addFreshEntityWithPassengers(b);
        }
        return b;
    }

    /** Spawns a Brute hunting `target` (may be null): the Monolith calls one in its second phase. */
    @Nullable
    public static MonolithBrute spawnAwake(ServerLevel level, BlockPos pos, @Nullable LivingEntity target) {
        MonolithBrute b = create(level, pos, MobSpawnType.MOB_SUMMONED);
        if (b != null) {
            b.setPersistenceRequired();
            if (target != null) {
                b.setTarget(target);
            }
            level.addFreshEntityWithPassengers(b);
        }
        return b;
    }

    @Nullable
    private static MonolithBrute create(ServerLevel level, BlockPos pos, MobSpawnType reason) {
        MonolithBrute b = EndEntities.MONOLITH_BRUTE.create(level);
        if (b == null) {
            return null;
        }
        b.moveTo(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5, level.random.nextFloat() * 360f, 0f);
        b.setYHeadRot(b.getYRot());
        b.yBodyRot = b.getYRot();
        b.finalizeSpawn(level, level.getCurrentDifficultyAt(pos), reason, null);
        return b;
    }

    // ------------------------------------------------------------------------------------------------ acts

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(ACT, (byte) Act.IDLE.ordinal());
        builder.define(ANGRY, false);
    }

    public Act act() {
        return Act.values()[Mth.clamp(entityData.get(ACT), 0, Act.values().length - 1)];
    }

    public boolean angry() {
        return entityData.get(ANGRY);
    }

    public boolean guarding() {
        return act() == Act.GUARD;
    }

    public int actTicks() {
        return actTicks;
    }

    public int blocks() {
        return blocks;
    }

    public int breaks() {
        return breaks;
    }

    public int hits() {
        return hits;
    }

    public int slams() {
        return slams;
    }

    public int throwsDone() {
        return throwsDone;
    }

    @Nullable
    public LivingEntity victim() {
        return victim;
    }

    /** Its boss bar (shown to players near it while it fights). */
    public ServerBossEvent bossBar() {
        return bossEvent;
    }

    void setAct(Act a) {
        entityData.set(ACT, (byte) a.ordinal());
        actTicks = 0;
        if (a != Act.GUARD) {
            blocked = 0;
        }
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (ACT.equals(key) && level().isClientSide) {
            Act a = act();
            if (a != shownAct) {
                shownAct = a;
                actStart = tickCount;
                actState.start(tickCount);
            }
        }
    }

    /** Tests and the screenshot harness: raise the guard now (for `ticks`, then it drops as usual). */
    public void raiseGuard() {
        if (act() != Act.GUARD) {
            setAct(Act.GUARD);
            playSound(EndSounds.BRUTE_GUARD, 1.4f, 0.9f + random.nextFloat() * 0.2f);
        }
    }

    /** Tests and the harness: raise the guard and hold it (no dropping it on its own) for `ticks`. */
    public void holdGuard(int ticks) {
        raiseGuard();
        guardHold = ticks;
    }

    /** Tests and the harness: it can't raise its guard or attack on its own for `ticks`. */
    public void holdActions(int ticks) {
        guardCooldown = ticks;
        attackCooldown = ticks;
    }

    private void lowerGuard() {
        guardCooldown = OPEN_TICKS;
        setAct(Act.IDLE);
    }

    /** An axe (or a heavy blow) knocks its guard open: it staggers, and can't guard again for 5 s. */
    public void breakGuard() {
        if (act() != Act.GUARD) {
            return;
        }
        guardHold = 0;
        breaks++;
        setAct(Act.STAGGER);
        guardCooldown = BROKEN_TICKS;
        attackCooldown = Math.max(attackCooldown, STAGGER_TICKS);
        getNavigation().stop();
        level().broadcastEntityEvent(this, EVENT_BREAK);
        playSound(EndSounds.BRUTE_BREAK, 1.6f, 0.8f + random.nextFloat() * 0.2f);
    }

    /** It turns and starts a punish: a punch, a slam or a grab. */
    public void punish(LivingEntity t) {
        double d = reach(t);
        int roll = random.nextInt(100);
        if (grabCooldown <= 0 && d <= GRAB_RANGE && frontal(t.position()) && roll < 20) {
            startGrab();
        } else if (roll < 50) {
            startSlam();
        } else if (roll < 70 && frontal(t.position())) {
            startBash();
        } else {
            startPunch();
        }
    }

    public void startPunch() {
        getNavigation().stop();
        setAct(Act.PUNCH);
        punches++;
    }

    /** Its locked gauntlets ram forward. */
    public void startBash() {
        getNavigation().stop();
        setAct(Act.BASH);
    }

    public void startSlam() {
        getNavigation().stop();
        setAct(Act.SLAM);
    }

    public void startGrab() {
        getNavigation().stop();
        setAct(Act.GRAB);
        grabCooldown = 160;
    }

    /** How far `t` is from it, between their boxes' edges (blocks). */
    public double reach(Entity t) {
        return Math.max(0, Math.sqrt(t.distanceToSqr(this)) - getBbWidth() / 2 - t.getBbWidth() / 2);
    }

    /** Is a point in front of it (within 70 degrees of where it faces, seen from above)? */
    public boolean frontal(Vec3 at) {
        Vec3 look = Vec3.directionFromRotation(0, getYRot());
        Vec3 to = new Vec3(at.x - getX(), 0, at.z - getZ());
        if (to.lengthSqr() < 1.0E-4) {
            return true;
        }
        return to.normalize().dot(look) >= GUARD_COS;
    }

    private void face(LivingEntity t, float maxTurn) {
        float want = (float) (Mth.atan2(t.getZ() - getZ(), t.getX() - getX()) * Mth.RAD_TO_DEG) - 90f;
        float yaw = Mth.approachDegrees(getYRot(), want, maxTurn);
        setYRot(yaw);
        yBodyRot = yHeadRot = yaw;
    }

    // ------------------------------------------------------------------------------------------------ ticking

    @Override
    public void tick() {
        super.tick();
        if (level().isClientSide) {
            clientTick();
            return;
        }
        actTicks++;
        if (guardCooldown > 0) {
            guardCooldown--;
        }
        if (attackCooldown > 0) {
            attackCooldown--;
        }
        if (grabCooldown > 0) {
            grabCooldown--;
        }
        LivingEntity t = getTarget();
        boolean has = t != null && t.isAlive() && !t.isSpectator() && t.canBeSeenAsEnemy();
        tickBossBar(has);
        if (angry() != has) {
            entityData.set(ANGRY, has);
        }
        switch (act()) {
            case IDLE -> {
                if (!has) {
                    return;
                }
                double d = reach(t);
                if (d <= PUNCH_RANGE && attackCooldown <= 0 && hasLineOfSight(t)) {
                    face(t, 60f);
                    punish(t);
                } else if (guardCooldown <= 0 && d < GUARD_RANGE && hasLineOfSight(t)) {
                    raiseGuard();
                }
            }
            case GUARD -> {
                getNavigation().stop();
                if (has) {
                    face(t, GUARD_TURN);   // it turns slowly behind its guard: circle it
                    if (reach(t) > 1.5) {
                        Vec3 ahead = position().add(Vec3.directionFromRotation(0, getYRot()).scale(2.0));
                        getMoveControl().setWantedPosition(ahead.x, ahead.y, ahead.z, 0.55);
                    }
                }
                if (guardHold > 0) {
                    guardHold--;
                } else if (!has || actTicks >= GUARD_TICKS) {
                    lowerGuard();
                    if (has && reach(t) <= PUNCH_RANGE) {
                        punish(t);
                    }
                } else if (blocked >= 2 && reach(t) <= PUNCH_RANGE) {   // the riposte: a shield bash
                    lowerGuard();
                    face(t, 60f);
                    startBash();
                }
            }
            case PUNCH -> {
                if (has && actTicks < PUNCH_HIT - 2) {
                    face(t, 12f);
                }
                if (actTicks == PUNCH_HIT) {
                    punchHit(t, PUNCH_DAMAGE, 1.3);
                }
                if (actTicks >= PUNCH_TICKS) {
                    if (has && punches % 2 == 1 && reach(t) <= PUNCH_RANGE && frontal(t.position())) {
                        startBash();   // the one-two: fist, then shield
                    } else {
                        attackCooldown = 20;
                        setAct(Act.IDLE);
                    }
                }
            }
            case BASH -> {
                if (has && actTicks < BASH_HIT - 2) {
                    face(t, 12f);
                }
                if (actTicks == BASH_HIT) {
                    punchHit(t, BASH_DAMAGE, 2.4);
                }
                if (actTicks >= BASH_TICKS) {
                    attackCooldown = 20;
                    setAct(Act.IDLE);
                }
            }
            case SLAM -> {
                if (has && actTicks < SLAM_HIT - 4) {
                    face(t, 15f);
                }
                if (actTicks == SLAM_HIT) {
                    slamHit();
                }
                if (actTicks >= SLAM_TICKS) {
                    attackCooldown = 25;
                    setAct(Act.IDLE);
                }
            }
            case GRAB -> {
                if (actTicks == GRAB_CATCH) {
                    if (has && reach(t) <= GRAB_RANGE + 0.4 && frontal(t.position())) {
                        victim = t;
                        playSound(EndSounds.BRUTE_GRAB, 1.5f, 1.0f);
                        setAct(Act.HOLD);
                        return;
                    }
                }
                if (actTicks >= GRAB_TICKS) {
                    attackCooldown = 15;
                    setAct(Act.IDLE);
                }
            }
            case HOLD -> {
                if (victim == null || !victim.isAlive()) {
                    victim = null;
                    setAct(Act.IDLE);
                    return;
                }
                hold(victim);
                if (actTicks % 10 == 0) {
                    victim.invulnerableTime = 0;
                    victim.hurt(damageSources().mobAttack(this), CRUSH_DAMAGE);
                }
                if (actTicks >= HOLD_TICKS) {
                    setAct(Act.THROW);
                }
            }
            case THROW -> {
                if (victim != null && actTicks < THROW_RELEASE) {
                    hold(victim);
                }
                if (actTicks == THROW_RELEASE) {
                    hurl();
                }
                if (actTicks >= THROW_TICKS) {
                    attackCooldown = 30;
                    setAct(Act.IDLE);
                }
            }
            case STAGGER -> {
                getNavigation().stop();
                if (actTicks >= STAGGER_TICKS) {
                    setAct(Act.IDLE);
                }
            }
        }
    }

    /** Busy with something (anything but idle): no wandering, no pathing. */
    public boolean busy() {
        return act() != Act.IDLE;
    }

    private void punchHit(@Nullable LivingEntity t, float damage, double shove) {
        playSound(act() == Act.BASH ? EndSounds.BRUTE_BLOCK : EndSounds.BRUTE_PUNCH, 1.6f, 0.8f + random.nextFloat() * 0.2f);
        if (t == null || !t.isAlive() || reach(t) > PUNCH_RANGE + 0.5 || !frontal(t.position())) {
            return;
        }
        if (t.hurt(damageSources().mobAttack(this), damage)) {
            hits++;
            Vec3 push = new Vec3(t.getX() - getX(), 0, t.getZ() - getZ());
            push = push.lengthSqr() < 1.0E-4 ? Vec3.directionFromRotation(0, getYRot()) : push.normalize();
            t.knockback(shove, -push.x, -push.z);
            t.hurtMarked = true;
        }
    }

    /** Where its fists land: in front of it. */
    public Vec3 slamPoint() {
        return position().add(Vec3.directionFromRotation(0, getYRot()).scale(1.25));
    }

    private void slamHit() {
        if (!(level() instanceof ServerLevel sl)) {
            return;
        }
        slams++;
        Vec3 at = slamPoint();
        playSound(EndSounds.BRUTE_SLAM, 2.2f, 0.85f + random.nextFloat() * 0.15f);
        level().broadcastEntityEvent(this, EVENT_SLAM);
        BlockState floor = getBlockStateOn();
        sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, floor.isAir() ? Blocks.OBSIDIAN.defaultBlockState() : floor),
                at.x, at.y + 0.2, at.z, 50, 1.4, 0.1, 1.4, 0.2);
        sl.sendParticles(ParticleTypes.EXPLOSION, at.x, at.y + 0.3, at.z, 1, 0, 0, 0, 0);
        sl.sendParticles(EndParticles.OBSIDIAN_CRACK, at.x, at.y + 0.15, at.z, 16, 1.2, 0.05, 1.2, 0.05);
        for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(SLAM_RADIUS + 1.5, 1.5, SLAM_RADIUS + 1.5),
                e -> e != this && e.isAlive() && !(e instanceof MonolithBrute) && !(e instanceof Obolisk)
                        && !(e instanceof Player p && (p.isSpectator() || p.getAbilities().invulnerable)))) {
            double dx = e.getX() - at.x, dz = e.getZ() - at.z;
            double d = Math.sqrt(dx * dx + dz * dz);
            if (d > SLAM_RADIUS || e.getY() > at.y + 1.6 || e.getY() < at.y - 1.5) {
                continue;
            }
            if (e.hurt(damageSources().mobAttack(this), SLAM_DAMAGE)) {
                Vec3 away = d < 1.0E-3 ? Vec3.directionFromRotation(0, getYRot()) : new Vec3(dx / d, 0, dz / d);
                double k = Math.max(0.0, 1.0 - e.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE));
                e.setDeltaMovement(e.getDeltaMovement().add(away.x * 0.8 * k, 0.65 * Math.max(0.4, k), away.z * 0.8 * k));
                e.hurtMarked = true;
            }
        }
    }

    /** Its right fist, where it holds a catch: up before its eyes, a little to its right. */
    public Vec3 fist() {
        Vec3 f = Vec3.directionFromRotation(0, getYRot());
        Vec3 right = new Vec3(-f.z, 0, f.x);
        return position().add(f.scale(1.2)).add(right.scale(0.6)).add(0, 2.9, 0);
    }

    private void hold(LivingEntity v) {
        Vec3 at = fist().add(0, -v.getBbHeight() * 0.5, 0);
        v.resetFallDistance();
        v.setDeltaMovement(Vec3.ZERO);
        if (v instanceof ServerPlayer sp) {
            sp.connection.teleport(at.x, at.y, at.z, 0f, 0f, EnumSet.of(RelativeMovement.X_ROT, RelativeMovement.Y_ROT));
        } else {
            v.teleportTo(at.x, at.y, at.z);
        }
    }

    private void hurl() {
        LivingEntity v = victim;
        victim = null;
        if (v == null || !v.isAlive()) {
            return;
        }
        throwsDone++;
        Vec3 f = Vec3.directionFromRotation(0, getYRot());
        v.invulnerableTime = 0;
        v.hurt(damageSources().mobAttack(this), THROW_DAMAGE);
        v.setDeltaMovement(f.x * 2.0, 0.85, f.z * 2.0);
        v.hurtMarked = true;
        v.hasImpulse = true;
        if (v instanceof ServerPlayer sp) {
            sp.connection.send(new ClientboundSetEntityMotionPacket(sp));
        }
        playSound(EndSounds.BRUTE_THROW, 1.6f, 0.9f);
    }

    // ------------------------------------------------------------------------------------------------ the guard

    /** Blocked by its guard: guarding, from the front, not a piercing arrow, not a blow nothing blocks. */
    @Override
    public boolean isDamageSourceBlocked(DamageSource src) {
        if (act() != Act.GUARD || src.is(DamageTypeTags.BYPASSES_SHIELD) || src.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            return false;
        }
        if (src.getDirectEntity() instanceof AbstractArrow arrow && arrow.getPierceLevel() > 0) {
            return false;
        }
        Vec3 from = src.getSourcePosition();
        return from != null && frontal(from);
    }

    /** A melee blow on the guard: the attacker is pushed back; an axe knocks the guard open (vanilla's shield rule). */
    @Override
    protected void blockUsingShield(LivingEntity attacker) {
        super.blockUsingShield(attacker);
        if (attacker.canDisableShield()) {
            breakGuard();
        }
    }

    @Override
    public boolean hurt(DamageSource src, float amount) {
        if (level().isClientSide || isInvulnerableTo(src)) {
            return super.hurt(src, amount);
        }
        boolean block = isDamageSourceBlocked(src);
        if (act() == Act.STAGGER) {
            amount *= STAGGER_TAKES;
        }
        boolean hurt = super.hurt(src, amount);
        if (block && act() == Act.GUARD) {
            blocks++;
            blocked++;
            level().broadcastEntityEvent(this, EVENT_BLOCK);
            playSound(EndSounds.BRUTE_BLOCK, 1.4f, 0.8f + random.nextFloat() * 0.3f);
            if (amount >= HEAVY_HIT) {
                breakGuard();
            }
        }
        if (!block && src.getEntity() instanceof LivingEntity le && getTarget() == null && !isDeadOrDying()) {
            setTarget(le);
        }
        return hurt;
    }

    @Override
    public void die(DamageSource source) {
        victim = null;
        bossEvent.setProgress(0f);
        super.die(source);
    }

    // ------------------------------------------------------------------------------------------------ the boss bar

    private void tickBossBar(boolean fighting) {
        bossEvent.setProgress(getHealth() / getMaxHealth());
        if (tickCount % 10 != 0 || !(level() instanceof ServerLevel sl)) {
            return;
        }
        for (ServerPlayer p : sl.players()) {
            boolean show = fighting && isAlive() && p.distanceToSqr(this) < BOSS_BAR_RANGE * BOSS_BAR_RANGE;
            if (show && !bossEvent.getPlayers().contains(p)) {
                bossEvent.addPlayer(p);
            } else if (!show && bossEvent.getPlayers().contains(p)) {
                bossEvent.removePlayer(p);
            }
        }
    }

    @Override
    public void stopSeenByPlayer(ServerPlayer player) {
        super.stopSeenByPlayer(player);
        bossEvent.removePlayer(player);
    }

    @Override
    public void remove(RemovalReason reason) {
        super.remove(reason);
        bossEvent.removeAllPlayers();
    }

    @Override
    public void setCustomName(@Nullable net.minecraft.network.chat.Component name) {
        super.setCustomName(name);
        bossEvent.setName(getDisplayName());
    }

    // ------------------------------------------------------------------------------------------------ client

    private void clientTick() {
        Level l = level();
        if (random.nextInt(4) == 0) {   // its stumps and gems smoulder
            l.addParticle(ParticleTypes.PORTAL, getX() + (random.nextDouble() - 0.5) * 1.6, getY() + 0.6 + random.nextDouble() * 2.6,
                    getZ() + (random.nextDouble() - 0.5) * 1.6, (random.nextDouble() - 0.5) * 0.4, -0.1, (random.nextDouble() - 0.5) * 0.4);
        }
        if (handAtTick < tickCount - 2) {   // not drawn (out of sight): no more
            return;
        }
        for (Vec3 h : handAt) {   // violet wisps trailing off the gauntlets (they hang where the hand was)
            if (h != null && random.nextInt(isDeadOrDying() ? 4 : 2) == 0) {
                l.addParticle(EndParticles.MONOLITH_MOTE, h.x + (random.nextDouble() - 0.5) * 0.5, h.y + (random.nextDouble() - 0.5) * 0.4,
                        h.z + (random.nextDouble() - 0.5) * 0.5, 0, 0.012, 0);
            }
        }
        if (angry() && random.nextInt(3) == 0) {   // the debris ring throws off sparks as it whirls
            double a = random.nextDouble() * Mth.TWO_PI, r = 0.95 + random.nextDouble() * 0.2;
            l.addParticle(EndParticles.GLIDER_SPARK, getX() + Math.cos(a) * r, getY() + 0.8 + random.nextDouble() * 0.5, getZ() + Math.sin(a) * r,
                    -Math.sin(a) * 0.18, 0.04, Math.cos(a) * 0.18);
        }
        if ((hurtTime > 0 || act() == Act.STAGGER) && random.nextInt(2) == 0) {   // hurt, energy leaks out in arcs
            double a = random.nextDouble() * Mth.TWO_PI;
            for (int i = 0; i < 3; i++) {
                l.addParticle(EndParticles.GLIDER_SPARK, getX() + Math.cos(a) * 0.7, getY() + 1.4 + random.nextDouble() * 1.8, getZ() + Math.sin(a) * 0.7,
                        Math.cos(a) * 0.25 + (random.nextDouble() - 0.5) * 0.1, 0.08, Math.sin(a) * 0.25 + (random.nextDouble() - 0.5) * 0.1);
            }
        }
        if (isDeadOrDying() && deathTime < DEATH_TICKS - 8) {   // the core overloads
            Vec3 c = core();
            for (int i = 0; i < 1 + deathTime / 12; i++) {
                l.addParticle(EndParticles.WAND_MOTE, c.x, c.y, c.z, (random.nextDouble() - 0.5) * 0.3, random.nextDouble() * 0.2,
                        (random.nextDouble() - 0.5) * 0.3);
            }
        }
    }

    /** Its energy core, in its chest (world). */
    public Vec3 core() {
        return position().add(Vec3.directionFromRotation(0, yBodyRot).scale(0.45)).add(0, 2.1, 0);
    }

    @Override
    public void handleEntityEvent(byte id) {
        switch (id) {
            case EVENT_BLOCK -> {
                blockState.start(tickCount);
                blockTick = tickCount;
                Vec3 f = Vec3.directionFromRotation(0, getYRot());
                for (int i = 0; i < 10; i++) {
                    level().addParticle(ParticleTypes.CRIT, getX() + f.x * 1.1, getY() + 1.6 + random.nextDouble(), getZ() + f.z * 1.1,
                            f.x * 0.3 + (random.nextDouble() - 0.5) * 0.4, random.nextDouble() * 0.3, f.z * 0.3 + (random.nextDouble() - 0.5) * 0.4);
                }
            }
            case EVENT_BREAK -> {
                breakTick = tickCount;
                Vec3 f = Vec3.directionFromRotation(0, getYRot()), w = position().add(f.scale(1.3)).add(0, 1.9, 0);
                for (int i = 0; i < 40; i++) {   // the energy barrier shatters
                    Vec3 v = new Vec3(random.nextDouble() - 0.5, random.nextDouble() - 0.3, random.nextDouble() - 0.5).scale(0.6).add(f.scale(0.25));
                    l(i % 3 == 0 ? new BlockParticleOption(ParticleTypes.BLOCK, Blocks.PURPLE_STAINED_GLASS.defaultBlockState())
                            : i % 3 == 1 ? EndParticles.WAND_MOTE : EndParticles.GLIDER_SPARK,
                            w.x + (random.nextDouble() - 0.5) * 2.2, w.y + (random.nextDouble() - 0.5) * 2.0, w.z + (random.nextDouble() - 0.5) * 0.6, v);
                }
                for (int i = 0; i < 24; i++) {
                    level().addParticle(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.OBSIDIAN.defaultBlockState()),
                            getX() + (random.nextDouble() - 0.5) * 1.6, getY() + 1 + random.nextDouble() * 2, getZ() + (random.nextDouble() - 0.5) * 1.6,
                            0, 0.1, 0);
                }
                playSound(SoundEvents.SHIELD_BREAK, 1.0f, 0.6f);
            }
            case EVENT_SLAM -> {
                Vec3 at = slamPoint();
                slamTick = tickCount;
                slamAt = at;
                for (int i = 0; i < 24; i++) {   // energy bursting up out of the cracks
                    double a = random.nextDouble() * Mth.TWO_PI, r = random.nextDouble() * 3.0;
                    l(i % 2 == 0 ? EndParticles.WAND_MOTE : EndParticles.GLIDER_SPARK, at.x + Math.cos(a) * r, at.y + 0.1, at.z + Math.sin(a) * r,
                            new Vec3(Math.cos(a) * 0.05, 0.12 + random.nextDouble() * 0.2, Math.sin(a) * 0.05));
                }
                for (int i = 0; i < 36; i++) {
                    double a = i * Mth.TWO_PI / 36;
                    level().addParticle(ParticleTypes.REVERSE_PORTAL, at.x + Math.cos(a) * 0.8, at.y + 0.2, at.z + Math.sin(a) * 0.8,
                            Math.cos(a) * 0.35, 0.05, Math.sin(a) * 0.35);
                }
            }
            default -> super.handleEntityEvent(id);
        }
    }

    private void l(net.minecraft.core.particles.ParticleOptions p, double x, double y, double z, Vec3 v) {
        level().addParticle(p, x, y, z, v.x, v.y, v.z);
    }

    // ------------------------------------------------------------------------------------------------ goals

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(1, new ChaseGoal());
        goalSelector.addGoal(6, new WaterAvoidingRandomStrollGoal(this, 0.6) {
            @Override
            public boolean canUse() {
                return !busy() && super.canUse();
            }
        });
        goalSelector.addGoal(7, new LookAtPlayerGoal(this, Player.class, 10f));
        goalSelector.addGoal(8, new RandomLookAroundGoal(this));
        targetSelector.addGoal(1, new HurtByTargetGoal(this, MonolithBrute.class));
        targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true));
    }

    /** Idle with a target: it glides up to it (the acts do the rest). */
    class ChaseGoal extends Goal {
        private int repath;

        ChaseGoal() {
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            LivingEntity t = getTarget();
            return t != null && t.isAlive();
        }

        @Override
        public boolean requiresUpdateEveryTick() {
            return true;
        }

        @Override
        public void stop() {
            getNavigation().stop();
        }

        @Override
        public void tick() {
            LivingEntity t = getTarget();
            if (t == null || busy()) {
                return;
            }
            getLookControl().setLookAt(t, 30f, 30f);
            if (reach(t) > 1.6 && --repath <= 0) {
                repath = 8;
                getNavigation().moveTo(t, 1.0);
            }
        }
    }

    // ------------------------------------------------------------------------------------------------ save, sounds

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("GuardCooldown", guardCooldown);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        guardCooldown = tag.getInt("GuardCooldown");
        setAct(Act.IDLE);
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return EndSounds.BRUTE_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return EndSounds.BRUTE_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return EndSounds.BRUTE_DEATH;
    }

    @Override
    protected void playStepSound(BlockPos pos, BlockState state) {}   // it hovers

    @Override
    protected float getSoundVolume() {
        return 1.3f;
    }

    @Override
    public boolean causeFallDamage(float distance, float multiplier, DamageSource source) {
        return false;
    }

    @Override
    public int getMaxHeadYRot() {
        return 25;
    }

    @Override
    protected void tickDeath() {
        deathTime++;
        if (deathTime >= DEATH_TICKS && !level().isClientSide() && !isRemoved()) {
            level().broadcastEntityEvent(this, (byte) 60);
            remove(RemovalReason.KILLED);
        }
    }
}
