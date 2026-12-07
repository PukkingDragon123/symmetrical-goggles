package dev.lowpix.winterworks.oceanfarm;

import dev.lowpix.winterworks.registry.OceanFarmBlocks;
import dev.lowpix.winterworks.registry.OceanFarmEntities;
import dev.lowpix.winterworks.registry.OceanFarmItems;
import dev.lowpix.winterworks.registry.OceanFarmSounds;
import dev.lowpix.winterworks.registry.OceanItems;
import java.util.List;
import java.util.Set;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.AvoidEntityGoal;
import net.minecraft.world.entity.ai.goal.PanicGoal;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.phys.Vec3;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.AnimationState;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.BreedGoal;
import net.minecraft.world.entity.ai.goal.FollowOwnerGoal;
import net.minecraft.world.entity.ai.goal.FollowParentGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.RandomStrollGoal;
import net.minecraft.world.entity.ai.goal.SitWhenOrderedToGoal;
import net.minecraft.world.entity.ai.goal.TemptGoal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.pathfinder.PathType;
import org.jetbrains.annotations.Nullable;

/**
 * The hermit crab (docs/OCEAN_UPDATE.md section 13): a small, shy beach crab living in a borrowed shell ({@link #SHELL}:
 * a moon shell, a whelk or a green turban; a Nautilus Shell, any block or a Heart of the Sea it is given), scuttling
 * sideways along beaches and the shallow sea floor (it walks under water and breathes there). Hurt, it pulls into its
 * shell for a few seconds and takes half damage while in it; at night it sleeps in its shell. Every day or two it
 * outgrows a sea shell and swaps it for another, dropping the old one as Shell Fragments. Bred with seagrass.
 * <p>
 * <b>Shells.</b> Shears pop it out of its shell: the shell drops (a sea shell as its decoration block, a borrowed
 * block, nautilus or Heart of the Sea as itself) and the naked crab is skittish, fleeing players and panicking when
 * hurt, until it is given a shell or finds one (a shell item lying within {@link #RANGE} blocks, or after
 * {@link #NAKED_FIND} ticks one of its own). Given a sea shell, a Nautilus Shell, a Turtle Shell Shard (a turban), a
 * Heart of the Sea or a block item, it moves in at once ({@link #wear}); the block is drawn on its back.
 * <p>
 * <b>The Heart Crab.</b> In a Heart of the Sea it glows and works as a little conduit: every {@link #HEART_EVERY} ticks
 * it gives Conduit Power to players within 16 blocks who are in water or rain, hurts hostile mobs in the water within 8
 * blocks, and now and then shines a beam of glints toward the nearest sunken treasure (searched rarely and cached).
 * <p>
 * Tamed with kelp (one in three), it is a farm helper: home is the spot where it was tamed, or where its owner last
 * told it to stay (sneak-use with an empty hand), and it gathers dropped seeds, crops, saplings and kelp
 * ({@code #winterworks:hermit_crab_collects}) within {@link #RANGE} blocks of home, one at a time, and carries each to
 * the nearest chest, barrel or hopper within RANGE of home (HermitCrabGoals). Use it with an empty hand to make it sit.
 */
