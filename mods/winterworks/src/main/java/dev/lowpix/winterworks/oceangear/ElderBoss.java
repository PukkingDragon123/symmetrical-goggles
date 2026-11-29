package dev.lowpix.winterworks.oceangear;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.registry.OceanSounds;
import dev.lowpix.winterworks.registry.WWParticles;
import it.unimi.dsi.fastutil.ints.IntArrayList;
import it.unimi.dsi.fastutil.ints.IntList;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.EnumSet;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.game.ClientboundGameEventPacket;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.BossEvent;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffectUtil;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.monster.ElderGuardian;
import net.minecraft.world.entity.monster.Guardian;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Vector3f;

/**
 * The Elder Guardian boss (docs/OCEAN_UPDATE.md section 6), run on every vanilla Elder Guardian from
 * mixin.oceangear.ElderGuardianMixin, which replaces vanilla's laser goal with {@link HoverGoal} and calls {@link #tick}
 * at the end of each server aiStep (and {@link #clientTick} on the client). It looks exactly like vanilla's (vanilla's
 * renderer, model, texture, spikes and eye beam); everything it adds is particles, sounds, the {@code elder_bubble} and
 * {@code elder_shard} projectiles and a few additive shapes drawn from vanilla's eye (client.oceangear.ElderFxLayer).
 * <p>
 * 400 health, armour 12 (toughness 4), a boss bar whose colour shows the phase, a Mining Fatigue IV aura and three phases:
 * <ol>
 * <li>Bubble barrage, stare, tail whip, Riptide Charge, Prismarine Volley.</li>
 * <li>At {@link #PHASE_2} (60%): a roar, {@code SUMMONS[2]} guardians and a Guardian Link; then Abyssal Pulse, Drowning
 *     Mark and Guardian Link join in, every attack gets stronger, it swims 30% faster and rests less.</li>
 * <li>At {@link #PHASE_3} (25%): the frenzy: another roar and more guardians, the Abyss Vortex (a whirlpool that pulls
 *     players in while it chains attacks with no rest), 60% faster.</li>
 * </ol>
 * Every attack is telegraphed with a sound and particles first. It can't be cheesed from outside: when no player has
 * been in its arena for {@link #ARENA_GRACE} ticks it regenerates, and back at full health the fight starts over. With
 * NoAI it picks no targets, doesn't move, has no aura and doesn't regenerate, but attacks started with {@link #start}
 * still play out and its phases still turn (tests and screenshots).
 */
public final class ElderBoss {
    // ------------------------------------------------------------------------------------------- the numbers
    public static final byte IDLE = 0, BUBBLE = 1, STARE = 2, TAIL_WHIP = 3, ROAR = 4, CHARGE = 5, VOLLEY = 6, PULSE = 7, MARK = 8,
            LINK = 9, VORTEX = 10;
    /** Synced effect flags: the vortex is turning; the Drowning Mark's air column stands. */
    public static final byte FX_VORTEX = 1, FX_COLUMN = 2;
    public static final float MAX_HEALTH = 400f, ARMOR = 12f, ARMOR_TOUGHNESS = 4f, KNOCKBACK_RESISTANCE = 0.8f;
    /** Health fractions where phase 2 and phase 3 begin. */
    public static final float PHASE_2 = 0.6f, PHASE_3 = 0.25f;
    // Arrays below are indexed by phase (1..3); index 0 is unused.
    public static final double[] PHASE_SPEED = {0, 0, 0.3, 0.6};
    public static final int[] SUMMONS = {0, 0, 4, 3};
    /** The rest after an attack (min + random spread); phase 3 chains {@link #CHAIN} attacks {@link #CHAIN_GAP} apart. */
    public static final int[] REST = {0, 20, 12, 10}, REST_SPREAD = {0, 14, 10, 8};
    public static final int CHAIN = 3, CHAIN_GAP = 3, FIRST_COOLDOWN = 30;
    // bubble barrage: shots (attack ticks), a fan per shot
    public static final int BUBBLE_TICKS = 20;
    public static final int[] BUBBLE_SHOTS = {9, 12, 15}, BUBBLE_SHOTS_RAGE = {7, 10, 13, 16};
    public static final int[] BUBBLE_FAN = {0, 3, 5, 5};
    public static final double[] BUBBLE_SPEED = {0, 0.5, 0.6, 0.62};
    // stare: vanilla's charging beam as the telegraph, then the burning beam
    public static final int[] STARE_TELEGRAPH = {0, 40, 32, 26}, STARE_PULSE = {0, 10, 10, 8};
    public static final float[] STARE_DAMAGE = {0, 4f, 5f, 5f}, STARE_TURN = {0, 3f, 4f, 5f};
    public static final int STARE_BEAM = 50;
    // tail whip: a wind-up, then a spinning sweep
    public static final int[] WHIP_FROM = {0, 8, 8, 6};
    public static final int WHIP_SWEEP = 8;
    public static final float[] WHIP_DAMAGE = {0, 12f, 14f, 14f};
    public static final double[] WHIP_RADIUS = {0, 5.0, 6.0, 6.0};
    public static final double WHIP_KNOCK = 2.2;
    // the roar (phase changes)
    public static final int ROAR_TICKS = 34, ROAR_SUMMON = 16;
    // Riptide Charge: lines up, rushes, rams, leaves a dragging wake; a wall stuns it
    public static final int[] CHARGE_WINDUP = {0, 20, 16, 12};
    public static final double[] CHARGE_SPEED = {0, 1.0, 1.2, 1.3};
    public static final float[] RAM_DAMAGE = {0, 14f, 16f, 16f};
    public static final int CHARGE_RUSH = 22, WAKE_TICKS = 60, DAZE_TICKS = 30;
    public static final double RAM_KNOCK = 2.5, WAKE_RADIUS = 2.6, WAKE_PULL = 0.07;
    // Prismarine Volley: a fan of spinning shards (ElderShard) that stick and burst
    public static final int[] VOLLEY_WINDUP = {0, 18, 18, 12}, VOLLEY_SHARDS = {0, 7, 9, 9};
    public static final int VOLLEY_SECOND = 8;
    public static final float VOLLEY_SPREAD = 70f;
    public static final double SHARD_SPEED = 0.9;
    // Abyssal Pulse: an expanding pressure ring at the target's height (jump or swim over it)
    public static final int[] PULSE_WINDUP = {0, 24, 24, 18};
    public static final double[] PULSE_SPEED = {0, 0.55, 0.55, 0.65};
    public static final float[] PULSE_DAMAGE = {0, 5f, 5f, 6f};
    public static final double PULSE_R0 = 2.0, PULSE_RADIUS = 18, PULSE_HALF = 0.55, PULSE_SHOVE = 1.5;
    public static final int PULSE_DARKNESS = 140;
    // Drowning Mark: drains one player's air until they hide for a while or reach the air column it raises
    public static final int MARK_CAST = 16, MARK_DRAIN = 6, MARK_HURT_EVERY = 15, MARK_HIDE = 40, MARK_MAX = 300;
    public static final float MARK_DAMAGE = 2f;
    public static final double COLUMN_RADIUS = 1.4, COLUMN_HEIGHT = 7;
    // Guardian Link: its guardians charge their beams twice as fast and hit harder; it takes half damage while they live
    public static final int LINK_CAST = 24, LINK_MAX = 6, LINK_ATTACK_TICKS = 40;
    public static final double LINK_RADIUS = 20, LINK_DAMAGE = 4;
    public static final float LINK_WARD = 0.5f;
    // Abyss Vortex: a whirlpool that pulls players in while it chains attacks
    public static final int VORTEX_CAST = 20, VORTEX_TICKS = 160, VORTEX_COOLDOWN = 300;
    public static final double VORTEX_RADIUS = 16, VORTEX_PULL = 0.03, VORTEX_PULL_CORE = 0.03, VORTEX_SWIRL = 0.025;
    // the Mining Fatigue aura and the arena
    public static final int AURA_AMPLIFIER = 3, AURA_DURATION = 6000, AURA_CHECK = 40, AURA_REFRESH = 1200;
    public static final double AURA_RADIUS = 50;
    public static final int ARENA_GRACE = 300;
    public static final double ARENA_RADIUS = 20, ARENA_HEIGHT = 12;
    public static final float REGEN = 2f;
    public static final double STARE_RANGE = 32, BEAM_RADIUS = 0.35, AGGRO_RANGE = 24, LEASH = 40;

    /**
     * Vanilla's elder guardian model (client.model.GuardianModel at {@link ElderGuardian#ELDER_SIZE_SCALE}): the body
     * turns with the head about a pivot {@link #PIVOT_UP} blocks over the feet and hangs 16 model px under it. The eye is
     * on the front face (8.25 px forward) at the body's centre; the "mouth" is the lower front face under the eye.
     */
    public static final double PX = ElderGuardian.ELDER_SIZE_SCALE / 16.0, PIVOT_UP = 1.501 * ElderGuardian.ELDER_SIZE_SCALE,
            EYE_DOWN = 16, EYE_FWD = 8.6, MOUTH_DOWN = 19.5, MOUTH_FWD = 8.6;
    public static final ResourceKey<DamageType> STARE_DAMAGE_TYPE = ResourceKey.create(Registries.DAMAGE_TYPE, Winterworks.id("elder_stare"));
    public static final ResourceKey<DamageType> PRESSURE_DAMAGE_TYPE = ResourceKey.create(Registries.DAMAGE_TYPE, Winterworks.id("elder_pressure"));
    private static final ResourceLocation SPEED_ID = Winterworks.id("elder_phase_speed");
    public static final ResourceLocation LINK_ID = Winterworks.id("elder_link");

    private ElderBoss() {}

    /** Implemented by the mixin on ElderGuardian: the boss's state and its synced fields. */
    public interface Holder {
        State ww$boss();

        /** The synced attack, its low byte the attack and the rest a counter (so the same attack twice restarts it). */
        int ww$attackRaw();

        void ww$setAttackRaw(int raw);

        Vector3f ww$aim();

        void ww$setAim(Vector3f aim);

