package dev.lowpix.winterworks.eagle;

import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.game.ClientboundSetPassengersPacket;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.AnimationState;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.animal.Chicken;
import net.minecraft.world.entity.animal.Rabbit;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The eagle (docs/feathers/EAGLES.md). Adults and chicks are one entity: a chick is a baby (its own model) that stays in
 * its nest, cries when hungry or when a stranger comes near (alerting its mother), and grows up on raw rabbit or chicken.
 *
 * <p>Adults fly by their own state machine ({@link Task}), steering their velocity every tick rather than path finding:
 * <ul>
 * <li>wild: soar in high circles over home, hunt rabbits and chickens with stoop dives, carry the catch back to feed
 * the chicks, sit on the eggs in the nest, drive hostile mobs off the nest, and dive on anyone who hurts them, alarms
 * the chicks or breaks the nest (that last one enrages: harder, faster strikes for two minutes);</li>
 * <li>tame (raised from a chick by a player, then fed again as an adult): perch on the owner's arm while they hold a
 * Falconer's Glove, otherwise circle above them; on the glove's whistle fetch a dropped item or attack a target with
 * repeated high-speed dives (never the owner or the owner's pets).</li>
 * </ul>
 * The client only animates (synced mode, perch arm, carried item, crying): client.eagle.EagleRenderer.
 */
public class EagleEntity extends TamableAnimal {
    // ------------------------------------------------------------------------------------------------ tuning
    /** A chick takes 40 minutes to grow up on its own; each meal takes a fifth off (five meals and it is grown). */
    public static final int BABY_AGE = -48000, GROW_PER_MEAL_SECONDS = 480;
    /** A chick is hungry this long after its last meal, and cries for food. */
    public static final int HUNGRY_AFTER = 3600;
    /** A stranger this close to the nest makes the chicks cry and alerts the mother. */
    public static final double ALARM_RANGE = 8.0;
    /** The mother guards this far round the nest. */
    public static final double GUARD_RANGE = 14.0;
    /** One in this many meals tames an adult its raiser feeds. */
    public static final int TAME_CHANCE = 3;
    /** Enraged (its nest broken) for two minutes. */
    public static final int RAGE_TICKS = 2400;
    /** Strike damage: a tame eagle on command, a wild one defending, an enraged mother. Prey always dies. */
    public static final float TAME_STRIKE = 8f, DEFEND_STRIKE = 5f, RAGE_STRIKE = 8f;
    /** Ticks between dives: commanded, defending, enraged. */
    public static final int TAME_DIVE_COOLDOWN = 40, DEFEND_DIVE_COOLDOWN = 60, RAGE_DIVE_COOLDOWN = 30;
    /** A whistled command lasts this long (an attack gives up after it). */
    public static final int COMMAND_TICKS = 600;

    // ------------------------------------------------------------------------------------------------ synced state
    public static final byte GROUND = 0, FLY = 1, STOOP = 2, SIT = 3, PERCH = 4;
    private static final EntityDataAccessor<Byte> DATA_MODE = SynchedEntityData.defineId(EagleEntity.class, EntityDataSerializers.BYTE);
    /** 0: not perched, 1: on the right arm, 2: on the left arm. */
    private static final EntityDataAccessor<Byte> DATA_ARM = SynchedEntityData.defineId(EagleEntity.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<ItemStack> DATA_CARRY = SynchedEntityData.defineId(EagleEntity.class, EntityDataSerializers.ITEM_STACK);
    private static final EntityDataAccessor<Boolean> DATA_CRYING = SynchedEntityData.defineId(EagleEntity.class, EntityDataSerializers.BOOLEAN);
    public static final byte EVENT_STRIKE = 70, EVENT_FEED = 71, EVENT_SCREECH = 72, EVENT_EAT = 73, EVENT_MANTLE = 74;

    // ------------------------------------------------------------------------------------------------ client animation
    public final AnimationState idleState = new AnimationState(), preenState = new AnimationState(),
            strikeState = new AnimationState(), feedState = new AnimationState(), screechState = new AnimationState(),
            mantleState = new AnimationState(),
            eatState = new AnimationState(), cryState = new AnimationState(), sleepState = new AnimationState();
    /** Client: smoothed flight pitch and bank (degrees) and the soar/flap blend, kept by the renderer. */
    public float renderPitch, renderBank, flapBlend;
    public long lastRenderTick = -1;
    private int preenCooldown = 200;

    // ------------------------------------------------------------------------------------------------ server state
    public enum Task { SOAR, HUNT, BRING_FOOD, BROOD, DEFEND, FOLLOW, PERCH, FETCH, ATTACK, CHICK }

    @Nullable BlockPos nestPos;
    @Nullable BlockPos home;
    @Nullable UUID raisedBy;
    @Nullable UUID foeId;
    int foeTicks;
    boolean enraged;
    int hunger;
    Task task = Task.SOAR;
    int taskTicks;
    int diveCooldown, divePhase, phaseTicks;
    double orbit;
    int moltTimer = 6000;
    int alarmCooldown, cryTicks;
    int commandTicks;
    @Nullable UUID commandTarget;

    public EagleEntity(EntityType<? extends EagleEntity> type, Level level) {
        super(type, level);
        orbit = level.random.nextDouble() * Math.PI * 2;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createMobAttributes().add(Attributes.MAX_HEALTH, 24.0).add(Attributes.MOVEMENT_SPEED, 0.25)
                .add(Attributes.FLYING_SPEED, 0.6).add(Attributes.ATTACK_DAMAGE, 6.0).add(Attributes.FOLLOW_RANGE, 48.0)
                .add(Attributes.ARMOR, 2.0);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder b) {
        super.defineSynchedData(b);
        b.define(DATA_MODE, GROUND);
        b.define(DATA_ARM, (byte) 0);
        b.define(DATA_CARRY, ItemStack.EMPTY);
        b.define(DATA_CRYING, false);
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(5, new LookAtPlayerGoal(this, Player.class, 8f));
        goalSelector.addGoal(6, new RandomLookAroundGoal(this));
    }

    // ------------------------------------------------------------------------------------------------ accessors

    public byte mode() {
        return entityData.get(DATA_MODE);
    }

    void setMode(byte m) {
        if (mode() != m) {
            entityData.set(DATA_MODE, m);
        }
        setNoGravity(m == FLY || m == STOOP || m == SIT);
    }

    public boolean isFlying() {
        byte m = mode();
        return m == FLY || m == STOOP;
    }

    public boolean isSittingInNest() {
        return mode() == SIT;
    }

    public boolean isPerched() {
        return mode() == PERCH && isPassenger();
    }

    /** The arm it is perched on, or null. */
    @Nullable
    public HumanoidArm perchArm() {
        byte a = entityData.get(DATA_ARM);
        return a == 1 ? HumanoidArm.RIGHT : a == 2 ? HumanoidArm.LEFT : null;
    }

    public ItemStack carried() {
        return entityData.get(DATA_CARRY);
    }

    void setCarried(ItemStack s) {
        entityData.set(DATA_CARRY, s);
    }

    public boolean isCrying() {
        return entityData.get(DATA_CRYING);
    }

    public Task task() {
        return task;
    }

    @Nullable
    public BlockPos nestPos() {
        return nestPos;
    }

    @Nullable
    public UUID raisedBy() {
        return raisedBy;
    }

    public boolean isHungry() {
        return isBaby() && hunger > HUNGRY_AFTER;
    }

    public boolean isEnraged() {
        return enraged && foeTicks > 0;
    }

    @Nullable
    public UUID foe() {
        return foeTicks > 0 ? foeId : null;
    }

    @Nullable
    public UUID commandTarget() {
        return commandTicks > 0 ? commandTarget : null;
    }

    /** Sets the nest this eagle belongs to (a mother: the nest she guards; a chick: where it hatched). */
    public void setNest(@Nullable BlockPos pos) {
        nestPos = pos == null ? null : pos.immutable();
        if (pos != null) {
            home = pos.immutable();
        }
        setPersistenceRequired();
    }

    public void setHunger(int ticks) {
        hunger = ticks;
    }

    @Override
    public boolean isFood(ItemStack stack) {
        return stack.is(Eagles.FOOD);
    }

    @Nullable
    @Override
    public AgeableMob getBreedOffspring(ServerLevel level, AgeableMob other) {
        return null;   // eagles come from eggs
    }

    @Override
    public boolean canMate(net.minecraft.world.entity.animal.Animal other) {
        return false;
    }

    @Override
    public boolean causeFallDamage(float distance, float mult, DamageSource source) {
        return false;
    }

    @Override
    protected void checkFallDamage(double y, boolean onGround, BlockState state, BlockPos pos) {}

    @Override
    public boolean isPickable() {
        return !isPassenger() && super.isPickable();
    }

    @Override
    public boolean isInvulnerableTo(DamageSource source) {
        return isPassenger() && !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY) || super.isInvulnerableTo(source);
    }

    // ------------------------------------------------------------------------------------------------ spawning and hatching

    @Override
    public SpawnGroupData finalizeSpawn(ServerLevelAccessor level, DifficultyInstance difficulty, MobSpawnType reason,
                                        @Nullable SpawnGroupData data) {
        home = blockPosition();
        setPersistenceRequired();
        if (data == null) {
            data = new AgeableMobGroupData(false);   // no babies from natural spawns
        }
        return super.finalizeSpawn(level, difficulty, reason, data);
    }

    /** A new chick in the nest at `nest`, raised by `by` (who put the egg in) or wild (null). */
    public void hatchIn(BlockPos nest, @Nullable UUID by) {
        setAge(BABY_AGE);
        setNest(nest);
        raisedBy = by;
        hunger = HUNGRY_AFTER / 2;
        task = Task.CHICK;
        setMode(GROUND);
    }

    public static boolean checkSpawnRules(EntityType<EagleEntity> type, ServerLevelAccessor level, MobSpawnType reason,
                                          BlockPos pos, RandomSource random) {
        BlockState below = level.getBlockState(pos.below());
        return (below.isSolid() || below.is(net.minecraft.tags.BlockTags.LEAVES)) && level.canSeeSky(pos)
                && level.getRawBrightness(pos, 0) > 8;
    }

    // ------------------------------------------------------------------------------------------------ feeding and taming

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (!isFood(stack)) {
            return InteractionResult.PASS;
        }
        if (level().isClientSide) {
            return InteractionResult.CONSUME;
        }
        if (isBaby()) {
            feedChick(player);
        } else if (isTame()) {
            if (getHealth() >= getMaxHealth()) {
                return InteractionResult.PASS;
            }
            heal(6f);
            level().broadcastEntityEvent(this, EVENT_FEED);
        } else if (player.getUUID().equals(raisedBy)) {
            if (random.nextInt(TAME_CHANCE) == 0) {
                tame(player);
                task = Task.FOLLOW;
                foeTicks = 0;
                level().broadcastEntityEvent(this, (byte) 7);    // hearts
            } else {
                level().broadcastEntityEvent(this, (byte) 6);    // smoke
            }
        } else {
            level().broadcastEntityEvent(this, (byte) 6);        // a wild eagle won't take food from a stranger
            return InteractionResult.CONSUME;
        }
        usePlayerItem(player, hand, stack);
        playSound(Eagles.EAGLE_FEED, 0.8f, isBaby() ? 1.5f : 1.0f);
        return InteractionResult.SUCCESS;
    }

    /** A meal for a chick (from a player, or null when its mother brings it): it grows a fifth and stops being hungry. */
    public void feedChick(@Nullable Player by) {
        if (!isBaby()) {
            return;
        }
        hunger = 0;
        if (by != null && raisedBy == null) {
            raisedBy = by.getUUID();
        }
        ageUp(GROW_PER_MEAL_SECONDS, true);
        level().broadcastEntityEvent(this, EVENT_EAT);
        setCrying(false);
    }

    @Override
    protected void ageBoundaryReached() {
        super.ageBoundaryReached();
        if (!isBaby() && !level().isClientSide) {   // grown up: no longer tied to the nest it hatched in
            home = nestPos != null ? nestPos : blockPosition();
            nestPos = null;
            task = Task.SOAR;
            taskTicks = 0;
        }
    }

    // ------------------------------------------------------------------------------------------------ nest events

    /** The nest at `pos` was broken by `by`: its mothers are enraged at them (tame eagles never at their owner). */
    public static void enrage(ServerLevel level, BlockPos pos, Player by) {
        for (EagleEntity e : nestEagles(level, pos)) {
            if (!e.isBaby() && !(e.isTame() && e.isOwnedBy(by))) {
                e.setFoe(by, RAGE_TICKS, true);
                e.screech();
            }
        }
    }

    /** A stranger at the nest (the chicks cried, or an egg was taken): the mothers come to drive them off. */
    public static void alert(ServerLevel level, BlockPos pos, LivingEntity stranger) {
        for (EagleEntity e : nestEagles(level, pos)) {
            if (!e.isBaby() && !e.isTame() && !e.isEnraged() && !stranger.getUUID().equals(e.raisedBy)) {
                e.setFoe(stranger, 400, false);
                e.screech();
            }
        }
    }

    /** The nest is gone: its eagles have no nest any more (they keep the spot as home). */
    public static void nestGone(ServerLevel level, BlockPos pos) {
        for (EagleEntity e : nestEagles(level, pos)) {
            e.nestPos = null;
            if (e.mode() == SIT) {
                e.setMode(FLY);
            }
        }
    }

    static List<EagleEntity> nestEagles(ServerLevel level, BlockPos pos) {
        return level.getEntitiesOfClass(EagleEntity.class, new AABB(pos).inflate(64.0), e -> pos.equals(e.nestPos));
    }

    void setFoe(LivingEntity foe, int ticks, boolean rage) {
        foeId = foe.getUUID();
        foeTicks = ticks;
        enraged = rage;
        divePhase = 0;
        task = Task.DEFEND;
        if (isPassenger()) {
            stopRiding();
        }
    }

    // ------------------------------------------------------------------------------------------------ the whistle

    /**
     * The owner whistled at `target` (null: at nothing). Every tame eagle of theirs within 128 blocks takes the command:
     * fetch a dropped item, attack a living target they may attack, or (anything else) come back.
     */
    public static void command(ServerPlayer owner, @Nullable Entity target) {
        ServerLevel level = owner.serverLevel();
        List<EagleEntity> eagles = level.getEntitiesOfClass(EagleEntity.class, owner.getBoundingBox().inflate(128.0),
                e -> e.isTame() && e.isOwnedBy(owner) && !e.isBaby());
        for (EagleEntity e : eagles) {
            e.obey(owner, target);
        }
    }

    void obey(Player owner, @Nullable Entity target) {
        if (target instanceof ItemEntity item) {
            commandTarget = item.getUUID();
            commandTicks = COMMAND_TICKS;
            task = Task.FETCH;
        } else if (target instanceof LivingEntity living && mayAttackFor(owner, living)) {
            commandTarget = living.getUUID();
            commandTicks = COMMAND_TICKS;
            task = Task.ATTACK;
            divePhase = 0;
            screech();
        } else {
            commandTarget = null;
            commandTicks = 0;
            task = Task.FOLLOW;
            return;
        }
        if (isPassenger()) {
            stopRiding();
            setDeltaMovement(owner.getLookAngle().scale(0.6).add(0, 0.35, 0));
        }
        setMode(FLY);
    }

    /** Whether a tame eagle may attack `t` for `owner`: never the owner, their pets, their allies, or players PvP spares. */
    public static boolean mayAttackFor(Player owner, LivingEntity t) {
        if (t == owner || !t.isAlive() || t.isSpectator()) {
            return false;
        }
        if (t instanceof OwnableEntity pet && owner.getUUID().equals(pet.getOwnerUUID())) {
            return false;
        }
        if (t.isAlliedTo(owner)) {
            return false;
        }
        if (t instanceof Player other) {
            return owner.canHarmPlayer(other) && !other.isCreative();
        }
        return true;
    }

    // ------------------------------------------------------------------------------------------------ ticking

    @Override
    public void tick() {
        super.tick();
        if (level().isClientSide) {
            clientAnimations();
        }
    }

    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        if (isBaby()) {
            chickStep();
            return;
        }
        if (diveCooldown > 0) {
            diveCooldown--;
        }
        if (foeTicks > 0 && --foeTicks == 0) {
            enraged = false;
            foeId = null;
        }
        if (commandTicks > 0 && --commandTicks == 0) {
            commandTarget = null;
        }
        if (--moltTimer <= 0) {   // eagles molt: now and then a feather drifts down
            moltTimer = 6000 + random.nextInt(6000);
            spawnAtLocation(Eagles.EAGLE_FEATHER);
        }
        taskTicks--;
        if (isTame()) {
            tameStep();
        } else {
            wildStep();
        }
    }

    // ---- chicks

    private void chickStep() {
        task = Task.CHICK;
        hunger++;
        if (cryTicks > 0 && --cryTicks == 0) {
            setCrying(false);
        }
        if (mode() != GROUND) {
            setMode(GROUND);
        }
        if (tickCount % 20 != 0) {
            return;
        }
        if (nestPos != null && level().isLoaded(nestPos) && !(level().getBlockState(nestPos).getBlock() instanceof EagleNestBlock)) {
            nestPos = null;
        }
        if (alarmCooldown > 0) {
            alarmCooldown--;
        }
        Player near = level().getNearestPlayer(getX(), getY(), getZ(), ALARM_RANGE, EntitySelector.NO_SPECTATORS);
        if (near != null && alarmCooldown == 0 && !isFamiliar(near)) {
            alarm(near);
        } else if (isHungry() && random.nextInt(3) == 0) {
            cry();
        }
    }

    /** The chick saw a stranger: it cries at once and calls its mother. */
    public void alarm(Player stranger) {
        cry();
        alarmCooldown = 5;
        if (nestPos != null && level() instanceof ServerLevel sl) {
            alert(sl, nestPos, stranger);
        }
    }

    public boolean isFamiliar(Player p) {
        return p.getUUID().equals(raisedBy) || isOwnedBy(p);
    }

    public void cry() {
        setCrying(true);
        cryTicks = 24;
        playSound(Eagles.CHICK_CRY, 1.0f, 0.9f + random.nextFloat() * 0.25f);
    }

    void setCrying(boolean c) {
        entityData.set(DATA_CRYING, c);
    }

    // ---- wild adults

    private void wildStep() {
        LivingEntity foe = resolve(foe()) instanceof LivingEntity l && l.isAlive() && validFoe(l) ? l : null;
        if (foe == null && foeTicks > 0) {
            foeTicks = 0;
            enraged = false;
        }
        if (foe != null) {
            task = Task.DEFEND;
            if (enraged || distanceToSqr(foe) < 48 * 48) {
                dive(foe, enraged ? RAGE_STRIKE : DEFEND_STRIKE, enraged ? 1.4 : 0.9, enraged ? RAGE_DIVE_COOLDOWN : DEFEND_DIVE_COOLDOWN);
                return;
            }
            foeTicks = 0;   // it got away
        }
        if (task == Task.DEFEND) {
            task = Task.SOAR;
            taskTicks = 0;
        }
        if (!carried().isEmpty() && task != Task.BRING_FOOD) {
            task = Task.BRING_FOOD;
        }
        // guard the nest: a hostile mob close to it is driven off
        if (nestPos != null && tickCount % 20 == 0 && distanceToSqr(Vec3.atCenterOf(nestPos)) < 40 * 40) {
            List<LivingEntity> threats = level().getEntitiesOfClass(LivingEntity.class, new AABB(nestPos).inflate(GUARD_RANGE),
                    e -> e instanceof Enemy && e.isAlive());
            if (!threats.isEmpty()) {
                setFoe(threats.get(0), 400, false);
                return;
            }
        }
        switch (task) {
            case HUNT -> hunt();
            case BRING_FOOD -> bringFood();
            case BROOD -> brood();
            default -> {
                soar(homeCentre(), 12.0, 16.0, 0.45);
                if (taskTicks <= 0) {
                    chooseWildTask();
                }
            }
        }
    }

    private void chooseWildTask() {
        boolean eggs = nestPos != null && level().getBlockState(nestPos).getBlock() instanceof EagleNestBlock
                && level().getBlockState(nestPos).getValue(EagleNestBlock.EGGS) > 0;
        boolean hungryChicks = nestPos != null && !level().getEntitiesOfClass(EagleEntity.class, new AABB(nestPos).inflate(3.0),
                e -> e.isBaby() && e.isHungry()).isEmpty();
        float r = random.nextFloat();
        if (hungryChicks || r < 0.3f) {
            task = Task.HUNT;
            taskTicks = 900;
        } else if (eggs && r < 0.75f) {
            task = Task.BROOD;
            taskTicks = 1200 + random.nextInt(1200);
        } else {
            task = Task.SOAR;
            taskTicks = 600 + random.nextInt(600);
        }
    }

    /** Where it circles: over the nest or its home, else where it is. */
    private Vec3 homeCentre() {
        BlockPos h = nestPos != null ? nestPos : home != null ? home : blockPosition();
        return Vec3.atBottomCenterOf(h);
    }

    private void hunt() {
        LivingEntity prey = resolve(commandTarget) instanceof LivingEntity l && l.isAlive() ? l : null;
        if (prey == null && tickCount % 20 == 0) {
            List<LivingEntity> found = level().getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(28.0, 40.0, 28.0),
                    e -> (e instanceof Rabbit || e instanceof Chicken) && e.isAlive());
            if (!found.isEmpty()) {
                prey = found.get(random.nextInt(found.size()));
                commandTarget = prey.getUUID();
            }
        }
        if (prey == null) {
            commandTarget = null;
            soar(homeCentre(), 16.0, 14.0, 0.5);
            if (taskTicks <= 0) {
                chooseWildTask();
            }
            return;
        }
        dive(prey, 1000f, 0.0, 20);
    }

    private void bringFood() {
        if (nestPos == null || !(level().getBlockState(nestPos).getBlock() instanceof EagleNestBlock)) {
            eatCarried();
            return;
        }
        Vec3 seat = seat(nestPos);
        if (distanceToSqr(seat) < 1.2) {
            settle(seat);
            List<EagleEntity> chicks = level().getEntitiesOfClass(EagleEntity.class, new AABB(nestPos).inflate(2.5),
                    e -> e.isBaby() && nestPos.equals(e.nestPos));
            if (chicks.isEmpty()) {
                eatCarried();
            } else {
                for (EagleEntity c : chicks) {
                    c.feedChick(null);
                }
                setCarried(ItemStack.EMPTY);
                level().broadcastEntityEvent(this, EVENT_FEED);
                playSound(Eagles.EAGLE_FEED, 0.8f, 1.0f);
            }
            task = Task.BROOD;
            taskTicks = 600 + random.nextInt(600);
            return;
        }
        approach(seat, 0.6);
    }

    private void eatCarried() {
        if (!carried().isEmpty()) {
            heal(4f);
            setCarried(ItemStack.EMPTY);
            level().broadcastEntityEvent(this, EVENT_MANTLE);   // mantles over its kill, then tears at it
        }
        task = Task.SOAR;
        taskTicks = 400;
    }

    private void brood() {
        if (nestPos == null || !(level().getBlockState(nestPos).getBlock() instanceof EagleNestBlock)) {
            task = Task.SOAR;
            setMode(FLY);
            return;
        }
        Vec3 seat = seat(nestPos);
        if (mode() == SIT || distanceToSqr(seat) < 1.2) {
            settle(seat);
            if (taskTicks <= 0) {
                takeOff();
                chooseWildTask();
            }
            return;
        }
        approach(seat, 0.55);
    }

    /** Sits down on its nest's eggs at once (a mother placed with her nest) for `ticks`. */
    public void startBrooding(int ticks) {
        task = Task.BROOD;
        taskTicks = ticks;
        if (nestPos != null) {
            settle(seat(nestPos));
        }
    }

    /** A wild adult goes hunting `prey` at once (a rabbit or chicken: its usual hunt picks one at random). */
    public void startHunt(LivingEntity prey) {
        task = Task.HUNT;
        taskTicks = 900;
        commandTarget = prey.getUUID();
        divePhase = 0;
    }

    /** Where an eagle sits in the nest: its floor, centred. */
    public static Vec3 seat(BlockPos nest) {
        return Vec3.atBottomCenterOf(nest).add(0, EagleNestBlock.FLOOR, 0);
    }

    /** Lands exactly on `at` and stays (sitting in the nest). */
    private void settle(Vec3 at) {
        setMode(SIT);
        setDeltaMovement(Vec3.ZERO);
        setPos(at.x, at.y, at.z);
    }

    private void takeOff() {
        setMode(FLY);
        setDeltaMovement(getLookAngle().scale(0.3).add(0, 0.45, 0));
    }

    // ---- tame adults

    private void tameStep() {
        Player owner = getOwner() instanceof Player p && p.isAlive() && p.level() == level() ? p : null;
        if (owner == null) {
            if (isPassenger()) {
                stopRiding();
            }
            soar(homeCentre(), 10.0, 12.0, 0.4);
            return;
        }
        if (task == Task.ATTACK) {
            LivingEntity t = resolve(commandTarget()) instanceof LivingEntity l && l.isAlive() ? l : null;
            if (t != null && mayAttackFor(owner, t) && distanceToSqr(t) < 96 * 96) {
                dive(t, TAME_STRIKE, 1.2, TAME_DIVE_COOLDOWN);
                return;
            }
            task = Task.FOLLOW;
            commandTarget = null;
        }
        if (task == Task.FETCH) {
            fetch(owner);
            return;
        }
        // a wild-style defence of its owner is not wanted: it only attacks when whistled at a target
        if (distanceToSqr(owner) > 64 * 64) {   // far behind: catch up
            Vec3 at = owner.position().add(0, 6, 0);
            moveTo(at.x, at.y, at.z, getYRot(), 0f);
            setDeltaMovement(Vec3.ZERO);
        }
        if (FalconersGloveItem.holds(owner)) {
            task = Task.PERCH;
            perchOn(owner);
        } else {
            task = Task.FOLLOW;
            if (isPassenger()) {
                stopRiding();
                setDeltaMovement(new Vec3(0, 0.4, 0));
            }
            soar(owner.position(), 5.0, 7.0, 0.45);
        }
    }

    /** Flies to the owner's glove arm and lands on it; once there it rides along (rideTick keeps it on the arm). */
    private void perchOn(Player owner) {
        HumanoidArm arm = gloveArm(owner);
        entityData.set(DATA_ARM, (byte) (arm == null ? 0 : arm == HumanoidArm.RIGHT ? 1 : 2));
        if (getVehicle() == owner) {
            setMode(PERCH);
            return;
        }
        if (isPassenger()) {
            stopRiding();
        }
        Vec3 at = perchPoint(owner, arm == null ? HumanoidArm.RIGHT : arm);
        if (distanceToSqr(at) < 2.0 || distanceToSqr(at) < 6.0 && tickCount % 4 == 0) {
            if (owner.getPassengers().stream().noneMatch(e -> e instanceof EagleEntity)) {
                startRiding(owner, true);
                setMode(PERCH);
                setDeltaMovement(Vec3.ZERO);
                syncRider(owner);
                return;
            }
            soar(owner.position(), 4.0, 6.0, 0.45);   // another eagle is on the glove
            return;
        }
        approach(at, 0.7);
    }

    /** Which arm the glove is on (main hand first), or null if `e` holds none. */
    @Nullable
    public static HumanoidArm gloveArm(LivingEntity e) {
        if (e.getMainHandItem().is(Eagles.FALCONERS_GLOVE)) {
            return e.getMainArm();
        }
        if (e.getOffhandItem().is(Eagles.FALCONERS_GLOVE)) {
            return e.getMainArm().getOpposite();
        }
        return null;
    }

    /**
     * The glove arm's pose (radians, mixin.client.eagle.GloveArmPoseMixin): held out level in front of the shoulder,
     * the forearm's front (the gauntlet's pad) up, turned a little outward so the eagle stands clear of the head.
     */
    public static final float ARM_PITCH = 1.5f, ARM_YAW = 0.2f;
    /**
     * The top of the gauntlet's pad, where the eagle's feet are, in the right arm's own frame (vanilla model px: x
     * across, y down the arm from the shoulder pivot, -z the arm's front); the left arm's is mirrored in x. The
     * gauntlet (winterworks_eagle_art.py) has it at item px (8, 9.5, 10.25).
     */
    public static final float PAD_X = -1f, PAD_Y = 7.75f, PAD_Z = -3.5f;
    /** A perched eagle's size on the glove (its renderer's scale there; WORLD_SCALE in the world). */
    public static final float ARM_SCALE = 0.55f;
    /** The adult's size in the world: about 3 blocks of wingspan soaring, 1.2 blocks tall perched. */
    public static final float WORLD_SCALE = 0.78f;

    /**
     * Where a perched eagle's feet are: on the gauntlet's pad, worked out the way the player model poses the arm
     * (pivot 5 px out and 22 px up, 3.2 px lower and the whole model 2 px lower when sneaking; the pose above; the
     * model drawn at 15/16). The client draws the eagle at the arm itself (client.eagle.GlovePerchLayer); this keeps
     * the entity (its hitbox and sounds) in the same place.
     */
    public static Vec3 perchPoint(Player p, HumanoidArm arm) {
        float s = arm == HumanoidArm.RIGHT ? 1f : -1f;   // the right arm is on the model's -x side
        float a = -ARM_PITCH, b = s * ARM_YAW;
        double lx = s * PAD_X, ly = PAD_Y, lz = PAD_Z;
        double y1 = ly * Mth.cos(a) - lz * Mth.sin(a), z1 = ly * Mth.sin(a) + lz * Mth.cos(a);   // xRot, then yRot
        double x2 = lx * Mth.cos(b) + z1 * Mth.sin(b), z2 = -lx * Mth.sin(b) + z1 * Mth.cos(b);
        boolean crouch = p.isCrouching();
        double mx = -5.0 * s + x2, my = (crouch ? 5.2 : 2.0) + y1;   // model px, y down from the neck
        double k = p.getScale() * 0.9375 / 16.0;
        double up = (24.016 - my) * k - (crouch ? p.getScale() * 2.0 / 16.0 : 0.0), right = -mx * k, forward = -z2 * k;
        float yaw = p.yBodyRot * Mth.DEG_TO_RAD;
        Vec3 fwd = new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw)), rightDir = new Vec3(-Mth.cos(yaw), 0, -Mth.sin(yaw));
        return p.position().add(fwd.scale(forward)).add(rightDir.scale(right)).add(0, up, 0);
    }

    @Override
    public void rideTick() {
        super.rideTick();
        if (getVehicle() instanceof Player p) {
            HumanoidArm arm = perchArm();
            Vec3 at = perchPoint(p, arm == null ? HumanoidArm.RIGHT : arm);
            setPos(at.x, at.y, at.z);
            setYRot(p.yBodyRot);
            yBodyRot = p.yBodyRot;
            setDeltaMovement(Vec3.ZERO);
            if (!level().isClientSide && (!isTame() || !isOwnedBy(p) || !FalconersGloveItem.holds(p))) {
                stopRiding();
                setMode(FLY);
                setDeltaMovement(new Vec3(0, 0.4, 0));
            }
        }
    }

    /**
     * Vanilla sends a vehicle's passenger list only to the players watching it, never to a player who is the vehicle:
     * the owner's own client has to be told the eagle is on (or off) their arm.
     */
    private static void syncRider(Entity vehicle) {
        if (vehicle instanceof ServerPlayer sp) {
            sp.connection.send(new ClientboundSetPassengersPacket(sp));
        }
    }

    @Override
    public void stopRiding() {
        Entity vehicle = getVehicle();
        super.stopRiding();
        if (vehicle != null && !level().isClientSide) {
            syncRider(vehicle);
        }
        if (!level().isClientSide) {
            entityData.set(DATA_ARM, (byte) 0);
            if (mode() == PERCH) {
                setMode(FLY);
            }
        }
    }

    private void fetch(Player owner) {
        if (carried().isEmpty()) {
            ItemEntity item = resolve(commandTarget()) instanceof ItemEntity i && i.isAlive() ? i : null;
            if (item == null) {
                task = Task.FOLLOW;
                commandTarget = null;
                return;
            }
            if (getBoundingBox().inflate(0.6).intersects(item.getBoundingBox())) {
                setCarried(item.getItem().copy());
                item.discard();
                playSound(Eagles.EAGLE_FLAP, 0.8f, 1.2f);
                return;
            }
            approach(item.position().add(0, 0.2, 0), 0.8);
            return;
        }
        Vec3 to = owner.position().add(0, 1.6, 0);
        if (distanceToSqr(to) < 2.5 * 2.5) {
            ItemStack s = carried().copy();
            setCarried(ItemStack.EMPTY);
            if (!owner.getInventory().add(s)) {
                owner.drop(s, false);
            }
            playSound(Eagles.EAGLE_AMBIENT, 0.6f, 1.2f);
            task = Task.FOLLOW;
            commandTarget = null;
            commandTicks = 0;
            return;
        }
        approach(to, 0.8);
    }

    // ------------------------------------------------------------------------------------------------ flight

    /** Circles `centre` at `radius`, `alt` blocks above the ground under the centre. */
    private void soar(Vec3 centre, double radius, double alt, double speed) {
        if (isPassenger()) {
            return;
        }
        setMode(FLY);
        orbit += speed / radius;
        double ground = level().getHeight(Heightmap.Types.MOTION_BLOCKING, Mth.floor(centre.x), Mth.floor(centre.z));
        double y = Math.max(ground, centre.y) + alt + 2.0 * Math.sin(orbit * 0.5);
        Vec3 p = new Vec3(centre.x + Math.cos(orbit) * radius, y, centre.z + Math.sin(orbit) * radius);
        steer(p, speed, 0.08);
    }

    /** Flies straight at `to` (slowing as it arrives). */
    private void approach(Vec3 to, double speed) {
        if (mode() == SIT) {
            takeOff();
        }
        setMode(FLY);
        steer(to, speed, 0.15);
    }

    private void steer(Vec3 to, double speed, double agility) {
        Vec3 d = to.subtract(position());
        double len = d.length();
        double s = Math.min(speed, len * 0.35 + 0.04);
        Vec3 want = len < 1e-4 ? Vec3.ZERO : d.scale(s / len);
        Vec3 v = getDeltaMovement();
        setDeltaMovement(v.add(want.subtract(v).scale(agility)));
        faceVelocity();
    }

    private void faceVelocity() {
        Vec3 v = getDeltaMovement();
        double h = v.horizontalDistance();
        if (h > 0.02) {
            float yaw = (float) (Mth.atan2(v.z, v.x) * Mth.RAD_TO_DEG) - 90f;
            setYRot(Mth.approachDegrees(getYRot(), yaw, 25f));
            yBodyRot = getYRot();
            yHeadRot = getYRot();
        }
    }

    /**
     * One step of a diving attack on `t`: climb to a point above and behind it, stoop at it (fast and steered all the
     * way down), strike (damage, knockback: prey is taken), then climb out and wait `cooldown` ticks before the next.
     */
    private void dive(LivingEntity t, float damage, double knock, int cooldown) {
        phaseTicks++;
        Vec3 tc = t.position().add(0, t.getBbHeight() * 0.5, 0);
        switch (divePhase) {
            case 0 -> {   // climb into position above it
                Vec3 away = position().subtract(tc).multiply(1, 0, 1);
                away = away.lengthSqr() < 1e-4 ? new Vec3(1, 0, 0) : away.normalize();
                Vec3 above = tc.add(away.scale(7.0)).add(0, 8.0, 0);
                setMode(FLY);
                steer(above, 0.75, 0.14);
                double dy = getY() - tc.y;
                if (diveCooldown == 0 && dy > 4.0 && position().distanceTo(above) < 5.0) {
                    divePhase = 1;
                    phaseTicks = 0;
                    playSound(Eagles.EAGLE_DIVE, 1.6f, 1.0f);
                    screech();
                }
            }
            case 1 -> {   // the stoop
                setMode(STOOP);
                Vec3 d = tc.subtract(position());
                double speed = Math.min(1.9, 0.9 + phaseTicks * 0.12);
                Vec3 v = getDeltaMovement();
                setDeltaMovement(v.add(d.normalize().scale(speed).subtract(v).scale(0.55)));
                faceVelocity();
                if (getBoundingBox().inflate(0.7).intersects(t.getBoundingBox())) {
                    strike(t, damage, knock);
                    divePhase = 2;
                    phaseTicks = 0;
                    diveCooldown = cooldown;
                } else if (phaseTicks > 50 || getY() < t.getY() - 1.5 || onGround()) {
                    divePhase = 2;   // missed: pull out and go round again
                    phaseTicks = 0;
                    diveCooldown = cooldown / 2;
                }
            }
            default -> {   // climb out
                setMode(FLY);
                Vec3 v = getDeltaMovement();
                setDeltaMovement(new Vec3(v.x * 0.9, Math.min(0.6, v.y + 0.12), v.z * 0.9));
                faceVelocity();
                if (phaseTicks > 14) {
                    divePhase = 0;
                    phaseTicks = 0;
                }
            }
        }
    }

    private void strike(LivingEntity t, float damage, double knock) {
        level().broadcastEntityEvent(this, EVENT_STRIKE);
        if (t instanceof Rabbit || t instanceof Chicken) {   // prey: taken in the talons
            ItemStack catchOf = new ItemStack(t instanceof Rabbit ? Items.RABBIT : Items.CHICKEN);
            if (level() instanceof ServerLevel sl) {
                sl.sendParticles(ParticleTypes.POOF, t.getX(), t.getY() + 0.3, t.getZ(), 8, 0.2, 0.2, 0.2, 0.02);
            }
            t.discard();
            setCarried(catchOf);
            commandTarget = null;
            task = isTame() ? Task.FOLLOW : Task.BRING_FOOD;
            return;
        }
        Vec3 v = getDeltaMovement();
        if (t.hurt(damageSources().mobAttack(this), damage) && knock > 0) {
            t.knockback(knock, -v.x, -v.z);
            t.hurtMarked = true;
        }
    }

    public void screech() {
        level().broadcastEntityEvent(this, EVENT_SCREECH);
        playSound(Eagles.EAGLE_SCREECH, 2.0f, 0.95f + random.nextFloat() * 0.1f);
    }

    @Override
    public void travel(Vec3 input) {
        if (isPassenger()) {
            return;
        }
        if (mode() == SIT) {
            setDeltaMovement(Vec3.ZERO);
            return;
        }
        if (isFlying()) {
            move(MoverType.SELF, getDeltaMovement());
            if (horizontalCollision) {
                setDeltaMovement(getDeltaMovement().add(0, 0.15, 0));
            }
            calculateEntityAnimation(true);
            return;
        }
        super.travel(input);
    }

    // ------------------------------------------------------------------------------------------------ helpers

    @Nullable
    private Entity resolve(@Nullable UUID id) {
        return id != null && level() instanceof ServerLevel sl ? sl.getEntity(id) : null;
    }

    private boolean validFoe(LivingEntity l) {
        if (l instanceof Player p) {
            return !p.isCreative() && !p.isSpectator() && !p.getUUID().equals(raisedBy);
        }
        return !(l instanceof EagleEntity);
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean hurt = super.hurt(source, amount);
        if (hurt && !level().isClientSide && !isBaby() && source.getEntity() instanceof LivingEntity attacker && attacker != this
                && !(isTame() && isOwnedBy(attacker))) {
            if (isTame()) {
                if (getOwner() instanceof Player owner && mayAttackFor(owner, attacker)) {   // a tame eagle hits back
                    commandTarget = attacker.getUUID();
                    commandTicks = 200;
                    task = Task.ATTACK;
                }
            } else if (!isEnraged()) {
                setFoe(attacker, 400, false);
            }
        }
        return hurt;
    }

    @Override
    protected void dropCustomDeathLoot(ServerLevel level, DamageSource source, boolean recent) {
        super.dropCustomDeathLoot(level, source, recent);
        if (!carried().isEmpty()) {
            spawnAtLocation(carried().copy());
            setCarried(ItemStack.EMPTY);
        }
    }

    // ------------------------------------------------------------------------------------------------ sounds

    @Override
    protected SoundEvent getAmbientSound() {
        if (isBaby()) {
            return isHungry() ? null : Eagles.CHICK_AMBIENT;
        }
        return isPassenger() || random.nextInt(3) != 0 ? null : Eagles.EAGLE_AMBIENT;
    }

    @Override
    public int getAmbientSoundInterval() {
        return isBaby() ? 200 : 300;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return isBaby() ? Eagles.CHICK_CRY : Eagles.EAGLE_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return Eagles.EAGLE_DEATH;
    }

    @Override
    protected float getSoundVolume() {
        return isBaby() ? 0.7f : 1.6f;
    }

    // ------------------------------------------------------------------------------------------------ client animation

    @Override
    public void handleEntityEvent(byte id) {
        switch (id) {
            case EVENT_STRIKE -> strikeState.start(tickCount);
            case EVENT_FEED -> feedState.start(tickCount);
            case EVENT_SCREECH -> screechState.start(tickCount);
            case EVENT_MANTLE -> mantleState.start(tickCount);
            case EVENT_EAT -> eatState.start(tickCount);
            default -> super.handleEntityEvent(id);
        }
    }

    private void clientAnimations() {
        byte m = mode();
        boolean still = m == GROUND || m == PERCH;
        idleState.animateWhen(still || m == SIT, tickCount);
        if (still && !isBaby()) {
            if (--preenCooldown <= 0) {
                preenCooldown = 300 + random.nextInt(400);
                preenState.start(tickCount);
            }
        } else {
            preenState.stop();
        }
        cryState.animateWhen(isBaby() && isCrying(), tickCount);
        sleepState.animateWhen(isBaby() && !isCrying() && level().isNight(), tickCount);
        if (!isBaby() && (m == FLY || m == STOOP) && tickCount % 9 == 0 && flapBlend > 0.5f) {
            level().playLocalSound(getX(), getY(), getZ(), Eagles.EAGLE_FLAP, SoundSource.NEUTRAL, 0.35f, 0.9f + random.nextFloat() * 0.2f, false);
        }
    }

    // ------------------------------------------------------------------------------------------------ saving

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (nestPos != null) {
            tag.putLong("Nest", nestPos.asLong());
        }
        if (home != null) {
            tag.putLong("Home", home.asLong());
        }
        if (raisedBy != null) {
            tag.putUUID("RaisedBy", raisedBy);
        }
        if (foeTicks > 0 && foeId != null) {
            tag.putUUID("Foe", foeId);
            tag.putInt("FoeTicks", foeTicks);
            tag.putBoolean("Enraged", enraged);
        }
        tag.putInt("Hunger", hunger);
        tag.putInt("Molt", moltTimer);
        tag.putBoolean("Sitting", mode() == SIT);
        if (!carried().isEmpty()) {
            tag.put("Carried", carried().save(registryAccess()));
        }
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        nestPos = tag.contains("Nest") ? BlockPos.of(tag.getLong("Nest")) : null;
        home = tag.contains("Home") ? BlockPos.of(tag.getLong("Home")) : null;
        raisedBy = tag.hasUUID("RaisedBy") ? tag.getUUID("RaisedBy") : null;
        if (tag.hasUUID("Foe")) {
            foeId = tag.getUUID("Foe");
            foeTicks = tag.getInt("FoeTicks");
            enraged = tag.getBoolean("Enraged");
        }
        hunger = tag.getInt("Hunger");
        moltTimer = tag.contains("Molt") ? tag.getInt("Molt") : 6000;
        setCarried(tag.contains("Carried") ? ItemStack.parse(registryAccess(), tag.get("Carried")).orElse(ItemStack.EMPTY) : ItemStack.EMPTY);
        if (isBaby()) {
            task = Task.CHICK;
        } else if (isTame()) {
            task = Task.FOLLOW;
        } else if (tag.getBoolean("Sitting") && nestPos != null) {
            task = Task.BROOD;
            taskTicks = 600;
            setMode(SIT);
        }
    }
}
