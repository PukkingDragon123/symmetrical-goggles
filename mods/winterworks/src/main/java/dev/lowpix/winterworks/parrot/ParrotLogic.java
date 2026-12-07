package dev.lowpix.winterworks.parrot;

import java.util.Locale;
import java.util.UUID;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.BiomeTags;
import net.minecraft.tags.ItemTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.ai.goal.BreedGoal;
import net.minecraft.world.entity.ai.goal.GoalSelector;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.Parrot;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.phys.AABB;
import org.jetbrains.annotations.Nullable;

/**
 * The parrots' new everyday behaviour (docs/feathers/PARROTS.md): breeds and stats at spawn, breeding and babies, the
 * owner's trust, the alarm scream, shedding feathers and what right-clicking a parrot does. Deliveries are in
 * ParrotPost. Called from mixin.parrot.ParrotMixin.
 */
public final class ParrotLogic {
    /** Spawn odds of a rare colour and of a golden parrot. */
    public static final float RARE_CHANCE = 0.02f, GOLDEN_CHANCE = 0.004f;
    /** A golden x normal pair has a golden baby this often; two golden parents always do. */
    public static final float GOLDEN_FROM_MIXED = 0.10f;
    /** A baby's colour comes from one parent, or (this rarely) mutates to a rare colour. */
    public static final int MUTATION = 40;
    /** A wild golden parrot takes a golden carrot and is tamed one time in this many. */
    public static final int GOLDEN_TAME = 3;
    /** The alarm: tamed parrots watch this far (blocks), wild ones only for monsters, closer. */
    public static final double ALARM_RANGE = 12, WILD_ALARM_RANGE = 8;
    /** Ticks between screams, and before the same intruder is screamed at again. */
    public static final int ALARM_COOLDOWN = 100, REALARM = 600;
    /** Feeding the parrot trusts players this close to its owner. */
    public static final double TRUST_RANGE = 4;
    /** Shedding a feather: every 10 to 20 minutes. */
    public static final int SHED_MIN = 12000, SHED_SPREAD = 12000;

    private ParrotLogic() {}

    // ------------------------------------------------------------------------------------------ spawning and stats
    public static void onSpawn(Parrot p, ServerLevelAccessor level, MobSpawnType type) {
        RandomSource r = level.getRandom();
        ParrotData d = WWParrot.data(p);
        d.stats = ParrotStats.wild(r);
        d.stats.apply(p);
        p.setHealth(p.getMaxHealth());
        if (type == MobSpawnType.BREEDING) {
            return;
        }
        boolean jungle = level.getBiome(p.blockPosition()).is(BiomeTags.IS_JUNGLE);
        float scale = jungle ? 1f : 0.5f;   // jungles are where the rare ones live
        if (r.nextFloat() < GOLDEN_CHANCE * scale) {
            WWParrot.of(p).ww$setBreed(ParrotBreed.GOLDEN);
        } else if (r.nextFloat() < RARE_CHANCE * scale) {
            WWParrot.of(p).ww$setBreed(ParrotBreed.randomRareColour(r));
        }
    }

    public static ParrotStats stats(Parrot p) {
        ParrotData d = WWParrot.data(p);
        if (d.stats == null) {
            d.stats = ParrotStats.wild(p.getRandom());
            d.stats.apply(p);
        }
        return d.stats;
    }

    public static void addGoals(Parrot p, GoalSelector goals) {
        goals.addGoal(-1, new ParrotDeliveryGoal(p));
        goals.addGoal(1, new BreedGoal(p, 1.0));
    }

    public static boolean canSitOnShoulder(Parrot p) {
        WWParrot w = WWParrot.of(p);
        return !p.isBaby() && w.ww$carried().isEmpty() && !w.ww$data().busy();
    }

    // ------------------------------------------------------------------------------------------ breeding
    public static boolean isBreedingFood(Parrot p, ItemStack stack) {
        return WWParrot.breed(p) == ParrotBreed.GOLDEN ? stack.is(Items.GOLDEN_CARROT) : stack.is(ItemTags.PARROT_FOOD);
    }

    public static boolean canMate(Parrot p, Animal other) {
        return other instanceof Parrot o && o != p && p.isTame() && o.isTame() && p.isInLove() && o.isInLove()
                && !p.isInSittingPose() && !o.isInSittingPose() && !WWParrot.data(p).busy() && !WWParrot.data(o).busy();
    }