        byte ww$phase();

        void ww$setPhase(byte phase);

        byte ww$fx();

        void ww$setFx(byte fx);

        Vector3f ww$column();

        void ww$setColumn(Vector3f column);
    }

    /** Implemented by the mixin on Guardian (every guardian, the elder included): links and vanilla's beam and spikes. */
    public interface Linked {
        /** The id of the elder this guardian is linked to (0: none). Synced. */
        int ww$link();

        void ww$setLink(int elderId);

        /** Vanilla's laser target (Guardian.setActiveAttackTarget; 0 clears it). */
        void ww$beamAt(int entityId);

        /** Vanilla's moving flag (Guardian.setMoving): spikes in, tail beating, a bubble trail. */
        void ww$setMoving(boolean moving);
    }

    /** Per boss. {@code home} and the phase (synced) are saved; the rest is what it is doing right now. */
    public static final class State {
        /** Attributes checked since it was loaded (old elders grow into the boss). */
        public boolean upgraded;
        public int attackTicks, cooldown = FIRST_COOLDOWN, chain, dazed;
        @Nullable
        public LivingEntity target;
        @Nullable
        ServerBossEvent bar;
        @Nullable
        Vec3 aim;
        byte last;
        final ArrayDeque<Byte> queue = new ArrayDeque<>();
        final Set<Integer> hit = new HashSet<>();
        int orbitTimer, retarget;
        float orbit;
        boolean cleaned;
        // the charge and its wake
        @Nullable
        Vec3 chargeDir;
        final List<Vec3> wake = new ArrayList<>();
        int wakeTicks;
        // the pulse
        double ringY;
        @Nullable
        Vec3 ringCentre;
        // the mark
        @Nullable
        public LivingEntity marked;
        public int markTicks, markHidden;
        @Nullable
        public Vec3 column;
        // the vortex
        public int vortexTicks, vortexCooldown;
        // its linked guardians (entity ids)
        public final IntList linked = new IntArrayList();
        final IntList linking = new IntArrayList();
        // the arena
        @Nullable
        public BlockPos home;
        /** Ticks since a player was last in its arena. */
        public int alone;
        /** Tests and dev hooks. */
        public int bubblesFired, beamHits, shardsFired, rammed, pulsed, attacksStarted;
        // client: when the synced attack began, the whip's spin, the charge's wake
        public int clientStart;
        public byte clientAttack;
        float spinBase;
        final List<Vec3> clientWake = new ArrayList<>();
        int clientWakeUntil;
        @Nullable
        Vec3 clientWakeDir;

        @Nullable
        public ServerBossEvent bar() {
            return bar;
        }
    }

    public static State state(ElderGuardian eg) {
        return ((Holder) eg).ww$boss();
    }

    public static byte attack(ElderGuardian eg) {
        return (byte) (((Holder) eg).ww$attackRaw() & 0xFF);
    }

    public static int phase(ElderGuardian eg) {
        return Mth.clamp(((Holder) eg).ww$phase(), 1, 3);
    }

    public static byte fx(ElderGuardian eg) {
        return ((Holder) eg).ww$fx();
    }

    /** Phase 2 or later (the old "enraged"). */
    public static boolean enraged(ElderGuardian eg) {
        return phase(eg) >= 2;
    }

    /** The synced aim (world): the beam's aim, the charge's lane, the pulse ring's centre and height. */
    public static Vec3 aim(ElderGuardian eg) {
        Vector3f v = ((Holder) eg).ww$aim();
        return new Vec3(v.x, v.y, v.z);
    }

    /** The Drowning Mark's air column (its foot), synced while it stands. */
    public static Vec3 column(ElderGuardian eg) {
        Vector3f v = ((Holder) eg).ww$column();
        return new Vec3(v.x, v.y, v.z);
    }

    /** Client: ticks (with the partial tick) since the synced attack began. */
    public static float clientAge(ElderGuardian eg, float partial) {
        return eg.tickCount - state(eg).clientStart + partial;
    }

    // ------------------------------------------------------------------------------------------- locators

    /** A point on vanilla's elder guardian model (model px under the head pivot, px forward), turned with its head. */
    public static Vec3 modelPoint(LivingEntity e, double down, double forward, float partial) {
        float yaw = Mth.rotLerp(partial, e.yHeadRotO, e.yHeadRot) * Mth.DEG_TO_RAD;
        float pitch = Mth.lerp(partial, e.xRotO, e.getXRot()) * Mth.DEG_TO_RAD;
        double cp = Mth.cos(pitch), sp = Mth.sin(pitch);
        double up = PIVOT_UP - (down * cp + forward * sp) * PX, fwd = (forward * cp - down * sp) * PX;
        Vec3 p = e.getPosition(partial);
        return new Vec3(p.x - Mth.sin(yaw) * fwd, p.y + up, p.z + Mth.cos(yaw) * fwd);
    }

    /** Vanilla's eye, just in front of the face: the stare, the volley and the charge's lane start here. */
    public static Vec3 eye(LivingEntity e, float partial) {
        return modelPoint(e, EYE_DOWN, EYE_FWD, partial);
    }

    /** The lower front face, under the eye: bubbles come from here. */
    public static Vec3 mouth(LivingEntity e) {
        return modelPoint(e, MOUTH_DOWN, MOUTH_FWD, 1f);
    }

    /** Backwards compatible name for the eye (the stare's origin). */
    public static Vec3 laser(LivingEntity e) {
        return eye(e, 1f);
    }

    /** The middle of its body (the vortex, the pulse and the roar centre here). */
    public static Vec3 centre(LivingEntity e) {
        return modelPoint(e, EYE_DOWN, 0, 1f);
    }

    static Vec3 chest(Entity e) {
        return e.position().add(0, e.getBbHeight() * 0.55, 0);
    }

    /** Where a beam from `from` along `dir` stops: the first block in the way, or {@link #STARE_RANGE}. */
    public static Vec3 beamEnd(Entity boss, Vec3 from, Vec3 dir) {
        Vec3 far = from.add(dir.normalize().scale(STARE_RANGE));
        HitResult hit = boss.level().clip(new ClipContext(from, far, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, boss));
        return hit.getType() == HitResult.Type.MISS ? far : hit.getLocation();
    }

    /** A beam: where it ends and what it burns (the first creature in its way, if any; blocks stop it first). */
    public record Beam(Vec3 end, @Nullable LivingEntity hit, boolean blocked) {}

    /** The stare's beam from `from` along `dir` (both sides: the server hurts `hit`, the client draws to `end`). */
    public static Beam beam(Entity boss, Vec3 from, Vec3 dir) {
        Vec3 end = beamEnd(boss, from, dir);
        boolean blocked = end.distanceToSqr(from) < STARE_RANGE * STARE_RANGE - 0.01;
        LivingEntity hit = null;
        double best = Double.MAX_VALUE;
        for (LivingEntity e : boss.level().getEntitiesOfClass(LivingEntity.class, new AABB(from, end).inflate(1.0), ElderBoss::burnable)) {
            if (e == boss) {
                continue;
            }
            var at = e.getBoundingBox().inflate(BEAM_RADIUS).clip(from, end);
            if (at.isPresent() && from.distanceToSqr(at.get()) < best) {
                best = from.distanceToSqr(at.get());
                hit = e;
            }
        }
        if (hit != null) {
            Vec3 c = hit.getBoundingBox().getCenter();   // it stops in them
            Vec3 d = end.subtract(from).normalize();
            end = from.add(d.scale(Math.min(from.distanceTo(end), Math.max(0.5, c.subtract(from).dot(d)))));
            blocked = false;
        }
        return new Beam(end, hit, blocked);
    }

    /** What its attacks can hurt: the living, but not guardians, armour stands or players in creative / spectator. */
    public static boolean burnable(LivingEntity e) {
        return e.isAlive() && !(e instanceof Guardian) && !(e instanceof net.minecraft.world.entity.decoration.ArmorStand)
                && !(e instanceof Player p && (p.isCreative() || p.isSpectator()));
    }

    private static boolean pushable(Player p) {
        return p.isAlive() && !p.isCreative() && !p.isSpectator();
    }

    // ------------------------------------------------------------------------------------------- the tick

    /** Server, end of each aiStep. */
    public static void tick(ElderGuardian eg) {
        if (!(eg.level() instanceof ServerLevel level)) {
            return;
        }
        Holder h = (Holder) eg;
        State s = h.ww$boss();
        if (!s.upgraded) {
            upgrade(eg);
            s.upgraded = true;
        }
        if (s.home == null) {
            s.home = eg.blockPosition();
        }
        bossBar(eg, s, level);
        if (eg.isDeadOrDying()) {
            if (!s.cleaned) {
                s.cleaned = true;
                calmDown(eg, h, s);
                h.ww$setAttackRaw(IDLE);
            }
            return;
        }
        boolean ai = !eg.isNoAi();
        if (s.dazed > 0) {
            s.dazed--;
        }
        if (s.vortexCooldown > 0) {
            s.vortexCooldown--;
        }
        tickWake(eg, s, level);
        tickMark(eg, h, s, level);
        tickVortex(eg, h, s, level);
        if (eg.tickCount % 10 == 0) {
            tickLinks(eg, s, level);
        }
        if (ai) {
            aura(eg, level);
            arena(eg, h, s, level);
            target(eg, s, level);
        }
        if (attack(eg) != IDLE) {
            s.attackTicks++;
            runAttack(eg, h, s, level);
            return;
        }
        // the phases turn even on a NoAI boss (tests and screenshots see them)
        float frac = eg.getHealth() / eg.getMaxHealth();
        int phase = phase(eg);
        if (phase < 2 && frac <= PHASE_2) {
            enterPhase(eg, h, s, 2);
            return;
        }
        if (phase < 3 && frac <= PHASE_3) {
            enterPhase(eg, h, s, 3);
            return;
        }
        if (!s.queue.isEmpty()) {
            start(eg, s.queue.poll(), s.target);
            return;
        }
        if (!ai || s.target == null || --s.cooldown > 0) {
            return;
        }
        choose(eg, s, level, s.target, phase);
    }

