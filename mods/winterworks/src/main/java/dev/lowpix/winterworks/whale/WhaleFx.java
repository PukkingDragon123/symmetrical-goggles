package dev.lowpix.winterworks.whale;

import dev.lowpix.winterworks.registry.OceanParticles;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** The whale's own particles, made on the client from its tick and its entity events (Level.addParticle only). */
final class WhaleFx {
    private WhaleFx() {}

    /** A tick of the spout: a misty column from the blowhole, leaning a little forward, spray falling round it. */
    static void spout(Whale w) {
        Level l = w.level();
        RandomSource r = w.getRandom();
        WhaleFrame f = w.frame();
        Vec3 s = f.toWorld(w.spoutLocal());
        Vec3 up = f.dirToWorld(0, 1, 0.18);
        double k = w.isCalf() ? 0.45 : 1.0;
        for (int i = 0; i < (w.isCalf() ? 3 : 8); i++) {
            double sp = (0.55 + r.nextDouble() * 0.45) * k;
            l.addParticle(OceanParticles.WHALE_SPOUT, s.x + (r.nextDouble() - 0.5) * 0.4 * k, s.y, s.z + (r.nextDouble() - 0.5) * 0.4 * k,
                    up.x * sp + (r.nextDouble() - 0.5) * 0.08, up.y * sp, up.z * sp + (r.nextDouble() - 0.5) * 0.08);
        }
        for (int i = 0; i < (w.isCalf() ? 1 : 3); i++) {
            l.addParticle(ParticleTypes.SPLASH, s.x + (r.nextDouble() - 0.5) * 2 * k, s.y + r.nextDouble() * 3 * k, s.z + (r.nextDouble() - 0.5) * 2 * k, 0, 0, 0);
        }
    }

    /** A gulp: bubbles round the jaws. */
    static void eat(Whale w) {
        Level l = w.level();
        RandomSource r = w.getRandom();
        Vec3 m = w.frame().toWorld(w.shape().throat());
        for (int i = 0; i < 20; i++) {
            l.addParticle(ParticleTypes.BUBBLE, m.x + (r.nextDouble() - 0.5) * 3, m.y + (r.nextDouble() - 0.5) * 2, m.z + (r.nextDouble() - 0.5) * 3,
                    0, 0.05, 0);
        }
    }
}