    @Nullable
    public static AgeableMob offspring(Parrot p, ServerLevel level, AgeableMob mate) {
        if (!(mate instanceof Parrot m)) {
            return null;
        }
        Parrot baby = EntityType.PARROT.create(level);
        if (baby == null) {
            return null;
        }
        RandomSource r = p.getRandom();
        WWParrot.of(baby).ww$setBreed(inheritBreed(WWParrot.breed(p), WWParrot.breed(m), r));
        ParrotStats s = ParrotStats.inherit(stats(p), stats(m), r);
        WWParrot.data(baby).stats = s;
        s.apply(baby);
        baby.setHealth(baby.getMaxHealth());
        UUID owner = p.getOwnerUUID();
        if (owner != null) {
            baby.setOwnerUUID(owner);
            baby.setTame(true, true);
        }
        return baby;
    }

    /** Golden x golden: golden. Golden x normal: golden one time in ten, else the normal parent's colour. Otherwise
     * either parent's colour, now and then mutated to a rare one. */
    public static ParrotBreed inheritBreed(ParrotBreed a, ParrotBreed b, RandomSource r) {
        if (a == ParrotBreed.GOLDEN && b == ParrotBreed.GOLDEN) {
            return ParrotBreed.GOLDEN;
        }
        if (a == ParrotBreed.GOLDEN || b == ParrotBreed.GOLDEN) {
            ParrotBreed normal = a == ParrotBreed.GOLDEN ? b : a;
            return r.nextFloat() < GOLDEN_FROM_MIXED ? ParrotBreed.GOLDEN : mutate(normal, r);
        }
        return mutate(r.nextBoolean() ? a : b, r);
    }

    private static ParrotBreed mutate(ParrotBreed b, RandomSource r) {
        if (r.nextInt(MUTATION) != 0) {
            return b;
        }
        ParrotBreed m = ParrotBreed.randomRareColour(r);
        return m == b ? ParrotBreed.randomRareColour(r) : m;
    }

    // ------------------------------------------------------------------------------------------ ticking
    public static void tick(Parrot p) {
        Level lvl = p.level();
        if (lvl.isClientSide) {
            if (WWParrot.breed(p) == ParrotBreed.GOLDEN && p.getRandom().nextInt(9) == 0) {
                lvl.addParticle(ParrotParticles.GLINT, p.getRandomX(0.7), p.getY() + p.getBbHeight() * (0.2 + 0.7 * p.getRandom().nextDouble()),
                        p.getRandomZ(0.7), 0, 0.012, 0);
            }
            return;
        }
        if (!(lvl instanceof ServerLevel level) || !p.isAlive()) {
            return;
        }
        ParrotData d = WWParrot.data(p);
        stats(p);
        d.stateTicks++;
        if (d.alarmCooldown > 0) {
            d.alarmCooldown--;
        }
        if (!p.isBaby() && !d.busy()) {
            if (d.shedTimer <= 0) {
                if (d.shedTimer == 0) {
                    shed(p);
                }
                d.shedTimer = SHED_MIN + p.getRandom().nextInt(SHED_SPREAD);
            } else {
                d.shedTimer--;
            }
        }
        ParrotPost.tickSong(p, d, level);
        if ((p.tickCount + p.getId()) % 20 == 0) {
            watch(p, d, level);
        }
    }

    public static ItemStack featherOf(ParrotBreed breed, int count) {
        if (breed == ParrotBreed.GOLDEN) {
            return new ItemStack(ParrotItems.GOLDEN_FEATHER, count);
        }
        return ParrotFeatherItem.of(breed, count);
    }

    /** Drops a feather, as a chicken lays an egg. */
    public static void shed(Parrot p) {
        p.spawnAtLocation(featherOf(WWParrot.breed(p), 1));
        p.playSound(ParrotSounds.SHED, 0.7f, 1.0f + (p.getRandom().nextFloat() - p.getRandom().nextFloat()) * 0.2f);
        p.gameEvent(GameEvent.ENTITY_PLACE);
    }

    // ------------------------------------------------------------------------------------------ the alarm
    private static void watch(Parrot p, ParrotData d, ServerLevel level) {
        if (p.isSilent() || d.alarmCooldown > 0 || !level.hasNearbyAlivePlayer(p.getX(), p.getY(), p.getZ(), 32)) {
            return;
        }
        LivingEntity intruder = findIntruder(p, d, level);
        if (intruder != null) {
            scream(p, d, level);
            p.getLookControl().setLookAt(intruder, 40f, 40f);
            d.alarmed.put(intruder.getUUID(), level.getGameTime());
        }
    }