    /** Old elders (vanilla's 80 health, or the 300-health boss) grow into this one, keeping their share of health. */
    private static void upgrade(ElderGuardian eg) {
        AttributeInstance max = eg.getAttribute(Attributes.MAX_HEALTH);
        if (max != null && max.getBaseValue() < MAX_HEALTH) {
            float frac = eg.getHealth() / eg.getMaxHealth();
            max.setBaseValue(MAX_HEALTH);
            eg.setHealth(eg.getMaxHealth() * Mth.clamp(frac, 0.01f, 1f));
        }
        atLeast(eg, Attributes.ARMOR, ARMOR);
        atLeast(eg, Attributes.ARMOR_TOUGHNESS, ARMOR_TOUGHNESS);
        atLeast(eg, Attributes.KNOCKBACK_RESISTANCE, KNOCKBACK_RESISTANCE);
        speed(eg, phase(eg));
    }

    private static void atLeast(LivingEntity e, net.minecraft.core.Holder<Attribute> a, double v) {
        AttributeInstance i = e.getAttribute(a);
        if (i != null && i.getBaseValue() < v) {
            i.setBaseValue(v);
        }
    }

    private static void speed(LivingEntity e, int phase) {
        AttributeInstance i = e.getAttribute(Attributes.MOVEMENT_SPEED);
        if (i == null) {
            return;
        }
        i.removeModifier(SPEED_ID);
        if (PHASE_SPEED[phase] > 0) {
            i.addTransientModifier(new AttributeModifier(SPEED_ID, PHASE_SPEED[phase], AttributeModifier.Operation.ADD_MULTIPLIED_BASE));
        }
    }

    private static void enterPhase(ElderGuardian eg, Holder h, State s, int phase) {
        h.ww$setPhase((byte) phase);
        speed(eg, phase);
        s.chain = 0;
        s.queue.add(phase == 2 ? LINK : VORTEX);   // after the roar: link the new guardians / the whirlpool
        start(eg, ROAR, s.target);
    }

    /** Starts an attack now (also the test and dev hook). */
    public static void start(ElderGuardian eg, byte attack, @Nullable LivingEntity target) {
        Holder h = (Holder) eg;
        State s = h.ww$boss();
        if (attack(eg) == STARE || attack(eg) == CHARGE) {
            endSpecial(eg);
        }
        s.target = target != null ? target : s.target;
        s.attackTicks = 0;
        s.hit.clear();
        s.aim = s.target != null ? chest(s.target) : eye(eg, 1f).add(Vec3.directionFromRotation(0, eg.yHeadRot).scale(8));
        h.ww$setAim(s.aim.toVector3f());
        h.ww$setAttackRaw(((h.ww$attackRaw() >>> 8) + 1) << 8 | (attack & 0xFF));
        s.attacksStarted++;
        eg.getNavigation().stop();
    }

    private static void endSpecial(ElderGuardian eg) {
        ((Linked) eg).ww$beamAt(0);
        ((Linked) eg).ww$setMoving(false);
    }

    private static void finish(ElderGuardian eg, Holder h, State s) {
        endSpecial(eg);
        s.last = attack(eg);
        h.ww$setAttackRaw(h.ww$attackRaw() & ~0xFF);
        int p = phase(eg);
        RandomSource r = eg.getRandom();
        if (s.vortexTicks > 0) {
            s.cooldown = CHAIN_GAP;   // the vortex turns: one attack after another
        } else if (p >= 3 && ++s.chain % CHAIN != 0) {
            s.cooldown = CHAIN_GAP + 1;
        } else {
            s.cooldown = REST[p] + r.nextInt(REST_SPREAD[p]);
        }
        s.cooldown = Math.max(s.cooldown, s.dazed);
    }

    private static boolean valid(ElderGuardian eg, @Nullable LivingEntity t) {
        if (t == null || !t.isAlive() || t.level() != eg.level() || t.distanceToSqr(eg) > LEASH * LEASH) {
            return false;
        }
        return !(t instanceof Player p) || (!p.isCreative() && !p.isSpectator());
    }

    private static void target(ElderGuardian eg, State s, ServerLevel level) {
        LivingEntity hurtBy = eg.getLastHurtByMob();
        if (hurtBy instanceof Player && valid(eg, hurtBy) && hurtBy != s.target && eg.getRandom().nextInt(4) == 0) {
            s.target = hurtBy;
        }
        if (!valid(eg, s.target) && --s.retarget <= 0) {
            s.retarget = 10;
            s.target = null;
            double best = Double.MAX_VALUE;
            for (Player p : level.players()) {
                double d = p.distanceToSqr(eg);
                if (d < AGGRO_RANGE * AGGRO_RANGE && d < best && valid(eg, p) && (d < 144 || eg.hasLineOfSight(p))) {
                    best = d;
                    s.target = p;
                }
            }
        }
        if (!valid(eg, s.target)) {
            s.target = null;
        }
        eg.setTarget(s.target);
    }

    /** Picks the next attack: the phase's pool, weighted by the situation, never the same one twice running. */
    private static void choose(ElderGuardian eg, State s, ServerLevel level, LivingEntity t, int p) {
        double d = eg.distanceTo(t);
        RandomSource r = eg.getRandom();
        if (p >= 3 && s.vortexTicks <= 0 && s.vortexCooldown <= 0) {
            start(eg, VORTEX, t);
            return;
        }
        if (d < WHIP_RADIUS[p] + 0.6) {   // too close: whip, or (phase 2+) every other time a pulse
            start(eg, p >= 2 && s.last == TAIL_WHIP ? PULSE : TAIL_WHIP, t);
            return;
        }
        if (!eg.hasLineOfSight(t)) {
            if (p >= 2 && s.last != PULSE && r.nextFloat() < 0.35f) {
                start(eg, PULSE, t);   // the ring goes round pillars
            } else {
                s.cooldown = 8;   // it can't see you: swim round for a better look first
            }
            return;
        }
        byte[] pool = new byte[10];
        float[] weight = new float[10];
        int n = 0;
        pool[n] = BUBBLE;
        weight[n++] = 3f;
        if (d < STARE_RANGE - 4) {
            pool[n] = STARE;
            weight[n++] = 3f;
        }
        if (d > 5) {
            pool[n] = CHARGE;
            weight[n++] = 2f;
        }
        pool[n] = VOLLEY;
        weight[n++] = 2.5f;
        if (p >= 2) {
            if (d < PULSE_RADIUS - 2) {
                pool[n] = PULSE;
                weight[n++] = 2f;
            }
            if (s.marked == null && t instanceof Player) {
                pool[n] = MARK;
                weight[n++] = 2f;
            }
            if (!linkable(eg, level).isEmpty()) {
                pool[n] = LINK;
                weight[n++] = 3f;
            }
        }
        float total = 0;
        for (int i = 0; i < n; i++) {
            if (pool[i] == s.last && n > 1) {
                weight[i] = 0;
            }
            total += weight[i];
        }
        float pick = r.nextFloat() * total;
        for (int i = 0; i < n; i++) {
            pick -= weight[i];
            if (pick <= 0 && weight[i] > 0) {
                start(eg, pool[i], t);
                return;
            }
        }
        start(eg, BUBBLE, t);
    }

    // ------------------------------------------------------------------------------------------- attacks

    private static void runAttack(ElderGuardian eg, Holder h, State s, ServerLevel level) {
        LivingEntity t = s.target != null && s.target.isAlive() ? s.target : null;
        int k = s.attackTicks, p = phase(eg);
        switch (attack(eg)) {
            case BUBBLE -> bubbles(eg, h, s, level, t, k, p);
            case STARE -> stare(eg, h, s, level, t, k, p);
            case TAIL_WHIP -> tailWhip(eg, h, s, level, t, k, p);
            case ROAR -> roar(eg, h, s, level, k, p);
            case CHARGE -> charge(eg, h, s, level, t, k, p);
            case VOLLEY -> volley(eg, h, s, level, t, k, p);
            case PULSE -> pulse(eg, h, s, level, t, k, p);
            case MARK -> mark(eg, h, s, level, t, k);
            case LINK -> link(eg, h, s, level, k);
            case VORTEX -> vortex(eg, h, s, level, k);
            default -> finish(eg, h, s);
        }
    }

    private static void sound(ServerLevel level, Entity at, SoundEvent e, float volume, float pitch) {
        level.playSound(null, at.getX(), at.getY(), at.getZ(), e, SoundSource.HOSTILE, volume, pitch);
    }

    // ---- bubble barrage

    private static void bubbles(ElderGuardian eg, Holder h, State s, ServerLevel level, @Nullable LivingEntity t, int k, int p) {
        if (t != null) {
            face(eg, chest(t), 20f);
        }
        if (k == 2) {   // the telegraph: a gulp of bubbles at its mouth
            sound(level, eg, OceanSounds.ELDER_BUBBLE, 2.5f, 0.9f);
            Vec3 m = mouth(eg);
            level.sendParticles(WWParticles.ELDER_BUBBLE, m.x, m.y, m.z, 16, 0.35, 0.3, 0.35, 0.04);
        }
        int[] shots = p >= 2 ? BUBBLE_SHOTS_RAGE : BUBBLE_SHOTS;
        for (int i = 0; i < shots.length; i++) {
            if (k == shots[i]) {
                blow(eg, s, level, t, i, shots.length, p);
            }
        }
        if (k >= BUBBLE_TICKS) {
            finish(eg, h, s);
        }
    }

