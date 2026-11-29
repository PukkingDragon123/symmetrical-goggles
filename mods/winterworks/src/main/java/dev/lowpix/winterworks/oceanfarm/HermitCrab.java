package dev.lowpix.winterworks.oceanfarm;

import dev.lowpix.winterworks.registry.OceanFarmBlocks;
import dev.lowpix.winterworks.registry.OceanFarmEntities;
import dev.lowpix.winterworks.registry.OceanFarmItems;
import dev.lowpix.winterworks.registry.OceanFarmSounds;
import dev.lowpix.winterworks.registry.OceanItems;
import java.util.Optional;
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
import net.minecraft.world.entity.ai.village.poi.PoiManager;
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
 * a nautilus shell, a conch or a turtle-shell scrap), scuttling sideways along beaches and the shallow sea floor (it
 * walks under water and breathes there). Hurt, it pulls into its shell for a few seconds and takes half damage while in
 * it; at night it sleeps in its shell. Every day or two it outgrows its shell and swaps it for another, dropping the
 * old one as Shell Fragments; a Nautilus Shell or a Turtle Shell Shard given to it is taken at once. Bred with seagrass.
 * <p>
 * Tamed with kelp (one in three), it is a farm helper: it takes the nearest free Crab Burrow within 16 blocks as its
 * home, and then gathers dropped seeds, crops, saplings and kelp ({@code #winterworks:hermit_crab_collects}) within
 * {@link #RANGE} blocks of it, one at a time, and carries each to the nearest chest, barrel or hopper within RANGE
 * of home (HermitCrabGoals). Use it with an empty hand to make it sit. With no burrow it follows its owner.
 */
public class HermitCrab extends TamableAnimal {
    public static final int NAUTILUS = 0, CONCH = 1, TURTLE = 2, SHELLS = 3;
    public static final int RANGE = 8;
    /** A grown crab outgrows its shell after this long, plus up to as long again (ticks). */
    public static final int OUTGROW = 24000;
    public static final byte EVENT_SWAP = 90, EVENT_PICK_UP = 91, EVENT_DROP_OFF = 92;
    private static final EntityDataAccessor<Integer> SHELL = SynchedEntityData.defineId(HermitCrab.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Byte> FLAGS = SynchedEntityData.defineId(HermitCrab.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<ItemStack> CARRIED = SynchedEntityData.defineId(HermitCrab.class, EntityDataSerializers.ITEM_STACK);
    private static final byte SLEEPING = 1, HIDING = 2;

    public final AnimationState swapState = new AnimationState(), pickState = new AnimationState(), dropState = new AnimationState();
    /** Client: smoothed 0..1 "in the shell" for the renderer. */
    public float shellBlend, shellBlendO;
    /** Tests and the screenshot harness: never fall asleep. */
    public boolean insomnia;
    @Nullable
    private BlockPos home;
    private int outgrow = OUTGROW, hideTicks;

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
        b.define(SHELL, NAUTILUS);
        b.define(FLAGS, (byte) 0);
        b.define(CARRIED, ItemStack.EMPTY);
    }

    // ------------------------------------------------------------------------------------------ state

    public int shell() {
        return Math.floorMod(entityData.get(SHELL), SHELLS);
    }

    public void setShell(int s) {
        entityData.set(SHELL, Math.floorMod(s, SHELLS));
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

    /** It outgrows its shell, or takes the one it is given: drops the old one as Shell Fragments and wears `next`. */
    public void swapShell(int next) {
        if (level().isClientSide) {
            return;
        }
        spawnAtLocation(new ItemStack(OceanFarmItems.SHELL_FRAGMENTS, 1 + random.nextInt(2)), 0.2f);
        setShell(next);
        outgrow = OUTGROW + random.nextInt(OUTGROW);
        level().broadcastEntityEvent(this, EVENT_SWAP);
        playSound(OceanFarmSounds.CRAB_SWAP, 0.8f, 0.9f + random.nextFloat() * 0.3f);
    }

    /** Outgrown: a different shell than the one it wears. */
    public void outgrowShell() {
        swapShell((shell() + 1 + random.nextInt(SHELLS - 1)) % SHELLS);
    }

    private static int randomShell(RandomSource r) {
        int k = r.nextInt(10);
        return k < 4 ? NAUTILUS : k < 8 ? CONCH : TURTLE;
    }

    /** The shell a given item makes: a Nautilus Shell, a Turtle Shell Shard; -1 for anything else. */
    public static int shellFor(ItemStack s) {
        return s.is(Items.NAUTILUS_SHELL) ? NAUTILUS : s.is(OceanItems.TURTLE_SHELL_SHARD) ? TURTLE : -1;
    }

    // ------------------------------------------------------------------------------------------ interaction

    @Override
    public boolean isFood(ItemStack s) {
        return s.is(Items.SEAGRASS);
    }

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        int given = shellFor(stack);
        if (given >= 0 && !isBaby()) {
            if (!level().isClientSide) {
                stack.consume(1, player);
                swapShell(given);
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
            return;
        }
        if (hideTicks > 0 && --hideTicks == 0) {
            setFlag(HIDING, false);
        }
        if (!isBaby() && !inShell() && --outgrow <= 0) {
            outgrowShell();
        }
        if ((tickCount + getId()) % 20 == 0) {
            sleepCheck(!level().isDay() && !insomnia);
        }
        if ((tickCount + getId()) % 100 == 0 && isTame()) {
            homeCheck((ServerLevel) level());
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

    /** A tamed crab finds a free burrow (takes its one place), and forgets a burrow that's gone. */
    private void homeCheck(ServerLevel level) {
        PoiManager poi = level.getPoiManager();
        if (home != null) {
            if (!poi.exists(home, h -> h.is(OceanFarmBlocks.BURROW_POI))) {
                setHome(null);
            }
            return;
        }
        Optional<BlockPos> got = poi.take(h -> h.is(OceanFarmBlocks.BURROW_POI), (h, p) -> true, blockPosition(), 16);
        got.ifPresent(this::setHome);
    }

    @Override
    public void remove(RemovalReason reason) {
        if (!level().isClientSide && home != null && reason.shouldDestroy()) {
            ((ServerLevel) level()).getPoiManager().release(home);
        }
        super.remove(reason);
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

    /** Natural spawns: on sand or gravel at the shore, in the air (lit) or in shallow water (y within a few of sea level). */
    public static boolean checkSpawnRules(EntityType<HermitCrab> type, LevelAccessor level, MobSpawnType reason, BlockPos pos, RandomSource r) {
        if (!level.getBlockState(pos.below()).is(OceanFarmBlocks.CRAB_SPAWNABLE_ON)) {
            return false;
        }
        int sea = level instanceof ServerLevelAccessor s ? s.getLevel().getSeaLevel() : 63;
        if (pos.getY() < sea - 5 || pos.getY() > sea + 4) {
            return false;
        }
        BlockState at = level.getBlockState(pos);
        boolean water = level.getFluidState(pos).is(FluidTags.WATER);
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