public class HermitCrab extends TamableAnimal {
    /** Shells: the three sea shells (it outgrows these), a nautilus, a block, a Heart of the Sea, none. */
    public static final int MOON = 0, CONCH = 1, TURBAN = 2, NAUTILUS = 3, BLOCK = 4, HEART = 5, NONE = 6, KINDS = 7, SEA_SHELLS = 3;
    /** A naked crab finds a shell of its own after this long (ticks). */
    public static final int NAKED_FIND = 2400;
    /** The Heart Crab's checks run this often (ticks); its treasure beam every BEAM_EVERY. */
    public static final int HEART_EVERY = 40, BEAM_EVERY = 200, CONDUIT_RANGE = 16, HURT_RANGE = 8;
    public static final int RANGE = 8;
    /** A grown crab outgrows its shell after this long, plus up to as long again (ticks). */
    public static final int OUTGROW = 24000;
    public static final byte EVENT_SWAP = 90, EVENT_PICK_UP = 91, EVENT_DROP_OFF = 92;
    private static final EntityDataAccessor<Integer> SHELL = SynchedEntityData.defineId(HermitCrab.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Byte> FLAGS = SynchedEntityData.defineId(HermitCrab.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<ItemStack> CARRIED = SynchedEntityData.defineId(HermitCrab.class, EntityDataSerializers.ITEM_STACK);
    /** The borrowed block (or Heart of the Sea) it wears. */
    private static final EntityDataAccessor<ItemStack> SHELL_ITEM = SynchedEntityData.defineId(HermitCrab.class, EntityDataSerializers.ITEM_STACK);
    private static final byte SLEEPING = 1, HIDING = 2;

    public final AnimationState swapState = new AnimationState(), pickState = new AnimationState(), dropState = new AnimationState();
    /** Client: smoothed 0..1 "in the shell" for the renderer. */
    public float shellBlend, shellBlendO;
    /** Tests and the screenshot harness: never fall asleep. */
    public boolean insomnia;
    @Nullable
    private BlockPos home;
    private int outgrow = OUTGROW, hideTicks, nakedTicks;
    /** The Heart Crab's cached treasure (null: none found) and where it last searched from. */
    @Nullable
    private BlockPos treasure;
    @Nullable
    private BlockPos searchedFrom;

    public HermitCrab(EntityType<? extends HermitCrab> type, Level level) {
        super(type, level);
        setPathfindingMalus(PathType.WATER, 0.0f);
        setPathfindingMalus(PathType.WATER_BORDER, 0.0f);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return TamableAnimal.createMobAttributes().add(Attributes.MAX_HEALTH, 8.0).add(Attributes.MOVEMENT_SPEED, 0.2)
                .add(Attributes.ARMOR, 2.0).add(Attributes.FOLLOW_RANGE, 12.0);
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(0, new HermitCrabGoals.InShell(this));
        goalSelector.addGoal(1, new PanicGoal(this, 1.6) {
            @Override
            public boolean canUse() {
                return isNaked() && super.canUse();
            }
        });
        goalSelector.addGoal(1, new AvoidEntityGoal<>(this, Player.class, 6f, 1.3, 1.6) {
            @Override
            public boolean canUse() {
                return isNaked() && super.canUse();
            }
        });
        goalSelector.addGoal(2, new HermitCrabGoals.FindShell(this));
        goalSelector.addGoal(1, new SitWhenOrderedToGoal(this));
        goalSelector.addGoal(2, new BreedGoal(this, 1.0));
        goalSelector.addGoal(3, new TemptGoal(this, 1.0, s -> s.is(Items.SEAGRASS) || s.is(Items.KELP), false));
        goalSelector.addGoal(4, new HermitCrabGoals.Deliver(this));
        goalSelector.addGoal(5, new HermitCrabGoals.Collect(this));
        goalSelector.addGoal(6, new HermitCrabGoals.GoHome(this));
        goalSelector.addGoal(7, new FollowOwnerGoal(this, 1.0, 6f, 2f) {
            @Override
            public boolean canUse() {
                return home == null && super.canUse();
            }
        });
        goalSelector.addGoal(8, new FollowParentGoal(this, 1.1));
        goalSelector.addGoal(9, new RandomStrollGoal(this, 0.8, 80));
        goalSelector.addGoal(10, new LookAtPlayerGoal(this, Player.class, 6f));
        goalSelector.addGoal(11, new RandomLookAroundGoal(this));
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder b) {
        super.defineSynchedData(b);
        b.define(SHELL, MOON);
        b.define(SHELL_ITEM, ItemStack.EMPTY);
        b.define(FLAGS, (byte) 0);
        b.define(CARRIED, ItemStack.EMPTY);
    }

    // ------------------------------------------------------------------------------------------ state

    public int shell() {
        int s = entityData.get(SHELL);
        return s >= 0 && s < KINDS ? s : MOON;
    }

    /** Wears shell `s` (for BLOCK and HEART use {@link #wear}, which keeps the item). */
    public void setShell(int s) {
        entityData.set(SHELL, s >= 0 && s < KINDS ? s : MOON);
        if (s != BLOCK && s != HEART) {
            entityData.set(SHELL_ITEM, ItemStack.EMPTY);
        }
    }

    /** The borrowed block or Heart of the Sea it wears (empty for the others). */
    public ItemStack shellItem() {
        return entityData.get(SHELL_ITEM);
    }

    public boolean isNaked() {
        return shell() == NONE;
    }

    /** In a Heart of the Sea: the Heart Crab. */
    public boolean isHeart() {
        return shell() == HEART;
    }

    @Nullable
    public BlockPos treasure() {
        return treasure;
    }

    private boolean flag(byte f) {
        return (entityData.get(FLAGS) & f) != 0;
    }

    private void setFlag(byte f, boolean on) {
        byte b = entityData.get(FLAGS);
        entityData.set(FLAGS, (byte) (on ? b | f : b & ~f));
    }

    public boolean isSleeping() {
        return flag(SLEEPING);
    }

    public void setSleeping(boolean on) {
        setFlag(SLEEPING, on);
    }

    public boolean isHiding() {
        return flag(HIDING);
    }

    /** Pulled into its shell: hiding or asleep. */
    public boolean inShell() {
        return isHiding() || isSleeping();
    }

    public void hide(int ticks) {
        if (isNaked()) {   // nothing to hide in: it runs instead (PanicGoal, AvoidEntityGoal)
            return;
        }
        hideTicks = Math.max(hideTicks, ticks);
        if (!isHiding()) {
            setFlag(HIDING, true);
            playSound(OceanFarmSounds.CRAB_HIDE, 0.6f, 1.0f + random.nextFloat() * 0.3f);
        }
        navigation.stop();
    }

    public ItemStack carried() {
        return entityData.get(CARRIED);
    }

    public void setCarried(ItemStack s) {
        entityData.set(CARRIED, s.copy());
    }

    @Nullable
    public BlockPos home() {
        return home;
    }

    public void setHome(@Nullable BlockPos pos) {
        home = pos == null ? null : pos.immutable();
        if (home == null) {
            clearRestriction();
        } else {
            restrictTo(home, RANGE + 2);
        }
    }

    public int outgrowIn() {
        return outgrow;
    }

    public void setOutgrow(int ticks) {
        outgrow = ticks;
    }

    /** The goals it is running now (for test reports). */
    public String runningGoals() {
        return goalSelector.getAvailableGoals().stream().filter(g -> g.isRunning()).map(g -> g.getGoal().getClass().getSimpleName()).toList().toString();
    }

    /** Ready to work: tamed, a home, awake, not sitting, grown up. */
    public boolean canWork() {
        return isTame() && home != null && !isOrderedToSit() && !inShell() && !isBaby() && !isPassenger();
    }

    // ------------------------------------------------------------------------------------------ shells

    /** Moves into shell `next` (with its item for a block or a Heart of the Sea), dropping the one it wears: a sea shell
     * it has outgrown as Shell Fragments, a borrowed block, nautilus or heart as itself. */
    public void wear(int next, ItemStack item) {
        if (level().isClientSide) {
            return;
        }
        int old = shell();
        if (old < SEA_SHELLS) {
            spawnAtLocation(new ItemStack(OceanFarmItems.SHELL_FRAGMENTS, 1 + random.nextInt(2)), 0.2f);
        } else if (old != NONE) {
            spawnAtLocation(shellDrop(), 0.3f);
        }
        setShell(next);
        if (next == BLOCK || next == HEART) {
            entityData.set(SHELL_ITEM, item.copyWithCount(1));
        }
        nakedTicks = 0;
        outgrow = OUTGROW + random.nextInt(OUTGROW);
        level().broadcastEntityEvent(this, EVENT_SWAP);
        playSound(OceanFarmSounds.CRAB_SWAP, 0.8f, 0.9f + random.nextFloat() * 0.3f);
    }

    /** It outgrows its shell, or takes the sea shell it is given (kept for the tests and the harness). */
    public void swapShell(int next) {
        wear(next, next == HEART ? new ItemStack(Items.HEART_OF_THE_SEA) : ItemStack.EMPTY);
    }

    /** Outgrown: a different sea shell than the one it wears (it never outgrows a borrowed one). */
    public void outgrowShell() {
        int s = shell();
        swapShell(s < SEA_SHELLS ? (s + 1 + random.nextInt(SEA_SHELLS - 1)) % SEA_SHELLS : randomShell(random));
    }

    private static int randomShell(RandomSource r) {
        int k = r.nextInt(10);
        return k < 4 ? MOON : k < 8 ? CONCH : TURBAN;
    }

    /** The shell a given item makes: a sea shell block, a Nautilus Shell, a Turtle Shell Shard (a turban), a Heart of the
     * Sea; -1 for anything else. */
    public static int shellFor(ItemStack s) {
        if (s.is(Items.NAUTILUS_SHELL)) {
            return NAUTILUS;
        }
        if (s.is(Items.HEART_OF_THE_SEA)) {
            return HEART;
        }
        if (s.is(OceanItems.TURTLE_SHELL_SHARD) || s.is(OceanFarmBlocks.TURBAN_SHELL.asItem())) {
            return TURBAN;
        }
        return s.is(OceanFarmBlocks.MOON_SHELL.asItem()) ? MOON : s.is(OceanFarmBlocks.CONCH_SHELL.asItem()) ? CONCH : -1;
    }

    /** A block it would wear as a shell: any block item that shows (block models and block-entity looks alike) but its
     * food, kelp and what it collects. */
    public boolean adoptable(ItemStack s) {
        return s.getItem() instanceof BlockItem bi && !bi.getBlock().defaultBlockState().isAir() && !s.is(Items.BARRIER)
                && !s.is(Items.LIGHT) && !s.is(Items.STRUCTURE_VOID) && !s.is(Items.KELP) && !isFood(s) && !s.is(OceanFarmBlocks.CRAB_COLLECTS);
    }

    /** What its shell is as an item: a sea shell's decoration block, the nautilus, the block, the heart; empty if none. */
    public ItemStack shellDrop() {
        return switch (shell()) {
            case MOON -> new ItemStack(OceanFarmBlocks.MOON_SHELL);
            case CONCH -> new ItemStack(OceanFarmBlocks.CONCH_SHELL);
            case TURBAN -> new ItemStack(OceanFarmBlocks.TURBAN_SHELL);
            case NAUTILUS -> new ItemStack(Items.NAUTILUS_SHELL);
            case BLOCK, HEART -> shellItem().copy();
            default -> ItemStack.EMPTY;
        };
    }

    /** Shears pop it out of its shell: the shell drops, and the naked crab runs for it. */
    public boolean shear(@Nullable Player by) {
        if (level().isClientSide || isNaked() || isBaby()) {
            return false;
        }
        ItemStack drop = shellDrop();
        setShell(NONE);
        nakedTicks = 0;
        hideTicks = 0;
        setFlag(HIDING, false);
        setSleeping(false);
        if (!drop.isEmpty()) {
            spawnAtLocation(drop, 0.3f);
        }
        level().broadcastEntityEvent(this, EVENT_SWAP);
        playSound(net.minecraft.sounds.SoundEvents.SHEEP_SHEAR, 0.7f, 1.5f);
        playSound(OceanFarmSounds.CRAB_SWAP, 0.8f, 1.3f);
        if (by != null) {
            setLastHurtByMob(by);   // it bolts
        }
        return true;
    }

    // ------------------------------------------------------------------------------------------ interaction

    @Override
    public boolean isFood(ItemStack s) {
        return s.is(Items.SEAGRASS);
    }

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (stack.is(Items.SHEARS) && !isNaked() && !isBaby()) {
            if (!level().isClientSide && shear(player)) {
                stack.hurtAndBreak(1, player, getSlotForHand(hand));
            }
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        int given = shellFor(stack);
        if (given >= 0 && !isBaby()) {
            if (!level().isClientSide) {
                wear(given, stack);
                stack.consume(1, player);
            }
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        if (adoptable(stack) && !isBaby()) {
            if (!level().isClientSide) {
                wear(BLOCK, stack);
                stack.consume(1, player);
            }
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        if (stack.is(Items.KELP)) {
            if (!isTame()) {
                if (!level().isClientSide) {
                    stack.consume(1, player);
                    playSound(OceanFarmSounds.CRAB_EAT, 0.8f, 1.2f);
                    if (random.nextInt(3) == 0) {
                        tame(player);
                        navigation.stop();
                        setOrderedToSit(false);
                        level().broadcastEntityEvent(this, (byte) 7);
                    } else {
                        level().broadcastEntityEvent(this, (byte) 6);
                    }
                }
                return InteractionResult.sidedSuccess(level().isClientSide);
            }
            if (getHealth() < getMaxHealth()) {
                if (!level().isClientSide) {
                    stack.consume(1, player);
                    heal(2f);
                    playSound(OceanFarmSounds.CRAB_EAT, 0.8f, 1.2f);
                }
                return InteractionResult.sidedSuccess(level().isClientSide);
            }
        }
        if (isTame() && isOwnedBy(player) && stack.isEmpty() && player.isSecondaryUseActive()) {
            if (!level().isClientSide) {
                stayHere();
            }
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        InteractionResult r = super.mobInteract(player, hand);
        if (!r.consumesAction() && isTame() && isOwnedBy(player) && stack.isEmpty()) {
            if (!level().isClientSide) {
                setOrderedToSit(!isOrderedToSit());
                jumping = false;
                navigation.stop();
            }
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        return r;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (inShell() && !source.is(net.minecraft.tags.DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            amount *= 0.5f;
        }
        boolean hurt = super.hurt(source, amount);
        if (hurt && !level().isClientSide && isAlive()) {
            setSleeping(false);
            hide(60 + random.nextInt(40));
        }
        return hurt;
    }

    // ------------------------------------------------------------------------------------------ ticking

    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide) {
            shellBlendO = shellBlend;
            shellBlend += ((inShell() ? 1f : 0f) - shellBlend) * 0.25f;
            if (isHeart() && random.nextInt(6) == 0) {   // the Heart Crab's soft glow
                level().addParticle(isInWater() ? ParticleTypes.NAUTILUS : ParticleTypes.GLOW, getRandomX(0.5), getY() + 0.3 + random.nextDouble() * 0.3,
                        getRandomZ(0.5), 0, 0.02, 0);
            }
            return;
        }
        if (isNaked() && ++nakedTicks >= NAKED_FIND) {   // it finds a shell of its own
            swapShell(randomShell(random));
        }
        if (isHeart() && (tickCount + getId()) % HEART_EVERY == 0) {
            heartPulse((ServerLevel) level());
        }
        if (hideTicks > 0 && --hideTicks == 0) {
            setFlag(HIDING, false);
        }
        if (!isBaby() && !inShell() && shell() < SEA_SHELLS && --outgrow <= 0) {
            outgrowShell();
        }
        if ((tickCount + getId()) % 20 == 0) {
            sleepCheck(!level().isDay() && !insomnia);
        }
        if ((tickCount + getId()) % 100 == 0 && isTame()) {
            homeCheck();
        }
    }

    /** The Heart Crab's work (every HEART_EVERY ticks): Conduit Power for players in water or rain within
     * CONDUIT_RANGE, a sting for hostile mobs in the water within HURT_RANGE, and now and then the treasure beam. Returns
     * how many mobs it hurt. */
    public int heartPulse(ServerLevel level) {
        for (Player p : level.getEntitiesOfClass(Player.class, getBoundingBox().inflate(CONDUIT_RANGE),
                p -> wet(p) && p.distanceToSqr(this) <= CONDUIT_RANGE * CONDUIT_RANGE && !p.isSpectator())) {
            p.addEffect(new MobEffectInstance(MobEffects.CONDUIT_POWER, 260, 0, true, true));
        }
        int hurt = 0;
        if (underwater(this)) {
            List<LivingEntity> foes = level.getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(HURT_RANGE),
                    e -> e instanceof Enemy && e.isAlive() && underwater(e) && e.distanceToSqr(this) <= HURT_RANGE * HURT_RANGE);
            for (LivingEntity e : foes) {
                if (e.hurt(damageSources().indirectMagic(this, this), 4f)) {
                    hurt++;
                    Vec3 a = position().add(0, 0.4, 0), d = e.position().add(0, e.getBbHeight() / 2, 0).subtract(a);
                    for (int i = 1; i <= 8; i++) {
                        Vec3 q = a.add(d.scale(i / 8.0));
                        level.sendParticles(ParticleTypes.NAUTILUS, q.x, q.y, q.z, 1, 0, 0, 0, 0);
                    }
                }
            }
            if (hurt > 0) {
                playSound(net.minecraft.sounds.SoundEvents.CONDUIT_ATTACK_TARGET, 0.6f, 1.4f);
            }
        }
        if ((tickCount + getId()) % BEAM_EVERY < HEART_EVERY) {
            treasureBeam(level);
        }
        return hurt;
    }

    /** In water or rain (its own flag, or the water at its feet or eyes: cheap block reads). */
    private static boolean wet(net.minecraft.world.entity.Entity e) {
        return e.isInWaterOrRain() || underwater(e);
    }

    private static boolean underwater(net.minecraft.world.entity.Entity e) {
        return e.isInWater() || e.level().getFluidState(e.blockPosition()).is(FluidTags.WATER)
                || e.level().getFluidState(BlockPos.containing(e.getEyePosition())).is(FluidTags.WATER);
    }

    /** A beam of glints toward the nearest sunken treasure (TreasureSearch, run again only after the
     * crab moves 64 blocks). */
    public void treasureBeam(ServerLevel level) {
        if (searchedFrom == null || !searchedFrom.closerThan(blockPosition(), TreasureSearch.RESEARCH)) {
            searchedFrom = blockPosition();
            treasure = TreasureSearch.find(level, blockPosition(), Set.of(), TreasureSearch.RADIUS)
                    .map(f -> f.box().getCenter()).orElse(null);
        }
        if (treasure == null) {
            return;
        }
        Vec3 a = position().add(0, 0.5, 0), d = Vec3.atCenterOf(treasure).subtract(a).normalize();
        for (int i = 1; i <= 16; i++) {
            Vec3 q = a.add(d.scale(i * 0.5));
            level.sendParticles(ParticleTypes.GLOW, q.x, q.y, q.z, 1, 0.02, 0.02, 0.02, 0);
        }
    }

    /** Sleeps at night (at home, if it has one), wakes at dawn: checked every second. */
    public void sleepCheck(boolean night) {
        if (isSleeping()) {
            if (!night) {
                setSleeping(false);
            }
            return;
        }
        if (night && !isHiding() && carried().isEmpty() && (home == null || home.closerToCenterThan(position(), 2.5))
                && !isPassenger() && random.nextInt(3) == 0) {
            setSleeping(true);
            navigation.stop();
            playSound(OceanFarmSounds.CRAB_HIDE, 0.4f, 0.8f);
        }
    }

    /** A tamed crab with no home (one tamed before homes were spots) makes its home where it is. */
    private void homeCheck() {
        if (home == null) {
            setHome(blockPosition());
        }
    }

    /** Tamed: home is the spot it was tamed on. */
    @Override
    public void tame(Player player) {
        super.tame(player);
        if (!level().isClientSide) {
            setHome(blockPosition());
        }
    }

    /** Its owner's sneak-use: home is here now, and it gets up and works from here. */
    public void stayHere() {
        setHome(blockPosition());
        setOrderedToSit(false);
        setSleeping(false);
        navigation.stop();
        playSound(OceanFarmSounds.CRAB_EAT, 0.6f, 1.5f);
        level().broadcastEntityEvent(this, (byte) 7);
    }

    @Override
    public void handleEntityEvent(byte id) {
        switch (id) {
            case EVENT_SWAP -> swapState.start(tickCount);
            case EVENT_PICK_UP -> pickState.start(tickCount);
            case EVENT_DROP_OFF -> dropState.start(tickCount);
            default -> super.handleEntityEvent(id);
        }
    }

    @Override
    protected void dropEquipment() {
        super.dropEquipment();
        if (!carried().isEmpty()) {
            spawnAtLocation(carried());
            setCarried(ItemStack.EMPTY);
        }
    }

    // ------------------------------------------------------------------------------------------ spawning, breeding

    @Override
    @Nullable
    public SpawnGroupData finalizeSpawn(ServerLevelAccessor level, DifficultyInstance diff, MobSpawnType reason, @Nullable SpawnGroupData data) {
        setShell(randomShell(random));
        outgrow = OUTGROW + random.nextInt(OUTGROW);
        return super.finalizeSpawn(level, diff, reason, data);
    }

    @Override
    @Nullable
    public AgeableMob getBreedOffspring(ServerLevel level, AgeableMob mate) {
        HermitCrab baby = OceanFarmEntities.HERMIT_CRAB.create(level);
        if (baby != null) {
            baby.setShell(randomShell(random));
            if (isTame()) {
                baby.setOwnerUUID(getOwnerUUID());
                baby.setTame(true, true);
            }
        }
        return baby;
    }

    /** Under water they walk the floor of the shallows down to this many blocks under sea level (warm reefs lie ~y 45-55). */
    public static final int SHALLOWS_DEPTH = 16;

    /**
     * Natural spawns: on sand or gravel at the shore, in the air (lit, up to 4 over sea level and 5 under it) or on the
     * floor of the shallows (down to {@link #SHALLOWS_DEPTH} under sea level: it was 5, deeper than nearly every warm and
     * lukewarm ocean floor, so the ocean spawn entries never found a spot).
     */
    public static boolean checkSpawnRules(EntityType<HermitCrab> type, LevelAccessor level, MobSpawnType reason, BlockPos pos, RandomSource r) {
        if (!level.getBlockState(pos.below()).is(OceanFarmBlocks.CRAB_SPAWNABLE_ON)) {
            return false;
        }
        int sea = level instanceof ServerLevelAccessor s ? s.getLevel().getSeaLevel() : 63;
        BlockState at = level.getBlockState(pos);
        boolean water = level.getFluidState(pos).is(FluidTags.WATER);
        if (pos.getY() < sea - (water ? SHALLOWS_DEPTH : 5) || pos.getY() > sea + 4) {
            return false;
        }
        return water ? at.getCollisionShape(level, pos).isEmpty() : at.isAir() && level.getRawBrightness(pos, 0) > 8;
    }

    @Override
    public boolean checkSpawnObstruction(LevelReader level) {
        return level.isUnobstructed(this);
    }

    @Override
    public float getWalkTargetValue(BlockPos pos, LevelReader level) {
        return level.getBlockState(pos.below()).is(OceanFarmBlocks.CRAB_SPAWNABLE_ON) ? 10f : 0f;
    }

    @Override
    public boolean isPushedByFluid() {
        return false;
    }

    @Override
    public boolean removeWhenFarAway(double d) {
        return false;
    }

    // ------------------------------------------------------------------------------------------ saving

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("Shell", shell());
        if (!shellItem().isEmpty()) {
            tag.put("ShellItem", shellItem().save(registryAccess()));
        }
        tag.putInt("Naked", nakedTicks);
        tag.putInt("Outgrow", outgrow);
        tag.putBoolean("Sleeping", isSleeping());
        if (home != null) {
            tag.putIntArray("Home", new int[]{home.getX(), home.getY(), home.getZ()});
        }
        if (!carried().isEmpty()) {
            tag.put("Carried", carried().save(registryAccess()));
        }
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        setShell(tag.getInt("Shell"));
        if (tag.contains("ShellItem")) {
            entityData.set(SHELL_ITEM, ItemStack.parse(registryAccess(), tag.getCompound("ShellItem")).orElse(ItemStack.EMPTY));
        }
        if ((shell() == BLOCK || shell() == HEART) && shellItem().isEmpty()) {
            setShell(NONE);
        }
        nakedTicks = tag.getInt("Naked");
        outgrow = tag.contains("Outgrow") ? tag.getInt("Outgrow") : OUTGROW;
        setSleeping(tag.getBoolean("Sleeping"));
        int[] h = tag.getIntArray("Home");
        setHome(h.length == 3 ? new BlockPos(h[0], h[1], h[2]) : null);
        setCarried(tag.contains("Carried") ? ItemStack.parse(registryAccess(), tag.getCompound("Carried")).orElse(ItemStack.EMPTY) : ItemStack.EMPTY);
    }

    // ------------------------------------------------------------------------------------------ sounds

    @Override
    protected SoundEvent getAmbientSound() {
        return inShell() ? null : OceanFarmSounds.CRAB_AMBIENT;
    }

    @Override
    public int getAmbientSoundInterval() {
        return 240;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return OceanFarmSounds.CRAB_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return OceanFarmSounds.CRAB_DEATH;
    }

    @Override
    protected void playStepSound(BlockPos pos, BlockState state) {
        playSound(OceanFarmSounds.CRAB_STEP, 0.15f, 1.2f + random.nextFloat() * 0.3f);
    }

    @Override
    protected float getSoundVolume() {
        return 0.5f;
    }
}