    /** One shot of the barrage: a fan of bubbles sweeping across the target, the middle one homing a little. */
    private static void blow(ElderGuardian eg, State s, ServerLevel level, @Nullable LivingEntity t, int shot, int shots, int p) {
        Vec3 from = mouth(eg);
        Vec3 dir = t != null ? chest(t).subtract(from).normalize() : Vec3.directionFromRotation(eg.getXRot(), eg.yHeadRot);
        float sweep = (shot - (shots - 1) * 0.5f) * (p >= 2 ? 8f : 10f);
        int fan = BUBBLE_FAN[p];
        float step = fan > 3 ? 13f : 16f;
        for (int i = 0; i < fan; i++) {
            float yaw = sweep + (i - (fan - 1) * 0.5f) * step;
            Vec3 v = dir.yRot(yaw * Mth.DEG_TO_RAD).scale(BUBBLE_SPEED[p]);
            level.addFreshEntity(new ElderBubble(level, eg, from, v, i == fan / 2 ? t : null));
            s.bubblesFired++;
        }
        level.playSound(null, from.x, from.y, from.z, OceanSounds.ELDER_BUBBLE, SoundSource.HOSTILE, 1.6f, 1.1f + shot * 0.1f);
    }

    // ---- the stare

    private static void stare(ElderGuardian eg, Holder h, State s, ServerLevel level, @Nullable LivingEntity t, int k, int p) {
        int tele = STARE_TELEGRAPH[p];
        Vec3 origin = eye(eg, 1f);
        if (s.aim == null) {
            s.aim = t != null ? chest(t) : origin.add(Vec3.directionFromRotation(0, eg.yHeadRot).scale(8));
        }
        if (k == 1) {   // the telegraph is vanilla's own: its charging laser and whine, locked on the target
            sound(level, eg, OceanSounds.ELDER_STARE_CHARGE, 3f, 1f);
            if (t != null) {
                ((Linked) eg).ww$beamAt(t.getId());
                level.broadcastEntityEvent(eg, (byte) 21);
            }
        }
        if (t != null) {
            if (k <= tele) {   // the lock: it follows you closely while it charges
                s.aim = s.aim.lerp(chest(t), 0.3);
            } else {   // the beam turns after you, but no faster than this
                Vec3 cur = s.aim.subtract(origin).normalize(), want = chest(t).subtract(origin).normalize();
                double max = STARE_TURN[p] * Mth.DEG_TO_RAD;
                double ang = Math.acos(Mth.clamp(cur.dot(want), -1, 1));
                Vec3 dir = ang <= max ? want : slerp(cur, want, max / ang);
                s.aim = origin.add(dir.scale(Math.max(2, origin.distanceTo(chest(t)))));
            }
        }
        face(eg, s.aim, k <= tele ? 12f : 8f);
        h.ww$setAim(s.aim.toVector3f());
        if (k == tele + 1) {   // fire: vanilla's charging beam gives way to the burning one (client.oceangear.ElderFxLayer)
            ((Linked) eg).ww$beamAt(0);
            sound(level, eg, OceanSounds.ELDER_LASER, 3f, 1f);
        }
        if (k > tele && (k - tele - 1) % STARE_PULSE[p] == 0) {
            Beam b = beam(eg, origin, s.aim.subtract(origin));
            if (b.hit() != null && b.hit().hurt(source(level, STARE_DAMAGE_TYPE, eg), STARE_DAMAGE[p])) {
                s.beamHits++;
            }
            level.sendParticles(ParticleTypes.BUBBLE_POP, b.end().x, b.end().y, b.end().z, 6, 0.2, 0.2, 0.2, 0.02);
        }
        if (k >= tele + STARE_BEAM) {
            finish(eg, h, s);
        }
    }

    private static DamageSource source(ServerLevel level, ResourceKey<DamageType> type, Entity by) {
        return new DamageSource(level.registryAccess().registryOrThrow(Registries.DAMAGE_TYPE).getHolderOrThrow(type), by);
    }

    private static Vec3 slerp(Vec3 a, Vec3 b, double f) {
        Vec3 v = a.scale(1 - f).add(b.scale(f));
        return v.lengthSqr() < 1.0E-8 ? b : v.normalize();
    }

    // ---- the tail whip

    private static void tailWhip(ElderGuardian eg, Holder h, State s, ServerLevel level, @Nullable LivingEntity t, int k, int p) {
        int from = WHIP_FROM[p], to = from + WHIP_SWEEP;
        if (t != null && k < from) {
            face(eg, chest(t), 25f);
        }
        if (k == 1) {   // the telegraph: a growl, and a ring of bubbles marks its reach (client)
            sound(level, eg, OceanSounds.ELDER_WINDUP, 2f, 1.1f);
        }
        if (k == from - 2) {
            sound(level, eg, OceanSounds.ELDER_TAIL_WHIP, 2f, 1f);
        }
        if (k >= from && k <= to) {
            whip(eg, s, level, k, from, p);
        }
        if (k >= to + 4) {
            finish(eg, h, s);
        }
    }

