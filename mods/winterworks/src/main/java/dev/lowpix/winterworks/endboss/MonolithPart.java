package dev.lowpix.winterworks.endboss;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.function.Predicate;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerEntity;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityDimensions;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import org.jetbrains.annotations.Nullable;

/**
 * One block mass of the Monolith (its footing, the fallen step, the lower and middle masses, the eye stone, the cap),
 * a solid box like a boat or a shulker: players and mobs collide with it, stand on its ledges, and hit it. Like the
 * Ender Dragon's parts these are not in the level; mixin.endboss.MonolithPartsMixin adds them to Level.getEntities
 * (collisions, picking, projectiles, explosions) for every live Monolith in {@link #LIVE}. A part reports its
 * Monolith's id, so an attack on it (the client's interact packet) reaches the Monolith; damage goes to it through
 * {@link Monolith#hurtPart}.
 */
public class MonolithPart extends Entity {
    /** Every Monolith that is in a level (client and server), for the mixin. Tiny: there's usually none or one. */
    public static final List<Monolith> LIVE = new CopyOnWriteArrayList<>();

    public final Monolith parent;
    public final String name;
    /** The box relative to the Monolith's position (blocks). */
    public final AABB local;

    public MonolithPart(Monolith parent, String name, AABB local) {
        super(parent.getType(), parent.level());
        this.parent = parent;
        this.name = name;
        this.local = local;
        this.noPhysics = true;
        refreshDimensions();
        place();
    }

    /** Moves the part onto its Monolith. */
    void place() {
        setPosRaw(parent.getX(), parent.getY(), parent.getZ());
        xo = xOld = getX();
        yo = yOld = getY();
        zo = zOld = getZ();
        setBoundingBox(local.move(parent.getX(), parent.getY(), parent.getZ()));
    }

    @Override
    protected AABB makeBoundingBox() {
        return parent == null ? super.makeBoundingBox() : local.move(position());
    }

    @Override
    public int getId() {
        return parent == null ? super.getId() : parent.getId();   // attacks on a part are attacks on the Monolith
    }

    @Override
    public boolean canBeCollidedWith() {
        return parent.isAlive() && !parent.isRemoved();
    }

    @Override
    public boolean isPickable() {
        return parent.isAlive() && !parent.isRemoved();
    }

    @Override
    public boolean isPushable() {
        return false;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        return !isInvulnerableTo(source) && parent.hurtPart(this, source, amount);
    }

    @Override
    public boolean is(Entity entity) {
        return this == entity || parent == entity;
    }

    @Nullable
    @Override
    public ItemStack getPickResult() {
        return parent.getPickResult();
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {}

    @Override
    protected void readAdditionalSaveData(CompoundTag tag) {}

    @Override
    protected void addAdditionalSaveData(CompoundTag tag) {}

    @Override
    public Packet<ClientGamePacketListener> getAddEntityPacket(ServerEntity entity) {
        throw new UnsupportedOperationException();
    }

    @Override
    public EntityDimensions getDimensions(Pose pose) {
        return EntityDimensions.fixed((float) local.getXsize(), (float) local.getYsize());
    }

    @Override
    public boolean shouldBeSaved() {
        return false;
    }

    /**
     * Level.getEntities(Entity, AABB, Predicate): adds the parts of every live Monolith in `level` whose box meets
     * `area` and passes `filter` (never the asker's own parts).
     */
    public static void addParts(Level level, @Nullable Entity asker, AABB area, Predicate<? super Entity> filter, List<Entity> out) {
        if (LIVE.isEmpty()) {
            return;
        }
        for (Monolith m : LIVE) {
            if (m.isRemoved()) {
                LIVE.remove(m);   // unloaded with its chunk, or gone
                continue;
            }
            if (m.level() != level || m == asker || !m.getBoundingBox().intersects(area)) {
                continue;
            }
            for (MonolithPart p : m.parts()) {
                if (p != asker && p.getBoundingBox().intersects(area) && filter.test(p)) {
                    out.add(p);
                }
            }
        }
    }
}
