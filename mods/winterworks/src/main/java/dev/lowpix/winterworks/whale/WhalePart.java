package dev.lowpix.winterworks.whale;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.function.Predicate;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerEntity;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityDimensions;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import org.jetbrains.annotations.Nullable;

/**
 * One length of a whale's body (head, front, back, tail stock, flukes) as a solid box beyond its 9 x 6 hitbox, so the
 * whole 37 blocks are solid and hittable: like the Ender Dragon's parts (and endboss.MonolithPart) these are not in the
 * level; mixin.whale.WhalePartsMixin adds them to Level.getEntities (collisions, standing on, picking, projectiles,
 * explosions) for every whale in {@link #LIVE}. A part reports its whale's id, so a hit or a use reaches the whale.
 * The whale moves its parts every tick ({@link Whale#placeParts}); the box follows the body's yaw and pitch.
 */
public class WhalePart extends Entity {
    /** Every whale in a level (client and server), for the mixins. Tiny: a pod or two at most. */
    public static final List<Whale> LIVE = new CopyOnWriteArrayList<>();

    public final Whale parent;
    public final String name;
    /** Local layout: centre z, half length, half width, bottom and top (whale-local blocks, before scaling). */
    final double cz, hl, hw, y0, y1;

    WhalePart(Whale parent, String name, double cz, double hl, double hw, double y0, double y1) {
        super(parent.getType(), parent.level());
        this.parent = parent;
        this.name = name;
        this.cz = cz;
        this.hl = hl;
        this.hw = hw;
        this.y0 = y0;
        this.y1 = y1;
        this.noPhysics = true;
    }

    /** Moves the box onto the whale's body (frame `f`, model scale `s`). */
    void place(WhaleFrame f, double s) {
        double c = Math.abs(f.cos()), sn = Math.abs(f.sin());
        double hx = c * hw * s + sn * hl * s, hz = sn * hw * s + c * hl * s;
        double hy = (y1 - y0) / 2 * s + Math.abs(f.ps()) * hl * s * 0.8;
        AABB b = f.centred(0, (y0 + y1) / 2 * s, cz * s, hx, hy, hz);
        double x = (b.minX + b.maxX) / 2, z = (b.minZ + b.maxZ) / 2;
        setPosRaw(x, b.minY, z);
        xo = xOld = x;
        yo = yOld = b.minY;
        zo = zOld = z;
        setBoundingBox(b);
    }

    @Override
    protected AABB makeBoundingBox() {
        return getBoundingBox();
    }

    @Override
    public int getId() {
        return parent == null ? super.getId() : parent.getId();   // attacks and uses on a part reach the whale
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
        return !isInvulnerableTo(source) && parent.hurt(source, amount);
    }

    @Override
    public InteractionResult interact(Player player, InteractionHand hand) {
        return parent.interact(player, hand);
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
        AABB b = getBoundingBox();
        return EntityDimensions.fixed((float) b.getXsize(), (float) b.getYsize());
    }

    @Override
    public boolean shouldBeSaved() {
        return false;
    }

    /**
     * Level.getEntities(Entity, AABB, Predicate): adds the parts of every whale in `level` whose box meets `area` and
     * passes `filter` (never the asker's own parts).
     */
    public static void addParts(Level level, @Nullable Entity asker, AABB area, Predicate<? super Entity> filter, List<Entity> out) {
        for (Whale w : LIVE) {
            if (w.isRemoved()) {
                LIVE.remove(w);   // unloaded with its chunk, or gone
                continue;
            }
            if (w.level() != level || w == asker || !w.reach().intersects(area)) {
                continue;
            }
            for (WhalePart p : w.parts()) {
                if (p != asker && p.getBoundingBox().intersects(area) && filter.test(p)) {
                    out.add(p);
                }
            }
        }
    }
}