    private static void whip(ElderGuardian eg, State s, ServerLevel level, int k, int from, int p) {
        Vec3 c = eg.position().add(0, eg.getBbHeight() * 0.5, 0);
        double radius = WHIP_RADIUS[p];
        float a0 = (k - from) / (float) WHIP_SWEEP * Mth.TWO_PI * 1.2f;
        for (int i = 0; i < 6; i++) {   // the sweep: a swirl of bubbles following the tail round
            float a = a0 - i * 0.18f;
            double r = 1.6 + i * (radius - 1.6) / 6;
            level.sendParticles(i % 2 == 0 ? WWParticles.ELDER_BUBBLE : ParticleTypes.BUBBLE,
                    c.x + Mth.cos(a) * r, c.y - 0.2 + i * 0.05, c.z + Mth.sin(a) * r, 3, 0.25, 0.25, 0.25, 0.04);
        }
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, eg.getBoundingBox().inflate(radius, 2.5, radius), ElderBoss::burnable)) {
            if (e == eg || s.hit.contains(e.getId())) {
                continue;
            }
            double dx = e.getX() - eg.getX(), dz = e.getZ() - eg.getZ();
            if (dx * dx + dz * dz > Mth.square(radius + e.getBbWidth() * 0.5)) {
                continue;
            }
            s.hit.add(e.getId());
            if (e.hurt(eg.damageSources().mobAttack(eg), WHIP_DAMAGE[p])) {
                e.knockback(WHIP_KNOCK, -dx, -dz);
                e.setDeltaMovement(e.getDeltaMovement().add(0, 0.45, 0));
                e.hurtMarked = true;
            }
        }
    }

    // ---- the roar and the summons

    private static void roar(ElderGuardian eg, Holder h, State s, ServerLevel level, int k, int p) {
        if (k == 1) {
            sound(level, eg, OceanSounds.ELDER_ROAR, 4f, p >= 3 ? 0.85f : 1f);
        }
        Vec3 c = centre(eg);
        if (k % 3 == 0 && k < ROAR_SUMMON + 6) {
            level.sendParticles(WWParticles.ELDER_BUBBLE, c.x, c.y, c.z, 14, 1.4, 1.1, 1.4, 0.03);
            if (p >= 3) {
                level.sendParticles(ParticleTypes.SQUID_INK, c.x, c.y, c.z, 6, 1.2, 0.9, 1.2, 0.02);
            }
        }
        if (k == ROAR_SUMMON) {
            summon(eg, s, level, SUMMONS[p]);
        }
        if (k >= ROAR_TICKS) {
            finish(eg, h, s);
        }
    }

    private static void summon(ElderGuardian eg, State s, ServerLevel level, int count) {
        DifficultyInstance diff = level.getCurrentDifficultyAt(eg.blockPosition());
        for (int i = 0; i < count; i++) {
            Guardian g = EntityType.GUARDIAN.create(level);
            if (g == null) {
                continue;
            }
            Vec3 at = eg.position();
            for (int tries = 0; tries < 8; tries++) {   // round it, in water if there is any
                float a = (i + tries * 0.37f) / count * Mth.TWO_PI;
                Vec3 q = eg.position().add(Mth.cos(a) * 3.4, 0.6 + tries * 0.2, Mth.sin(a) * 3.4);
                BlockPos bp = BlockPos.containing(q);
                if (level.noCollision(g, g.getDimensions(g.getPose()).makeBoundingBox(q))
                        && (level.getFluidState(bp).is(FluidTags.WATER) || tries == 7)) {
                    at = q;
                    break;
                }
            }
            g.moveTo(at.x, at.y, at.z, eg.getRandom().nextFloat() * 360f, 0f);
            g.finalizeSpawn(level, diff, MobSpawnType.MOB_SUMMONED, null);
            g.setPersistenceRequired();   // its minions stay for the fight (vanilla would despawn them with no player near)
            if (s.target != null) {
                g.setTarget(s.target);
            }
            level.addFreshEntity(g);
            level.sendParticles(ParticleTypes.BUBBLE_COLUMN_UP, at.x, at.y + 0.5, at.z, 20, 0.4, 0.4, 0.4, 0.1);
        }
    }

    // ---- Riptide Charge

    private static void charge(ElderGuardian eg, Holder h, State s, ServerLevel level, @Nullable LivingEntity t, int k, int p) {
        int wind = CHARGE_WINDUP[p];
        if (k == 1) {   // the telegraph: a growl, and a lane of bubbles shows where it will go (client)
            sound(level, eg, OceanSounds.ELDER_WINDUP, 2.5f, 0.8f);
        }
        if (k <= wind) {
            if (t != null) {
                s.aim = chest(t);
                face(eg, s.aim, 10f);
                h.ww$setAim(s.aim.toVector3f());
            }
            if (k == wind) {   // locked: the lane can't turn any more
                Vec3 d = s.aim.subtract(eye(eg, 1f));
                d = d.lengthSqr() < 1.0E-4 ? Vec3.directionFromRotation(0, eg.yHeadRot) : d.normalize();
                s.chargeDir = new Vec3(d.x, Mth.clamp(d.y, -0.6, 0.6), d.z).normalize();
                s.wake.clear();
                s.wakeTicks = WAKE_TICKS;
                ((Linked) eg).ww$setMoving(true);
                sound(level, eg, OceanSounds.ELDER_CHARGE, 3f, 1f);
            }
            return;
        }
        Vec3 dir = s.chargeDir != null ? s.chargeDir : Vec3.directionFromRotation(0, eg.yHeadRot);
        Vec3 step = dir.scale(CHARGE_SPEED[p]);
        Vec3 before = eg.position();
        ((Linked) eg).ww$setMoving(true);
        eg.move(MoverType.SELF, step);
        eg.setDeltaMovement(Vec3.ZERO);
        face(eg, eg.getEyePosition().add(dir.scale(6)), 30f);
        s.wake.add(eg.position().add(0, eg.getBbHeight() * 0.5, 0));
        s.wakeTicks = WAKE_TICKS;
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, eg.getBoundingBox().inflate(0.6), ElderBoss::burnable)) {
            if (e != eg && s.hit.add(e.getId()) && e.hurt(eg.damageSources().mobAttack(eg), RAM_DAMAGE[p])) {
                e.knockback(RAM_KNOCK, -dir.x, -dir.z);
                e.setDeltaMovement(e.getDeltaMovement().add(0, 0.35, 0));
                e.hurtMarked = true;
                s.rammed++;
                sound(level, e, OceanSounds.ELDER_RAM, 2f, 1.1f);
            }
        }
        boolean blocked = eg.position().distanceToSqr(before) < step.lengthSqr() * 0.25;
        if (blocked || k - wind >= CHARGE_RUSH) {
            if (blocked) {   // into a wall: a thud, and it is dazed a moment (a window to hit back)
                Vec3 c = eye(eg, 1f);
                sound(level, eg, OceanSounds.ELDER_RAM, 3f, 0.7f);
                level.sendParticles(ParticleTypes.BUBBLE_POP, c.x, c.y, c.z, 30, 0.8, 0.8, 0.8, 0.1);
                level.sendParticles(ParticleTypes.CRIT, c.x, c.y + 0.6, c.z, 12, 0.6, 0.3, 0.6, 0.2);
                s.dazed = DAZE_TICKS;
            }
            finish(eg, h, s);
        }
    }

    /** The wake behind a charge: for a while it drags players along the charge's line. */
    private static void tickWake(ElderGuardian eg, State s, ServerLevel level) {
        if (s.wakeTicks <= 0 || s.wake.isEmpty() || s.chargeDir == null) {
            return;
        }
        if (--s.wakeTicks <= 0) {
            s.wake.clear();
            return;
        }
        for (Player pl : level.players()) {
            if (!pushable(pl) || pl.distanceToSqr(eg) > 40 * 40) {
                continue;
            }
            Vec3 c = pl.position().add(0, pl.getBbHeight() * 0.5, 0);
            double best = Double.MAX_VALUE;
            Vec3 near = null;
            for (Vec3 w : s.wake) {
                double d = w.distanceToSqr(c);
                if (d < best) {
                    best = d;
                    near = w;
                }
            }
            if (near != null && best < WAKE_RADIUS * WAKE_RADIUS) {
                Vec3 in = near.subtract(c).scale(0.02);
                pl.setDeltaMovement(pl.getDeltaMovement().add(s.chargeDir.scale(WAKE_PULL)).add(in.x, 0, in.z));
                pl.hurtMarked = true;
            }
        }
    }

    // ---- Prismarine Volley

    private static void volley(ElderGuardian eg, Holder h, State s, ServerLevel level, @Nullable LivingEntity t, int k, int p) {
        int wind = VOLLEY_WINDUP[p];
        if (t != null) {
            face(eg, chest(t), 15f);
        }
        if (k == 1) {   // the telegraph: a crystal hum, shards of light gather at its eye (client)
            sound(level, eg, OceanSounds.ELDER_VOLLEY_CHARGE, 2.5f, 1f);
        }
        if (k == wind) {
            fire(eg, s, level, t, VOLLEY_SHARDS[p], 0f);
        }
        if (p >= 3 && k == wind + VOLLEY_SECOND) {
            fire(eg, s, level, t, VOLLEY_SHARDS[p], 0.5f);   // the frenzy fires twice, the gaps of the first filled
        }
        if (k >= wind + (p >= 3 ? VOLLEY_SECOND + 6 : 8)) {
            finish(eg, h, s);
        }
    }

    private static void fire(ElderGuardian eg, State s, ServerLevel level, @Nullable LivingEntity t, int n, float offset) {
        Vec3 from = eye(eg, 1f);
        Vec3 dir = t != null ? chest(t).subtract(from).normalize() : Vec3.directionFromRotation(eg.getXRot(), eg.yHeadRot);
        float gap = VOLLEY_SPREAD / (n - 1);
        for (int i = 0; i < n; i++) {
            float yaw = -VOLLEY_SPREAD * 0.5f + (i + offset) * gap;
            if (yaw > VOLLEY_SPREAD * 0.5f + 0.01f) {
                continue;
            }
            Vec3 v = dir.yRot(yaw * Mth.DEG_TO_RAD).scale(SHARD_SPEED);
            level.addFreshEntity(new ElderShard(level, eg, from.add(v.normalize().scale(0.4)), v));
            s.shardsFired++;
        }
        level.playSound(null, from.x, from.y, from.z, OceanSounds.ELDER_VOLLEY, SoundSource.HOSTILE, 2.5f, 1f);
    }

    // ---- Abyssal Pulse

    private static void pulse(ElderGuardian eg, Holder h, State s, ServerLevel level, @Nullable LivingEntity t, int k, int p) {
        int wind = PULSE_WINDUP[p];
        if (k == 1) {   // the telegraph: a deep charge-up, the water drawn in (client); the ring will come at your height
            sound(level, eg, OceanSounds.ELDER_PULSE_CHARGE, 3f, 1f);
            s.ringY = (t != null ? t.getY() : eg.getY()) + PULSE_HALF;
        }
        if (k < wind) {
            if (t != null) {
                face(eg, chest(t), 10f);
            }
            Vec3 c = centre(eg);
            h.ww$setAim(new Vector3f((float) c.x, (float) s.ringY, (float) c.z));
            return;
        }
        if (k == wind) {
            Vec3 c = centre(eg);
            s.ringCentre = new Vec3(c.x, s.ringY, c.z);
            h.ww$setAim(s.ringCentre.toVector3f());
            sound(level, eg, OceanSounds.ELDER_PULSE, 4f, 1f);
            level.sendParticles(ParticleTypes.SQUID_INK, c.x, c.y, c.z, 20, 0.8, 0.6, 0.8, 0.08);
        }
        Vec3 c = s.ringCentre != null ? s.ringCentre : eg.position();
        double r = PULSE_R0 + (k - wind) * PULSE_SPEED[p];
        AABB box = new AABB(c.x - r - 2, s.ringY - 3, c.z - r - 2, c.x + r + 2, s.ringY + 3, c.z + r + 2);
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, box, ElderBoss::burnable)) {
            if (e == eg || s.hit.contains(e.getId())) {
                continue;
            }
            double dx = e.getX() - c.x, dz = e.getZ() - c.z, dh = Math.sqrt(dx * dx + dz * dz);
            AABB bb = e.getBoundingBox();
            if (Math.abs(dh - r) > 0.5 + e.getBbWidth() * 0.5 || bb.minY >= s.ringY + PULSE_HALF || bb.maxY <= s.ringY - PULSE_HALF) {
                continue;
            }
            s.hit.add(e.getId());
            e.hurt(source(level, PRESSURE_DAMAGE_TYPE, eg), PULSE_DAMAGE[p]);
            e.addEffect(new MobEffectInstance(MobEffects.DARKNESS, PULSE_DARKNESS, 0), eg);
            Vec3 away = dh < 1.0E-3 ? Vec3.directionFromRotation(0, eg.yHeadRot) : new Vec3(dx / dh, 0, dz / dh);
            e.setDeltaMovement(away.scale(PULSE_SHOVE).add(0, 0.25, 0));
            e.hurtMarked = true;
            s.pulsed++;
        }
        if (r >= PULSE_RADIUS) {
            finish(eg, h, s);
        }
    }

    // ---- Drowning Mark

    private static void mark(ElderGuardian eg, Holder h, State s, ServerLevel level, @Nullable LivingEntity t, int k) {
        if (t == null) {
            finish(eg, h, s);
            return;
        }
        face(eg, chest(t), 15f);
        if (k == 1) {   // the telegraph: vanilla's elder curse (its ghostly face and the curse sound) on the marked player
            if (t instanceof ServerPlayer sp) {
                curse(sp, eg);
            }
            sound(level, t, OceanSounds.ELDER_MARK, 2f, 1f);
        }
        if (k % 2 == 0 && k < MARK_CAST) {   // a stream of the target's air pulled to its eye
            Vec3 a = t.getEyePosition(), b = eye(eg, 1f);
            for (int i = 0; i < 4; i++) {
                Vec3 q = a.lerp(b, (i + eg.getRandom().nextFloat()) / 4f);
                level.sendParticles(WWParticles.ELDER_BUBBLE, q.x, q.y, q.z, 1, 0.1, 0.1, 0.1, 0);
            }
        }
        if (k == MARK_CAST) {
            s.marked = t;
            s.markTicks = 0;
            s.markHidden = 0;
            s.column = findColumn(eg, s, level, t);
            h.ww$setColumn(s.column.toVector3f());
            h.ww$setFx((byte) (h.ww$fx() | FX_COLUMN));
            level.playSound(null, s.column.x, s.column.y, s.column.z, OceanSounds.ELDER_COLUMN, SoundSource.HOSTILE, 2f, 1f);
        }
        if (k >= MARK_CAST + 4) {
            finish(eg, h, s);
        }
    }

    static void curse(ServerPlayer p, ElderGuardian eg) {
        p.connection.send(new ClientboundGameEventPacket(ClientboundGameEventPacket.GUARDIAN_ELDER_EFFECT, eg.isSilent() ? 0f : 1f));
    }

    /** A spot of open water with a floor under it, elsewhere in the arena: away from the marked player and from it. */
    private static Vec3 findColumn(ElderGuardian eg, State s, ServerLevel level, LivingEntity marked) {
        Vec3 c = s.home != null ? Vec3.atBottomCenterOf(s.home) : eg.position();
        if (eg.hasRestriction()) {
            c = Vec3.atBottomCenterOf(eg.getRestrictCenter());
        }
        RandomSource r = eg.getRandom();
        Vec3 fallback = null;
        for (int tries = 0; tries < 24; tries++) {
            float a = r.nextFloat() * Mth.TWO_PI;
            double d = 6 + r.nextDouble() * 6;
            int x = Mth.floor(c.x + Mth.cos(a) * d), z = Mth.floor(c.z + Mth.sin(a) * d);
            BlockPos.MutableBlockPos q = new BlockPos.MutableBlockPos(x, Mth.floor(c.y) + 4, z);
            for (int dy = 0; dy < 16; dy++, q.move(0, -1, 0)) {
                if (level.getFluidState(q).is(FluidTags.WATER) && !level.getBlockState(q.below()).getCollisionShape(level, q.below()).isEmpty()) {
                    Vec3 foot = new Vec3(x + 0.5, q.getY(), z + 0.5);
                    if (foot.distanceToSqr(marked.position()) > 36 && foot.distanceToSqr(eg.position()) > 16) {
                        return foot;
                    }
                    fallback = fallback == null ? foot : fallback;
                    break;
                }
            }
        }
        return fallback != null ? fallback : c.add(marked.position().subtract(c).multiply(-1, 0, -1).normalize().scale(6));
    }

    private static boolean inColumn(LivingEntity e, Vec3 column) {
        double dx = e.getX() - column.x, dz = e.getZ() - column.z;
        return dx * dx + dz * dz <= COLUMN_RADIUS * COLUMN_RADIUS && e.getY() >= column.y - 1 && e.getY() <= column.y + COLUMN_HEIGHT;
    }

    private static void tickMark(ElderGuardian eg, Holder h, State s, ServerLevel level) {
        LivingEntity m = s.marked;
        if (m == null) {
            return;
        }
        Vec3 col = s.column;
        if (!m.isAlive() || m.level() != level || m.distanceToSqr(eg) > LEASH * LEASH || ++s.markTicks > MARK_MAX
                || (m instanceof Player p && (p.isCreative() || p.isSpectator()))) {
            clearMark(h, s);
            return;
        }
        if (col != null && eg.tickCount % 3 == 0) {   // the air column: a tall stream of bubbles
            level.sendParticles(ParticleTypes.BUBBLE_COLUMN_UP, col.x, col.y + COLUMN_HEIGHT * 0.5, col.z, 18, 0.45, COLUMN_HEIGHT * 0.3, 0.45, 0.05);
            level.sendParticles(WWParticles.ELDER_BUBBLE, col.x, col.y + 1, col.z, 3, 0.5, 0.6, 0.5, 0.02);
        }
        if (col != null && eg.tickCount % 40 == 0) {
            level.playSound(null, col.x, col.y, col.z, OceanSounds.ELDER_COLUMN, SoundSource.HOSTILE, 1.5f, 1f);
        }
        if (col != null && inColumn(m, col)) {   // safe: a deep breath, and the mark is gone
            m.setAirSupply(m.getMaxAirSupply());
            level.sendParticles(ParticleTypes.BUBBLE_POP, m.getX(), m.getY(1), m.getZ(), 20, 0.4, 0.4, 0.4, 0.05);
            level.playSound(null, m.getX(), m.getY(), m.getZ(), net.minecraft.sounds.SoundEvents.BUBBLE_COLUMN_UPWARDS_INSIDE, SoundSource.HOSTILE, 1f, 1f);
            clearMark(h, s);
            return;
        }
        if (eg.hasLineOfSight(m)) {
            s.markHidden = 0;
            int air = m.getAirSupply();
            if (air > 0) {
                m.setAirSupply(Math.max(0, air - MARK_DRAIN));
            } else if (s.markTicks % MARK_HURT_EVERY == 0) {
                m.hurt(eg.damageSources().drown(), MARK_DAMAGE);
            }
            if (eg.tickCount % 3 == 0) {   // the air streams out of them
                Vec3 e = m.getEyePosition();
                level.sendParticles(WWParticles.ELDER_BUBBLE, e.x, e.y, e.z, 3, 0.2, 0.15, 0.2, 0.03);
            }
        } else if (++s.markHidden >= MARK_HIDE) {   // out of its sight long enough: the mark fades
            level.sendParticles(ParticleTypes.BUBBLE_POP, m.getX(), m.getY(1), m.getZ(), 12, 0.4, 0.4, 0.4, 0.05);
            clearMark(h, s);
        }
    }

    private static void clearMark(Holder h, State s) {
        s.marked = null;
        s.column = null;
        h.ww$setFx((byte) (h.ww$fx() & ~FX_COLUMN));
    }

    // ---- Guardian Link

    /** Guardians near it that aren't linked yet (closest first, at most {@link #LINK_MAX}). */
    static List<Guardian> linkable(ElderGuardian eg, ServerLevel level) {
        List<Guardian> gs = level.getEntitiesOfClass(Guardian.class, eg.getBoundingBox().inflate(LINK_RADIUS),
                g -> !(g instanceof ElderGuardian) && g.isAlive() && ((Linked) g).ww$link() == 0);
        gs.sort((a, b) -> Double.compare(a.distanceToSqr(eg), b.distanceToSqr(eg)));
        return gs.size() > LINK_MAX ? new ArrayList<>(gs.subList(0, LINK_MAX)) : gs;
    }

    private static void link(ElderGuardian eg, Holder h, State s, ServerLevel level, int k) {
        if (k == 1) {   // the telegraph: a conduit's hum, light drawn from each guardian to its eye
            sound(level, eg, OceanSounds.ELDER_LINK, 3f, 1f);
            s.linking.clear();
            for (Guardian g : linkable(eg, level)) {
                s.linking.add(g.getId());
            }
        }
        if (k % 3 == 0 && k < LINK_CAST) {
            Vec3 b = eye(eg, 1f);
            for (int i = 0; i < s.linking.size(); i++) {
                if (level.getEntity(s.linking.getInt(i)) instanceof Guardian g && g.isAlive()) {
                    Vec3 a = g.position().add(0, g.getBbHeight() * 0.5, 0);
                    Vec3 q = a.lerp(b, eg.getRandom().nextFloat());
                    level.sendParticles(ParticleTypes.NAUTILUS, b.x, b.y, b.z, 0, q.x - b.x, q.y - b.y, q.z - b.z, 1);
                    level.sendParticles(LINK_DUST, q.x, q.y, q.z, 2, 0.1, 0.1, 0.1, 0);
                }
            }
        }
        if (k == LINK_CAST) {
            for (int i = 0; i < s.linking.size(); i++) {
                if (level.getEntity(s.linking.getInt(i)) instanceof Guardian g && g.isAlive() && ((Linked) g).ww$link() == 0) {
                    linkUp(eg, s, g);
                }
            }
            s.linking.clear();
            sound(level, eg, OceanSounds.ELDER_LINK, 2f, 1.4f);
        }
        if (k >= LINK_CAST + 4) {
            finish(eg, h, s);
        }
    }

    /** The tethers' colour (prismarine teal). */
    public static final ParticleOptions LINK_DUST = new DustParticleOptions(new Vector3f(0.35f, 0.95f, 0.8f), 1.1f);

    /** Links a guardian: its beam charges in {@link #LINK_ATTACK_TICKS} (vanilla 80) and hits harder; it glows. */
    public static void linkUp(ElderGuardian eg, State s, Guardian g) {
        ((Linked) g).ww$setLink(eg.getId());
        AttributeInstance dmg = g.getAttribute(Attributes.ATTACK_DAMAGE);
        if (dmg != null) {
            dmg.addOrUpdateTransientModifier(new AttributeModifier(LINK_ID, LINK_DAMAGE, AttributeModifier.Operation.ADD_VALUE));
        }
        g.addEffect(new MobEffectInstance(MobEffects.GLOWING, 60, 0, false, false));
        if (s.target != null && g.getTarget() == null) {
            g.setTarget(s.target);
        }
        if (!s.linked.contains(g.getId())) {
            s.linked.add(g.getId());
        }
    }

    public static void unlink(Guardian g) {
        ((Linked) g).ww$setLink(0);
        AttributeInstance dmg = g.getAttribute(Attributes.ATTACK_DAMAGE);
        if (dmg != null) {
            dmg.removeModifier(LINK_ID);
        }
    }

    /**
     * Each guardian's aiStep (GuardianMixin): on the client a linked guardian's tether of teal light to the elder's eye;
     * on the server the link lapses when its elder is gone, dead or far away.
     */
    public static void linkTick(Guardian g) {
        if (g instanceof ElderGuardian) {
            return;
        }
        int id = ((Linked) g).ww$link();
        if (id == 0) {
            return;
        }
        Entity e = g.level().getEntity(id);
        if (g.level().isClientSide) {
            if (e instanceof ElderGuardian eg && eg.isAlive() && g.tickCount % 2 == 0) {
                Vec3 a = g.position().add(0, g.getBbHeight() * 0.5, 0), b = eye(eg, 1f);
                for (int i = 0; i < 3; i++) {
                    Vec3 q = a.lerp(b, g.getRandom().nextDouble());
                    g.level().addParticle(LINK_DUST, q.x, q.y, q.z, 0, 0, 0);
                }
            }
            return;
        }
        if (g.tickCount % 20 == 0 && (!(e instanceof ElderGuardian eg) || !eg.isAlive() || eg.distanceToSqr(g) > 48 * 48)) {
            unlink(g);
        }
    }

    /** Every 10 ticks: drop the dead, keep the living glowing and on its target. */
    private static void tickLinks(ElderGuardian eg, State s, ServerLevel level) {
        for (int i = s.linked.size() - 1; i >= 0; i--) {
            Entity e = level.getEntity(s.linked.getInt(i));
            if (!(e instanceof Guardian g) || !g.isAlive() || ((Linked) g).ww$link() != eg.getId()) {
                s.linked.removeInt(i);
                continue;
            }
            if (g.distanceToSqr(eg) > 48 * 48) {
                unlink(g);
                s.linked.removeInt(i);
                continue;
            }
            g.addEffect(new MobEffectInstance(MobEffects.GLOWING, 60, 0, false, false));
            if (s.target != null && valid(eg, s.target) && g.getTarget() == null) {
                g.setTarget(s.target);
            }
        }
    }

    /** Is one of its linked guardians alive? (It takes {@link #LINK_WARD} of the damage while one is.) */
    public static boolean warded(ElderGuardian eg) {
        State s = state(eg);
        for (int i = 0; i < s.linked.size(); i++) {
            if (eg.level().getEntity(s.linked.getInt(i)) instanceof Guardian g && g.isAlive() && ((Linked) g).ww$link() == eg.getId()) {
                return true;
            }
        }
        return false;
    }

    /** The mixin's hurt: its linked guardians shield it. */
    public static float incoming(ElderGuardian eg, DamageSource src, float amount) {
        if (eg.level().isClientSide || src.is(DamageTypeTags.BYPASSES_INVULNERABILITY) || !warded(eg)) {
            return amount;
        }
        if (eg.level() instanceof ServerLevel level && eg.invulnerableTime <= 10) {
            Vec3 c = centre(eg);
            level.sendParticles(LINK_DUST, c.x, c.y, c.z, 14, 0.9, 0.9, 0.9, 0);
            level.sendParticles(ParticleTypes.ENCHANTED_HIT, c.x, c.y, c.z, 10, 0.8, 0.8, 0.8, 0.2);
        }
        return amount * LINK_WARD;
    }

    /** Releases its guardians, the mark and the vortex (death, or a reset). */
    private static void calmDown(ElderGuardian eg, Holder h, State s) {
        if (eg.level() instanceof ServerLevel level) {
            for (int i = 0; i < s.linked.size(); i++) {
                if (level.getEntity(s.linked.getInt(i)) instanceof Guardian g) {
                    unlink(g);
                }
            }
        }
        s.linked.clear();
        clearMark(h, s);
        s.vortexTicks = 0;
        s.wakeTicks = 0;
        s.wake.clear();
        h.ww$setFx((byte) 0);
        endSpecial(eg);
    }

    // ---- Abyss Vortex

    private static void vortex(ElderGuardian eg, Holder h, State s, ServerLevel level, int k) {
        if (k == 1) {   // the telegraph: the whirlpool's roar, the water starts to turn (client)
            sound(level, eg, OceanSounds.ELDER_VORTEX, 4f, 0.9f);
        }
        if (k == VORTEX_CAST) {
            s.vortexTicks = VORTEX_TICKS;
            h.ww$setFx((byte) (h.ww$fx() | FX_VORTEX));
            finish(eg, h, s);
        }
    }

    private static void tickVortex(ElderGuardian eg, Holder h, State s, ServerLevel level) {
        if (s.vortexTicks <= 0) {
            return;
        }
        if (--s.vortexTicks <= 0) {
            h.ww$setFx((byte) (h.ww$fx() & ~FX_VORTEX));
            s.vortexCooldown = VORTEX_COOLDOWN;
            return;
        }
        if (s.vortexTicks % 40 == 0) {
            sound(level, eg, OceanSounds.ELDER_VORTEX, 3f, 1f);
        }
        Vec3 c = centre(eg);
        for (Player pl : level.players()) {
            if (!pushable(pl)) {
                continue;
            }
            Vec3 to = c.subtract(pl.position().add(0, pl.getBbHeight() * 0.5, 0));
            double d = to.length();
            if (d > VORTEX_RADIUS || d < 1.0E-3) {
                continue;
            }
            Vec3 in = to.scale(1 / d);
            Vec3 round = new Vec3(-in.z, 0, in.x);
            double pull = VORTEX_PULL + VORTEX_PULL_CORE * (1 - d / VORTEX_RADIUS);
            pl.setDeltaMovement(pl.getDeltaMovement().add(in.x * pull, in.y * pull * 0.5, in.z * pull).add(round.scale(VORTEX_SWIRL)));
            pl.hurtMarked = true;
        }
    }

    // ------------------------------------------------------------------------------------------- the aura and the arena

    /** Mining Fatigue IV for every player in survival within {@link #AURA_RADIUS}, refreshed every 2 s (vanilla: III, 60 s). */
    private static void aura(ElderGuardian eg, ServerLevel level) {
        if ((eg.tickCount + eg.getId()) % AURA_CHECK != 0) {
            return;
        }
        MobEffectInstance fatigue = new MobEffectInstance(MobEffects.DIG_SLOWDOWN, AURA_DURATION, AURA_AMPLIFIER);
        for (ServerPlayer p : MobEffectUtil.addEffectToPlayersAround(level, eg, eg.position(), AURA_RADIUS, fatigue, AURA_REFRESH)) {
            curse(p, eg);
        }
    }

    /** Its arena: round its home (the monument core). */
    public static boolean inArena(ElderGuardian eg, Entity e) {
        BlockPos home = eg.hasRestriction() ? eg.getRestrictCenter() : state(eg).home;
        if (home == null) {
            home = eg.blockPosition();
        }
        double dx = e.getX() - (home.getX() + 0.5), dz = e.getZ() - (home.getZ() + 0.5), dy = e.getY() - home.getY();
        return dx * dx + dz * dz <= ARENA_RADIUS * ARENA_RADIUS && Math.abs(dy) <= ARENA_HEIGHT;
    }

    /** No one in its arena for a while: it regenerates, and back at full health the fight starts over. */
    private static void arena(ElderGuardian eg, Holder h, State s, ServerLevel level) {
        boolean someone = false;
        for (Player p : level.players()) {
            if (!p.isSpectator() && p.isAlive() && inArena(eg, p)) {
                someone = true;
                break;
            }
        }
        s.alone = someone ? 0 : s.alone + 1;
        if (s.alone <= ARENA_GRACE || eg.getHealth() >= eg.getMaxHealth()) {
            return;
        }
        eg.heal(REGEN);
        if (eg.tickCount % 5 == 0) {
            Vec3 c = centre(eg);
            level.sendParticles(ParticleTypes.BUBBLE_COLUMN_UP, c.x, c.y, c.z, 6, 0.9, 0.9, 0.9, 0.05);
            level.sendParticles(ParticleTypes.HAPPY_VILLAGER, c.x, c.y, c.z, 2, 0.9, 0.9, 0.9, 0);
        }
        if (eg.getHealth() >= eg.getMaxHealth()) {   // a fresh fight
            calmDown(eg, h, s);
            h.ww$setPhase((byte) 1);
            speed(eg, 1);
            s.queue.clear();
            s.chain = 0;
            s.vortexCooldown = 0;
            if (attack(eg) != IDLE) {
                finish(eg, h, s);
            }
        }
    }

    // ------------------------------------------------------------------------------------------- facing

    /** Turns body, head and look toward `at` (at most `step` degrees a tick). */
    static void face(ElderGuardian eg, Vec3 at, float step) {
        Vec3 eye = eg.getEyePosition();
        double dx = at.x - eye.x, dy = at.y - eye.y, dz = at.z - eye.z;
        float yaw = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90f;
        float pitch = (float) -(Mth.atan2(dy, Math.sqrt(dx * dx + dz * dz)) * Mth.RAD_TO_DEG);
        float y = Mth.approachDegrees(eg.getYRot(), yaw, step);
        eg.setYRot(y);
        eg.yBodyRot = y;
        eg.yHeadRot = y;
        eg.setXRot(Mth.approachDegrees(eg.getXRot(), Mth.clamp(pitch, -50f, 50f), step));
        eg.getLookControl().setLookAt(at.x, at.y, at.z, step, step);
    }

    // ------------------------------------------------------------------------------------------- the boss bar

    private static final BossEvent.BossBarColor[] BAR = {BossEvent.BossBarColor.BLUE, BossEvent.BossBarColor.BLUE,
            BossEvent.BossBarColor.PURPLE, BossEvent.BossBarColor.RED};

    private static void bossBar(ElderGuardian eg, State s, ServerLevel level) {
        if (s.bar == null) {
            s.bar = new ServerBossEvent(eg.getDisplayName(), BossEvent.BossBarColor.BLUE, BossEvent.BossBarOverlay.NOTCHED_10);
        }
        s.bar.setProgress(Mth.clamp(eg.getHealth() / eg.getMaxHealth(), 0f, 1f));
        s.bar.setColor(BAR[phase(eg)]);
        if (eg.tickCount % 10 != 0) {
            return;
        }
        if (eg.hasCustomName()) {
            s.bar.setName(eg.getDisplayName());
        }
        for (ServerPlayer p : level.players()) {
            double d = p.distanceToSqr(eg);
            if (d < 36 * 36 && !eg.isDeadOrDying() && !s.bar.getPlayers().contains(p)) {
                s.bar.addPlayer(p);
            }
        }
        for (ServerPlayer p : new ArrayList<>(s.bar.getPlayers())) {
            if (p.level() != level || p.isRemoved() || p.distanceToSqr(eg) > 52 * 52) {
                s.bar.removePlayer(p);
            }
        }
    }

    /** The mixin calls this when a player stops tracking the boss (it left, or the boss is gone). */
    public static void untrack(ElderGuardian eg, ServerPlayer p) {
        State s = state(eg);
        if (s.bar != null) {
            s.bar.removePlayer(p);
        }
    }

    // ------------------------------------------------------------------------------------------- saving

    public static void save(ElderGuardian eg, CompoundTag tag) {
        State s = state(eg);
        tag.putInt("WWBossPhase", phase(eg));
        if (s.home != null) {
            tag.putLong("WWBossHome", s.home.asLong());
        }
    }

    public static void load(ElderGuardian eg, CompoundTag tag) {
        State s = state(eg);
        Holder h = (Holder) eg;
        int phase = tag.contains("WWBossPhase") ? tag.getInt("WWBossPhase") : tag.getBoolean("WWBossSummoned") ? 2 : 1;
        h.ww$setPhase((byte) Mth.clamp(phase, 1, 3));
        if (tag.contains("WWBossHome")) {
            s.home = BlockPos.of(tag.getLong("WWBossHome"));
        }
        s.upgraded = false;
    }

    // ------------------------------------------------------------------------------------------- client

    /** Client: the synced attack changed; note when it began. */
    public static void attackSynced(ElderGuardian eg, int raw) {
        State s = state(eg);
        s.clientAttack = (byte) (raw & 0xFF);
        s.clientStart = eg.tickCount;
        if (s.clientAttack == CHARGE) {
            s.clientWake.clear();
        }
    }

    /** Client, end of each aiStep: the telegraphs and effects that are particles, and the whip's spin. */
    public static void clientTick(ElderGuardian eg) {
        if (!eg.isAlive()) {
            return;
        }
        Level level = eg.level();
        State s = state(eg);
        RandomSource r = eg.getRandom();
        int k = eg.tickCount - s.clientStart, p = phase(eg);
        Vec3 eye = eye(eg, 1f), c = centre(eg);
        switch (attack(eg)) {
            case TAIL_WHIP -> {
                int from = WHIP_FROM[p];
                if (k < from) {   // its reach, marked by a ring of bubbles
                    ring(level, r, c.add(0, -0.6, 0), WHIP_RADIUS[p], 10, WWParticles.ELDER_BUBBLE);
                } else if (k <= from + WHIP_SWEEP) {   // the sweep: the whole fish spins round once
                    if (k == from) {
                        s.spinBase = eg.yHeadRot;
                    }
                    float yaw = s.spinBase + 360f * Math.min(1f, (k - from) / (float) WHIP_SWEEP);
                    eg.yHeadRot = yaw;
                    eg.yBodyRot = yaw;
                    eg.setYRot(yaw);
                }
            }
            case CHARGE -> {
                int wind = CHARGE_WINDUP[p];
                Vec3 to = aim(eg).subtract(eye);
                if (k < wind && to.lengthSqr() > 1.0E-3) {   // the lane it will rush along
                    Vec3 d = to.normalize();
                    double len = CHARGE_SPEED[p] * CHARGE_RUSH;
                    for (int i = 0; i < 6; i++) {
                        Vec3 q = eye.add(d.scale(1 + r.nextDouble() * len));
                        level.addParticle(i % 3 == 0 ? ParticleTypes.BUBBLE_POP : WWParticles.ELDER_BUBBLE, q.x, q.y, q.z, 0, 0.01, 0);
                    }
                    if (k % 4 == 0) {
                        level.addParticle(ParticleTypes.NAUTILUS, eye.x, eye.y, eye.z, (r.nextDouble() - 0.5) * 3, (r.nextDouble() - 0.5) * 2,
                                (r.nextDouble() - 0.5) * 3);
                    }
                } else if (k >= wind) {   // the rush: note the wake
                    Vec3 at = eg.position().add(0, eg.getBbHeight() * 0.5, 0);
                    if (!s.clientWake.isEmpty()) {
                        Vec3 last = s.clientWake.get(s.clientWake.size() - 1);
                        if (at.distanceToSqr(last) > 0.04) {
                            s.clientWakeDir = at.subtract(last).normalize();
                        }
                    }
                    s.clientWake.add(at);
                    s.clientWakeUntil = eg.tickCount + WAKE_TICKS;
                    for (int i = 0; i < 4; i++) {
                        level.addParticle(ParticleTypes.BUBBLE, eg.getRandomX(1.2), eg.getRandomY(), eg.getRandomZ(1.2), 0, 0, 0);
                    }
                }
            }
            case VOLLEY -> {
                if (k < VOLLEY_WINDUP[p]) {   // shards of light gather at its eye
                    for (int i = 0; i < 3; i++) {
                        level.addParticle(ParticleTypes.NAUTILUS, eye.x, eye.y, eye.z, (r.nextDouble() - 0.5) * 5, (r.nextDouble() - 0.5) * 4,
                                (r.nextDouble() - 0.5) * 5);
                    }
                    level.addParticle(ParticleTypes.END_ROD, eye.x + (r.nextDouble() - 0.5) * 0.6, eye.y + (r.nextDouble() - 0.5) * 0.6,
                            eye.z + (r.nextDouble() - 0.5) * 0.6, 0, 0, 0);
                }
            }
            case PULSE -> {
                if (k < PULSE_WINDUP[p]) {   // the water is drawn in
                    for (int i = 0; i < 4; i++) {
                        level.addParticle(ParticleTypes.NAUTILUS, c.x, c.y, c.z, (r.nextDouble() - 0.5) * 9, (r.nextDouble() - 0.5) * 4,
                                (r.nextDouble() - 0.5) * 9);
                    }
                    if (k % 3 == 0) {
                        level.addParticle(ParticleTypes.SQUID_INK, eg.getRandomX(1.0), eg.getRandomY(), eg.getRandomZ(1.0), 0, 0, 0);
                    }
                } else {   // the ring's leading edge (the band itself is drawn by ElderFxLayer)
                    Vec3 a = aim(eg);
                    double rad = PULSE_R0 + (k - PULSE_WINDUP[p]) * PULSE_SPEED[p];
                    if (rad < PULSE_RADIUS) {
                        ring(level, r, a, rad, (int) Math.min(60, rad * 4), ParticleTypes.BUBBLE_POP);
                    }
                }
            }
            case VORTEX -> {
                if (k < VORTEX_CAST) {
                    swirl(level, r, c, 6 + k * 0.5, 6);
                }
            }
            case ROAR -> {
                if (k < ROAR_SUMMON) {
                    level.addParticle(ParticleTypes.BUBBLE_COLUMN_UP, eg.getRandomX(1.5), eg.getRandomY(), eg.getRandomZ(1.5), 0, 0.2, 0);
                }
            }
            default -> {
            }
        }
        if ((fx(eg) & FX_VORTEX) != 0) {
            swirl(level, r, c, VORTEX_RADIUS, 14);
        }
        if (!s.clientWake.isEmpty()) {
            if (eg.tickCount > s.clientWakeUntil) {
                s.clientWake.clear();
            } else {   // the wake: a stream of bubbles flowing along the charge's line
                Vec3 d = s.clientWakeDir != null ? s.clientWakeDir.scale(0.25) : Vec3.ZERO;
                for (int i = 0; i < 3; i++) {
                    Vec3 q = s.clientWake.get(r.nextInt(s.clientWake.size()));
                    level.addParticle(WWParticles.ELDER_BUBBLE, q.x + (r.nextDouble() - 0.5) * 2, q.y + (r.nextDouble() - 0.5) * 1.5,
                            q.z + (r.nextDouble() - 0.5) * 2, d.x, d.y, d.z);
                }
            }
        }
    }

    private static void ring(Level level, RandomSource r, Vec3 c, double radius, int n, ParticleOptions type) {
        for (int i = 0; i < n; i++) {
            float a = r.nextFloat() * Mth.TWO_PI;
            level.addParticle(type, c.x + Mth.cos(a) * radius, c.y + (r.nextDouble() - 0.5) * 0.4, c.z + Mth.sin(a) * radius, 0, 0.01, 0);
        }
    }

    /** The vortex: bubbles streaming round and in. */
    private static void swirl(Level level, RandomSource r, Vec3 c, double radius, int n) {
        for (int i = 0; i < n; i++) {
            float a = r.nextFloat() * Mth.TWO_PI;
            double d = 1.5 + r.nextDouble() * (radius - 1.5);
            double x = c.x + Mth.cos(a) * d, z = c.z + Mth.sin(a) * d, y = c.y + (r.nextDouble() - 0.5) * 3;
            double sp = 0.18 + 0.25 * (1 - d / radius);
            double vx = -Mth.sin(a) * sp - Mth.cos(a) * 0.06, vz = Mth.cos(a) * sp - Mth.sin(a) * 0.06;
            level.addParticle(i % 4 == 0 ? ParticleTypes.BUBBLE_POP : WWParticles.ELDER_BUBBLE, x, y, z, vx, (c.y - y) * 0.02, vz);
        }
    }

    // ------------------------------------------------------------------------------------------- movement

    /**
     * While it has a target and isn't attacking: circle the target 7-10 blocks out, at its height, inside its
     * restriction (the monument core), facing it. Blocks vanilla's stroll and look goals while it runs.
     */
    public static final class HoverGoal extends Goal {
        private final ElderGuardian eg;

        public HoverGoal(ElderGuardian eg) {
            this.eg = eg;
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            return state(eg).target != null && eg.isInWaterOrBubble();
        }

        @Override
        public boolean requiresUpdateEveryTick() {
            return true;
        }

        @Override
        public void tick() {
            State s = state(eg);
            LivingEntity t = s.target;
            if (t == null) {
                return;
            }
            if (attack(eg) != IDLE || s.dazed > 0) {
                eg.getNavigation().stop();
                return;
            }
            eg.getLookControl().setLookAt(t, 30f, 30f);
            if (--s.orbitTimer > 0 && !eg.getNavigation().isDone()) {
                return;
            }
            s.orbitTimer = 24 + eg.getRandom().nextInt(16);
            double r = enraged(eg) ? 7 : 8.5 + eg.getRandom().nextDouble() * 1.5;
            if (eg.distanceTo(t) > 14) {
                r = 6;
            }
            float base = (float) Mth.atan2(eg.getZ() - t.getZ(), eg.getX() - t.getX());
            s.orbit = base + (eg.getRandom().nextBoolean() ? 0.6f : -0.6f);
            Vec3 want = new Vec3(t.getX() + Mth.cos(s.orbit) * r, t.getY() + 0.5 + eg.getRandom().nextDouble() * 1.5,
                    t.getZ() + Mth.sin(s.orbit) * r);
            if (eg.hasRestriction() && !eg.isWithinRestriction(BlockPos.containing(want))) {
                Vec3 c = Vec3.atCenterOf(eg.getRestrictCenter());
                want = c.add(want.subtract(c).normalize().scale(Math.max(0, eg.getRestrictRadius() - 3)));
            }
            eg.getNavigation().moveTo(want.x, want.y, want.z, 1.0);
        }
    }
}
