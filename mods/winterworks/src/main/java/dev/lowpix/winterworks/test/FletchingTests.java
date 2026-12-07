package dev.lowpix.winterworks.test;

import dev.lowpix.winterworks.fletching.ArrowSpec;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;

/** GameTests for the Fletching Table (docs/feathers/FLETCHING.md). */
public class FletchingTests implements FabricGameTest {
    @GameTest(template = EMPTY_STRUCTURE)
    public void plainArrowIsVanilla(GameTestHelper h) {
        h.assertTrue(ArrowSpec.PLAIN.plain(), "flint and feather is the plain arrow");
        h.succeed();
    }
}
