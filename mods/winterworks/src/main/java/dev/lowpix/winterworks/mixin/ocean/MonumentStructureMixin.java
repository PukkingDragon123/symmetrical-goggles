package dev.lowpix.winterworks.mixin.ocean;

import dev.lowpix.winterworks.ocean.MonumentCourtyard;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.pieces.PiecesContainer;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePiecesBuilder;
import net.minecraft.world.level.levelgen.structure.structures.OceanMonumentStructure;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Every new ocean monument gets its sunken outer courtyard (ocean.MonumentCourtyard) as a second piece, so the chunks
 * round the building are part of it too. Vanilla rebuilds a saved monument's pieces from its first one when it loads;
 * the saved courtyard is put back after it (a monument saved without one stays without one).
 */
@Mixin(OceanMonumentStructure.class)
public abstract class MonumentStructureMixin {
    @Inject(method = "generatePieces", at = @At("TAIL"))
    private static void ww$courtyard(StructurePiecesBuilder builder, Structure.GenerationContext ctx, CallbackInfo ci) {
        if (!builder.isEmpty()) {
            builder.addPiece(new MonumentCourtyard(builder.getBoundingBox()));
        }
    }

    @Inject(method = "regeneratePiecesAfterLoad", at = @At("RETURN"), cancellable = true)
    private static void ww$keepCourtyard(ChunkPos chunk, long seed, PiecesContainer saved, CallbackInfoReturnable<PiecesContainer> cir) {
        PiecesContainer rebuilt = cir.getReturnValue();
        if (rebuilt == saved || rebuilt.isEmpty()) {
            return;
        }
        for (StructurePiece p : saved.pieces()) {
            if (p instanceof MonumentCourtyard) {
                List<StructurePiece> pieces = new ArrayList<>(rebuilt.pieces());
                pieces.add(p);
                cir.setReturnValue(new PiecesContainer(pieces));
                return;
            }
        }
    }
}