    /** The nearest stranger or monster it hasn't screamed at in the last 30 s, or null. */
    @Nullable
    public static LivingEntity findIntruder(Parrot p, ParrotData d, ServerLevel level) {
        double range = p.isTame() ? ALARM_RANGE : WILD_ALARM_RANGE;
        long now = level.getGameTime();
        d.alarmed.values().removeIf(t -> now - t > REALARM);
        LivingEntity best = null;
        double bestD = range * range;
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, p.getBoundingBox().inflate(range, range * 0.6, range),
                e -> isIntruder(p, d, e))) {
            double dd = e.distanceToSqr(p);
            if (dd < bestD && !d.alarmed.containsKey(e.getUUID())) {
                best = e;
                bestD = dd;
            }
        }
        return best;
    }

    /** Unfamiliar: a player who is neither its owner nor trusted by them (only tamed parrots mind players), or a monster
     * (not one tamed by its owner or a trusted player). */
    public static boolean isIntruder(Parrot p, ParrotData d, LivingEntity e) {
        if (e == p || !e.isAlive() || e.isInvisible()) {
            return false;
        }
        if (e instanceof Player pl) {
            if (!p.isTame() || pl.isSpectator()) {
                return false;
            }
            UUID id = pl.getUUID();
            return !id.equals(p.getOwnerUUID()) && !d.trusts(id) && !id.equals(d.target);
        }
        if (e instanceof Enemy) {
            if (e instanceof OwnableEntity o && o.getOwnerUUID() != null
                    && (o.getOwnerUUID().equals(p.getOwnerUUID()) || d.trusts(o.getOwnerUUID()))) {
                return false;
            }
            return true;
        }
        return false;
    }

    /** A shrill scream and a "!" over its head (also how it announces itself when it can't reach a recipient). */
    public static void scream(Parrot p, ParrotData d, ServerLevel level) {
        level.playSound(null, p.getX(), p.getY(), p.getZ(), ParrotSounds.SCREAM, p.getSoundSource(), 1.3f,
                0.95f + p.getRandom().nextFloat() * 0.15f);
        level.sendParticles(ParrotParticles.ALARM, p.getX(), p.getY() + p.getBbHeight() + 0.45, p.getZ(), 1, 0, 0, 0, 0);
        d.alarmCooldown = ALARM_COOLDOWN;
        if (p.onGround()) {
            p.setDeltaMovement(p.getDeltaMovement().add(0, 0.25, 0));
        }
    }

    public static void shakeHead(Parrot p) {
        if (p.level() instanceof ServerLevel level) {
            level.broadcastEntityEvent(p, WWParrot.EVENT_SHAKE);
            level.playSound(null, p.getX(), p.getY(), p.getZ(), ParrotSounds.GRUMBLE, p.getSoundSource(), 0.8f,
                    0.9f + p.getRandom().nextFloat() * 0.15f);
        }
    }

    // ------------------------------------------------------------------------------------------ right-clicking it
    /** What a right-click does before vanilla's own handling, or null to leave it to vanilla. */
    @Nullable
    public static InteractionResult interact(Parrot p, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        boolean client = p.level().isClientSide;
        WWParrot w = WWParrot.of(p);
        ParrotData d = w.ww$data();
        ParrotBreed breed = w.ww$breed();
        // the recipient takes the bundle
        if (!client && d.busy() && player.getUUID().equals(d.target) && !w.ww$carried().isEmpty() && player instanceof ServerPlayer sp) {
            ParrotPost.handOver(p, d, sp, true);
            return InteractionResult.SUCCESS;
        }
        if (!p.isTame()) {
            if (breed != ParrotBreed.GOLDEN) {
                return null;   // vanilla taming with seeds
            }
            if (stack.is(Items.GOLDEN_CARROT)) {
                stack.consume(1, player);
                p.playSound(SoundEvents.PARROT_EAT, 1f, 1f + (p.getRandom().nextFloat() - p.getRandom().nextFloat()) * 0.2f);
                if (!client) {
                    if (p.getRandom().nextInt(GOLDEN_TAME) == 0) {
                        p.tame(player);
                        p.level().broadcastEntityEvent(p, (byte) 7);
                    } else {
                        p.level().broadcastEntityEvent(p, (byte) 6);
                    }
                }
                return InteractionResult.sidedSuccess(client);
            }
            if (stack.is(ItemTags.PARROT_FOOD)) {   // a golden parrot turns its beak up at seeds
                if (!client) {
                    shakeHead(p);
                }
                return InteractionResult.sidedSuccess(client);
            }
            return null;
        }
        if (!p.isOwnedBy(player)) {
            return null;
        }
        if (player.isSecondaryUseActive() && stack.isEmpty()) {
            if (!client) {
                showStats(p, player);
            }
            return InteractionResult.sidedSuccess(client);
        }
        if (stack.has(DataComponents.BUNDLE_CONTENTS)) {
            if (!client) {
                if (p.isBaby() || d.busy() || !w.ww$carried().isEmpty()) {
                    shakeHead(p);
                } else {
                    w.ww$setCarried(stack.copyWithCount(1));
                    stack.consume(1, player);
                    p.setOrderedToSit(false);
                    p.playSound(SoundEvents.BUNDLE_INSERT, 0.8f, 1.2f);
                    player.displayClientMessage(Component.translatable("message.winterworks.parrot.bundle_given"), true);
                }
            }
            return InteractionResult.sidedSuccess(client);
        }
        if (stack.isEmpty() && !w.ww$carried().isEmpty() && !d.busy()) {
            if (!client) {
                player.setItemInHand(hand, w.ww$carried().copy());
                w.ww$setCarried(ItemStack.EMPTY);
                p.playSound(SoundEvents.BUNDLE_REMOVE_ONE, 0.8f, 1.1f);
            }
            return InteractionResult.sidedSuccess(client);
        }
        if (isBreedingFood(p, stack)) {
            if (client) {
                return InteractionResult.CONSUME;
            }
            boolean used = trustNearby(p, d, player);
            if (p.getAge() == 0 && p.canFallInLove() && !d.busy()) {
                p.setInLove(player);
                used = true;
            } else if (p.isBaby()) {
                p.ageUp(AgeableMob.getSpeedUpSecondsWhenFeeding(-p.getAge()), true);
                used = true;
            } else if (p.getHealth() < p.getMaxHealth()) {
                p.heal(1f);
                used = true;
            }
            if (used) {
                stack.consume(1, player);
                p.playSound(SoundEvents.PARROT_EAT, 1f, 1f + (p.getRandom().nextFloat() - p.getRandom().nextFloat()) * 0.2f);
            }
            return InteractionResult.SUCCESS;
        }
        if (breed == ParrotBreed.GOLDEN && stack.is(ItemTags.PARROT_FOOD)) {
            if (!client) {
                shakeHead(p);
            }
            return InteractionResult.sidedSuccess(client);
        }
        return null;
    }

    /** Players beside the owner while it feeds the parrot become trusted (they no longer set off its alarm). */
    private static boolean trustNearby(Parrot p, ParrotData d, Player owner) {
        boolean any = false;
        for (Player other : p.level().getEntitiesOfClass(Player.class, owner.getBoundingBox().inflate(TRUST_RANGE),
                o -> o != owner && !o.isSpectator() && o.isAlive())) {
            if (!d.trusts(other.getUUID())) {
                d.trust(other.getUUID());
                d.alarmed.remove(other.getUUID());
                any = true;
                Component name = p.getDisplayName();
                owner.displayClientMessage(Component.translatable("message.winterworks.parrot.trusts", name, other.getDisplayName()), true);
                other.displayClientMessage(Component.translatable("message.winterworks.parrot.trusts_you", name), true);
                p.level().broadcastEntityEvent(p, (byte) 7);
            }
        }
        return any;
    }

    public static void showStats(Parrot p, Player player) {
        ParrotStats s = stats(p);
        ParrotData d = WWParrot.data(p);
        Component breed = Component.translatable(WWParrot.breed(p).translationKey());
        player.displayClientMessage(Component.translatable("message.winterworks.parrot.stats", breed,
                String.format(Locale.ROOT, "%.1f", s.blocksPerSecond()), String.format(Locale.ROOT, "%,d", Math.round(s.range())),
                String.format(Locale.ROOT, "%.1f", s.health() / 2.0), d.memory.size(), ParrotData.MEMORY), true);
        for (ParrotData.Recipient r : d.memory) {
            player.displayClientMessage(Component.translatable("message.winterworks.parrot.knows", r.name(), ParrotPost.noteName(r.instrument(), r.note()))
                    .withStyle(ChatFormatting.GRAY), false);
        }
    }
}
