package dev.lowpix.winterworks.client.fletching;

import com.mojang.blaze3d.systems.RenderSystem;
import dev.lowpix.winterworks.fletching.ArrowSpec;
import dev.lowpix.winterworks.fletching.FletchedArrowItem;
import dev.lowpix.winterworks.fletching.Fletching;
import dev.lowpix.winterworks.fletching.FletchingRecipes;
import dev.lowpix.winterworks.fletching.FletchingTableMenu;
import dev.lowpix.winterworks.fletching.Head;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionContents;

/**
 * The Fletching Table screen (docs/feathers/FLETCHING.md "The screen"), drawn from textures/gui/fletching_table.png
 * (region map: {@link FletchingGui}). A birch work-top: the feather and arrowhead slots on the left with the quill
 * holder between them, the dark-oak rack in the middle where each arrow is put together (the shaft slides in, the head
 * drops onto it, the vanes are laid along it, a drop from the vial's siphon coats the head, and the finished arrow
 * flies into the output), the vial on the right, which drains a dose an arrow, and a parchment card with the next
 * arrow and its numbers. Everything is driven by the server's data slots; the screen only animates.
 */
public class FletchingTableScreen extends AbstractContainerScreen<FletchingTableMenu> {
    // the stages of one arrow, as fractions of its time on the rack
    private static final float SHAFT_END = 0.22f, HEAD_LAND = 0.36f, HEAD_END = 0.40f, VANES_END = 0.62f, DRIP_START = 0.56f,
            DRIP_LAND = 0.70f, COAT_END = 0.80f, FLY = 0.80f;
    private static final int GLOW = 0xF2C14A;

    private final RandomSource random = RandomSource.create();
    private final List<Bit> bits = new ArrayList<>();
    private int ticks;
    private float doses = -1, oDoses;
    private int lastMade = -1, lastPours = -1, lastQuills = -1;
    private int popAt = -100, pourAt = -100, pressAt = -100;
    private float lastT;
    private ItemStack lastRack = ItemStack.EMPTY;

    /** A speck drawn over the screen: wood chips, feather fluff, bubbles in the vial, sparks of glowstone. */
    private static final class Bit {
        float x, y, ox, oy, vx, vy, gravity;
        final int life, color;
        int age;
        final boolean spark;

        Bit(float x, float y, float vx, float vy, float gravity, int life, int color, boolean spark) {
            this.x = this.ox = x;
            this.y = this.oy = y;
            this.vx = vx;
            this.vy = vy;
            this.gravity = gravity;
            this.life = life;
            this.color = color;
            this.spark = spark;
        }
    }

    public FletchingTableScreen(FletchingTableMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
        imageWidth = FletchingGui.W;
        imageHeight = FletchingGui.H;
    }

    @Override
    protected void init() {
        super.init();
        titleLabelX = FletchingGui.TITLE_X;
        titleLabelY = FletchingGui.TITLE_Y;
        inventoryLabelX = FletchingGui.INV_LABEL_X;
        inventoryLabelY = FletchingGui.INV_LABEL_Y;
    }

    // ------------------------------------------------------------------------------------------------ state

    /** How far the arrow on the rack is, 0..1 (held short of the flight while the output is full). */
    private float stage(float partial) {
        ItemStack rack = menu.rack();
        int d = menu.duration();
        if (rack.isEmpty() || d <= 0) {
            return -1f;
        }
        float t = Mth.clamp((menu.progress() + (menu.running() || menu.progress() < d ? partial : 0f)) / d, 0f, 1f);
        return menu.blocked() ? Math.min(t, FLY - 0.01f) : t;
    }

    private static ArrowSpec specOf(ItemStack stack) {
        ArrowSpec spec = ArrowSpec.of(stack);
        return spec == null ? ArrowSpec.PLAIN : spec;
    }

    /** The colour of the coat an arrow carries, or -1 for none (glowstone is gold). */
    private static int coatOf(ItemStack stack) {
        if (stack.is(Items.SPECTRAL_ARROW)) {
            return GLOW;
        }
        PotionContents p = stack.get(DataComponents.POTION_CONTENTS);
        if (p == null || !p.hasEffects()) {
            return -1;
        }
        return FletchingRecipes.isGlowCoat(p) ? GLOW : p.getColor() & 0xFFFFFF;
    }

    private boolean canRun() {
        return menu.running() || menu.problem() == FletchingRecipes.OK;
    }

    /** How many arrows like the next one the slots and the table can make. */
    private int canMake() {
        ItemStack feather = menu.slotItem(FletchingTableMenu.FEATHER_SLOT), head = menu.slotItem(FletchingTableMenu.HEAD_SLOT),
                coating = menu.slotItem(FletchingTableMenu.COAT_SLOT);
        int n;
        if (Head.of(head) != null) {
            int quills = menu.quills() + (Fletching.of(feather) != null ? feather.getCount() * FletchingRecipes.QUILLS_PER_FEATHER : 0);
            n = Math.min(head.getCount(), quills);
        } else {
            n = head.getCount();
        }
        int doses = menu.charges();
        if (FletchingRecipes.isPotion(coating)) {
            doses += coating.getCount() * FletchingRecipes.VIAL_SIZE;
        } else if (coating.is(Items.GLOWSTONE_DUST)) {
            doses += coating.getCount() * FletchingRecipes.GLOW_DOSES;
        }
        if (coatOf(menu.preview()) != -1) {
            n = Math.min(n, doses);
        }
        return n;
    }

    @Override
    protected void containerTick() {
        super.containerTick();
        ticks++;
        oDoses = doses;
        float target = menu.charges();
        doses = doses < 0 ? target : Math.abs(target - doses) < 0.05f ? target : doses + (target - doses) * 0.3f;
        if (lastMade >= 0 && menu.made() != lastMade) {
            popAt = ticks;
        }
        lastMade = menu.made();
        if (lastPours >= 0 && menu.pours() != lastPours) {   // a bottle poured: the vial bubbles up
            pourAt = ticks;
            int c = menu.vialColor();
            for (int k = 0; k < 12; k++) {
                bits.add(new Bit(FletchingGui.LIQUID_X + 1 + random.nextFloat() * 8, FletchingGui.LIQUID_BOTTOM - 1 - random.nextFloat() * 6,
                        0, -0.6f - random.nextFloat() * 0.9f, 0f, 10 + random.nextInt(14), lighten(c, 0.5f), false));
            }
        }
        lastPours = menu.pours();
        if (lastQuills >= 0 && menu.quills() > lastQuills) {   // a feather split into quills
            for (int k = 0; k < 6; k++) {
                bits.add(new Bit(FletchingGui.PIP_X + random.nextFloat() * 16, FletchingGui.PIP_Y, (random.nextFloat() - 0.5f) * 1.2f,
                        -0.8f - random.nextFloat() * 0.6f, 0.12f, 10 + random.nextInt(8), lighten(menu.quillColor(), 0.4f), false));
            }
        }
        lastQuills = menu.quills();
        if (menu.charges() > 0 && menu.running() && random.nextInt(3) == 0) {   // the vial simmers while it works
            float top = FletchingGui.LIQUID_BOTTOM - 2 * doses;
            bits.add(new Bit(FletchingGui.LIQUID_X + 1 + random.nextFloat() * 8, FletchingGui.LIQUID_BOTTOM - 2, 0, -0.5f - random.nextFloat() * 0.4f,
                    0f, Math.max(2, (int) ((FletchingGui.LIQUID_BOTTOM - 2 - top) / 0.7f)), lighten(menu.vialColor(), 0.45f), false));
        }
        if (menu.vialCoat() == FletchingRecipes.Coat.GLOW && menu.charges() > 0 && random.nextInt(4) == 0) {
            float top = FletchingGui.LIQUID_BOTTOM - 2 * doses;
            bits.add(new Bit(FletchingGui.LIQUID_X + random.nextFloat() * 9, top + random.nextFloat() * 2 * doses, 0, -0.15f, 0f, 8,
                    0xFFF8C0, true));
        }
        for (Iterator<Bit> it = bits.iterator(); it.hasNext(); ) {
            Bit b = it.next();
            b.ox = b.x;
            b.oy = b.y;
            b.x += b.vx;
            b.y += b.vy;
            b.vy += b.gravity;
            b.vx *= 0.9f;
            if (++b.age >= b.life) {
                it.remove();
            }
        }
    }

    // ------------------------------------------------------------------------------------------------ drawing

    @Override
    protected void renderBg(GuiGraphics g, float partial, int mouseX, int mouseY) {
        int x = leftPos, y = topPos;
        RenderSystem.enableBlend();
        FletchingGui.blit(g, x, y, FletchingGui.PANEL);
        float t = stage(partial);
        drawVial(g, x, y, t, partial);
        drawQuills(g, x, y);
        drawGhosts(g, x, y);
        drawRack(g, x, y, t, partial);
        drawButton(g, x, y, mouseX, mouseY);
        drawCard(g, x, y);
        drawOutputFlash(g, x, y, partial);
        drawBits(g, x, y, partial);
        listen(t);
        RenderSystem.disableBlend();
    }

    private void drawVial(GuiGraphics g, int x, int y, float t, float partial) {
        float shown = Mth.lerp(partial, oDoses < 0 ? doses : oDoses, doses);
        int h = Math.min(FletchingGui.VIAL_LIQUID.h(), Math.round(2 * shown));
        int c = menu.vialColor();
        if (menu.charges() > 0 || h > 0) {
            int[][] tube = FletchingGui.TUBE;
            boolean dripping = t >= DRIP_START - 0.15f && t < DRIP_LAND && coatOf(menu.rack()) != -1;
            float pulse = dripping ? Mth.clamp((t - (DRIP_START - 0.15f)) / 0.15f, 0f, 1f) * tube.length : -10;
            for (int i = 0; i < tube.length; i++) {
                float near = Math.abs(i - pulse);
                int col = near < 2.5f ? lighten(c, 0.45f) : darken(c, 0.78f);
                g.fill(x + tube[i][0], y + tube[i][1], x + tube[i][0] + 1, y + tube[i][1] + 1, 0xFF000000 | col);
            }
        }
        if (h > 0) {
            int lx = x + FletchingGui.LIQUID_X, bottom = y + FletchingGui.LIQUID_BOTTOM;
            tint(g, c, 1f);
            FletchingGui.blit(g, lx, bottom - h, FletchingGui.VIAL_LIQUID, 0, 0, FletchingGui.LIQUID_W, h);
            g.setColor(1f, 1f, 1f, 1f);
            if (menu.vialCoat() == FletchingRecipes.Coat.GLOW) {   // glowstone shimmers
                int f = ticks / 3 % 6;
                g.fill(lx + 2 + f, bottom - h + 2, lx + 3 + f, bottom - h + 3, 0xC0FFF6C8);
            }
        }
        int since = ticks - pourAt;
        if (since >= 0 && since < 8) {   // the glass flashes as a bottle pours in
            g.fill(x + FletchingGui.LIQUID_X, y + FletchingGui.LIQUID_BOTTOM - 32, x + FletchingGui.LIQUID_X + 10, y + FletchingGui.LIQUID_BOTTOM,
                    argb((1f - since / 8f) * 0.35f, 0xFFFFFF));
        }
        FletchingGui.blit(g, x + FletchingGui.GLASS_X, y + FletchingGui.GLASS_Y, FletchingGui.VIAL_GLASS);
    }

    private void drawQuills(GuiGraphics g, int x, int y) {
        int n = Math.min(FletchingGui.MAX_PIPS, menu.quills());
        if (n <= 0) {
            return;
        }
        tint(g, menu.quillType() == Fletching.PARROT ? menu.quillColor() : quillShade(menu.quillType()), 1f);
        for (int i = 0; i < n; i++) {
            FletchingGui.blit(g, x + FletchingGui.PIP_X + FletchingGui.PIP_STEP * i, y + FletchingGui.PIP_Y, FletchingGui.PIP);
        }
        g.setColor(1f, 1f, 1f, 1f);
    }

    private static int quillShade(Fletching f) {
        return switch (f) {
            case GOLDEN -> 0xF7C843;
            case EAGLE -> 0x8D663D;
            default -> 0xF2F0EA;
        };
    }

    private void drawGhosts(GuiGraphics g, int x, int y) {
        ghost(g, x, y, FletchingTableMenu.FEATHER_SLOT, FletchingGui.FEATHER_POCKET, FletchingGui.G_FEATHER);
        ghost(g, x, y, FletchingTableMenu.HEAD_SLOT, FletchingGui.HEAD_POCKET, FletchingGui.G_HEAD);
        ghost(g, x, y, FletchingTableMenu.COAT_SLOT, FletchingGui.COAT_POCKET, FletchingGui.G_POTION);
        int p = menu.problem();
        FletchingGui.Rect want = p == FletchingRecipes.NO_FEATHER ? FletchingGui.FEATHER_POCKET
                : p == FletchingRecipes.NO_HEAD ? FletchingGui.HEAD_POCKET
                : p == FletchingRecipes.NO_COAT ? FletchingGui.COAT_POCKET : null;
        if (want != null) {   // the missing part pulses
            float a = 0.45f + 0.35f * Mth.sin(ticks * 0.3f);
            g.renderOutline(x + want.x() - 1, y + want.y() - 1, want.w() + 2, want.h() + 2, argb(a, FletchingGui.PULSE));
        }
        if (menu.blocked()) {
            float a = 0.45f + 0.35f * Mth.sin(ticks * 0.3f);
            FletchingGui.Rect o = FletchingGui.OUTPUT;
            g.renderOutline(x + o.x() - 1, y + o.y() - 1, o.w() + 2, o.h() + 2, argb(a, FletchingGui.PULSE));
        }
    }

    private void ghost(GuiGraphics g, int x, int y, int slot, FletchingGui.Rect pocket, int sprite) {
        if (menu.slotItem(slot).isEmpty()) {
            FletchingGui.blit(g, x + pocket.x() + 1, y + pocket.y() + 1, FletchingGui.ghost(sprite));
        }
    }

    /** The arrow on the rack, at stage t; or the next arrow as a faint plan when nothing is being made. */
    private void drawRack(GuiGraphics g, int x, int y, float t, float partial) {
        ItemStack rack = menu.rack();
        if (t < 0) {
            ItemStack next = menu.preview();
            if (!next.isEmpty()) {
                float a = 0.28f + 0.07f * Mth.sin((ticks + partial) * 0.12f);
                drawArrow(g, x, y, specOf(next), coatOf(next), 0, 0, FletchingGui.VANE_W, true, a, a * 0.7f);
            }
            return;
        }
        if (t >= FLY) {
            return;   // in the air (drawn over the slots, in render())
        }
        ArrowSpec spec = specOf(rack);
        int coat = coatOf(rack);
        if (menu.rackMode() == FletchingRecipes.Mode.TIP) {   // a finished arrow slides in to be dipped
            int dx = t < 0.25f ? Math.round(-(1f - easeOut(t / 0.25f)) * 80) : 0;
            float coatA = coat == -1 ? 0f : Mth.clamp((t - DRIP_LAND) / 0.08f, 0f, 1f) * 0.5f;
            g.enableScissor(x + FletchingGui.RACK.x() + 1, y + 16, x + FletchingGui.RACK.x() + FletchingGui.RACK.w() - 1, y + 52);
            drawArrow(g, x + dx, y, spec, coat, 0, 0, FletchingGui.VANE_W, true, 1f, coatA);
            g.disableScissor();
            drawDrip(g, x, y, t, coat);
            return;
        }
        int dx = t < SHAFT_END ? Math.round(-(1f - easeOut(t / SHAFT_END)) * 76) : 0;
        int headDy;
        if (t < SHAFT_END) {
            headDy = Integer.MIN_VALUE;   // not yet
        } else if (t < HEAD_LAND) {
            float u = (t - SHAFT_END) / (HEAD_LAND - SHAFT_END);
            headDy = Math.round(-10f * (1f - u * u));
        } else if (t < HEAD_END) {
            headDy = Math.round(-1.5f * Mth.sin((t - HEAD_LAND) / (HEAD_END - HEAD_LAND) * Mth.PI));
        } else {
            headDy = 0;
        }
        int vanes = t < HEAD_END ? 0 : t < VANES_END ? Math.round(FletchingGui.VANE_W * easeOut((t - HEAD_END) / (VANES_END - HEAD_END)))
                : FletchingGui.VANE_W;
        float coatA = coat == -1 ? 0f : Mth.clamp((t - DRIP_LAND) / (COAT_END - DRIP_LAND), 0f, 1f) * 0.5f;
        g.enableScissor(x + FletchingGui.RACK.x() + 1, y + 10, x + FletchingGui.RACK.x() + FletchingGui.RACK.w() - 1, y + 52);
        drawArrow(g, x + dx, y, spec, coat, headDy, 0, vanes, headDy != Integer.MIN_VALUE, 1f, coatA);
        g.disableScissor();
        if (vanes > 0 && vanes < FletchingGui.VANE_W && random.nextInt(2) == 0) {   // fluff where the vanes are being laid
            int c = spec.fletching() == Fletching.PARROT ? spec.trail() : quillShade(spec.fletching());
            bits.add(new Bit(FletchingGui.VANES_X + vanes, FletchingGui.ARROW_CY + (random.nextBoolean() ? -4 : 4),
                    (random.nextFloat() - 0.5f) * 0.8f, -0.3f - random.nextFloat() * 0.5f, 0.05f, 8 + random.nextInt(6), lighten(c, 0.2f), false));
        }
        drawDrip(g, x, y, t, coat);
    }

    /**
     * The arrow's parts: the shaft (shifted dx), the head (dropped by headDy; hidden if !head), the vanes (the first
     * `vanes` columns, laid from the nock forwards) and the coat over the head.
     */
    private void drawArrow(GuiGraphics g, int x, int y, ArrowSpec spec, int coat, int headDy, int unused, int vanes, boolean head,
                           float alpha, float coatAlpha) {
        g.setColor(1f, 1f, 1f, alpha);
        FletchingGui.blit(g, x + FletchingGui.SHAFT_X, y + FletchingGui.SHAFT_Y,
                spec.fletching() == Fletching.GOLDEN ? FletchingGui.SHAFT_GILDED : FletchingGui.SHAFT);
        if (vanes > 0) {
            if (spec.fletching() == Fletching.PARROT) {
                tint(g, spec.trail(), alpha);
            }
            FletchingGui.blit(g, x + FletchingGui.VANES_X, y + FletchingGui.VANES_Y, FletchingGui.vanes(spec.fletching().ordinal()), 0, 0,
                    vanes, FletchingGui.VANE_H);
            g.setColor(1f, 1f, 1f, alpha);
        }
        if (head) {
            FletchingGui.blit(g, x + FletchingGui.HEAD_X, y + FletchingGui.HEAD_Y + headDy, FletchingGui.head(spec.head().ordinal()));
            if (coat != -1 && coatAlpha > 0f) {
                tint(g, coat, coatAlpha);
                FletchingGui.blit(g, x + FletchingGui.HEAD_X, y + FletchingGui.HEAD_Y + headDy, FletchingGui.coat(spec.head().ordinal()));
                if (coat == GLOW && alpha >= 1f) {
                    g.setColor(1f, 1f, 1f, coatAlpha);
                    FletchingGui.blit(g, x + FletchingGui.HEAD_X + 8 + (ticks / 4 % 3) * 3, y + FletchingGui.HEAD_Y + 2 + headDy,
                            FletchingGui.sparkle(ticks / 3));
                }
            }
        }
        g.setColor(1f, 1f, 1f, 1f);
    }

    /** A drop gathers under the siphon's nozzle, falls onto the head and splashes. */
    private void drawDrip(GuiGraphics g, int x, int y, float t, int coat) {
        if (coat == -1 || t < DRIP_START || t >= COAT_END) {
            return;
        }
        int nx = x + FletchingGui.NOZZLE_X, ny = y + FletchingGui.NOZZLE_Y;
        tint(g, coat, 1f);
        float form = DRIP_START + (DRIP_LAND - DRIP_START) * 0.55f;
        if (t < form) {
            int rows = 1 + Math.round(3 * (t - DRIP_START) / (form - DRIP_START));
            FletchingGui.blit(g, nx, ny, FletchingGui.DROP, 0, FletchingGui.DROP.h() - Math.min(4, rows), 3, Math.min(4, rows));
        } else if (t < DRIP_LAND) {
            float u = (t - form) / (DRIP_LAND - form);
            FletchingGui.blit(g, nx, ny + Math.round((FletchingGui.DRIP_LAND_Y - FletchingGui.NOZZLE_Y) * u * u), FletchingGui.DROP);
        } else {
            FletchingGui.blit(g, nx - 1, y + FletchingGui.DRIP_LAND_Y + 1, FletchingGui.SPLASH);
        }
        g.setColor(1f, 1f, 1f, 1f);
    }

    private void drawButton(GuiGraphics g, int x, int y, int mouseX, int mouseY) {
        boolean hover = FletchingGui.BUTTON.contains(mouseX - x, mouseY - y);
        int state;
        if (!canRun()) {
            state = FletchingGui.B_DISABLED;
        } else if (menu.running()) {
            state = hover ? FletchingGui.B_STOP : FletchingGui.B_RUNNING;
        } else {
            state = hover || ticks - pressAt < 3 ? FletchingGui.B_HOVER : FletchingGui.B_NORMAL;
        }
        FletchingGui.blit(g, x + FletchingGui.BUTTON.x(), y + FletchingGui.BUTTON.y(), FletchingGui.button(state));
        if (menu.running() && !hover) {   // a slow brass glow while it works
            float a = 0.10f + 0.10f * Mth.sin(ticks * 0.25f);
            FletchingGui.Rect b = FletchingGui.BUTTON;
            g.fill(x + b.x() + 2, y + b.y() + 2, x + b.x() + b.w() - 2, y + b.y() + b.h() - 2, argb(a, 0xFFE38A));
        }
    }

    private void drawCard(GuiGraphics g, int x, int y) {
        FletchingGui.Rect card = FletchingGui.CARD;
        ItemStack next = menu.preview();
        int p = menu.problem();
        if (menu.blocked()) {
            centred(g, x, y, Component.translatable("gui.winterworks.fletching.blocked"), FletchingGui.INK_BAD);
            return;
        }
        if (p != FletchingRecipes.OK || next.isEmpty()) {
            centred(g, x, y, Component.translatable("gui.winterworks.fletching.problem." + p), p == FletchingRecipes.EMPTY
                    ? FletchingGui.INK_SOFT : FletchingGui.INK_BAD);
            return;
        }
        ArrowSpec spec = specOf(next);
        g.renderItem(next, x + FletchingGui.CARD_ICON_X, y + FletchingGui.CARD_ICON_Y);
        int n = canMake();
        String count = "x" + (n > 999 ? "999+" : n);
        g.drawString(font, count, x + FletchingGui.CARD_ICON_X + 8 - font.width(count) / 2, y + FletchingGui.CARD_ICON_Y + 18,
                0xFF000000 | FletchingGui.INK_SOFT, false);
        String[] lines = {
                Integer.toString(spec.bowDamage()),
                String.format(Locale.ROOT, "%d%%", Math.round(spec.speed() * 100)),
                String.format(Locale.ROOT, "%.2fs", spec.drawTicks() / 20f)};
        int sx = x + FletchingGui.STAT_X, sy = y + FletchingGui.STAT_Y;
        for (int i = 0; i < 3; i++) {
            FletchingGui.blit(g, sx, sy + FletchingGui.STAT_STEP * i, FletchingGui.stat(i));
            g.drawString(font, lines[i], sx + 10, sy + FletchingGui.STAT_STEP * i, 0xFF000000 | FletchingGui.INK, false);
        }
        if (!FletchedArrowItem.traits(spec).isEmpty()) {
            FletchingGui.blit(g, x + card.x() + card.w() - 11, y + card.y() + 3, FletchingGui.stat(FletchingGui.S_TRAIT));
        }
    }

    private void centred(GuiGraphics g, int x, int y, Component text, int rgb) {
        FletchingGui.Rect card = FletchingGui.CARD;
        List<FormattedCharSequence> lines = font.split(text, card.w() - 8);
        int n = Math.min(3, lines.size());
        int top = y + card.y() + (card.h() - n * 9) / 2 + 1;
        for (int i = 0; i < n; i++) {
            FormattedCharSequence line = lines.get(i);
            g.drawString(font, line, x + card.x() + (card.w() - font.width(line)) / 2, top + 9 * i, 0xFF000000 | rgb, false);
        }
    }

    private void drawOutputFlash(GuiGraphics g, int x, int y, float partial) {
        float since = ticks - popAt + partial;
        if (since < 0 || since >= 6) {
            return;
        }
        FletchingGui.Rect o = FletchingGui.OUTPUT;
        float a = 1f - since / 6f;
        g.fill(x + o.x() + 2, y + o.y() + 2, x + o.x() + o.w() - 2, y + o.y() + o.h() - 2, argb(a * 0.45f, 0xFFF4D0));
        int r = Math.round(2 + since * 1.5f);
        g.renderOutline(x + o.x() - r + 2, y + o.y() - r + 2, o.w() + 2 * r - 4, o.h() + 2 * r - 4, argb(a * 0.6f, 0xFFE38A));
    }

    private void drawBits(GuiGraphics g, int x, int y, float partial) {
        for (Bit b : bits) {
            float bx = Mth.lerp(partial, b.ox, b.x), by = Mth.lerp(partial, b.oy, b.y);
            float a = b.age > b.life - 4 ? (b.life - b.age) / 4f : 1f;
            int px = x + Math.round(bx), py = y + Math.round(by);
            if (b.spark) {
                FletchingGui.blit(g, px - 2, py - 2, FletchingGui.sparkle(b.age / 2));
            } else {
                g.fill(px, py, px + 1, py + 1, argb(a, b.color));
            }
        }
    }

    /** Sounds and specks as an arrow passes its stages (the server plays the pick-up when it lands in the output). */
    private void listen(float t) {
        ItemStack rack = menu.rack();
        if (!ItemStack.matches(rack, lastRack) || t < lastT) {
            lastT = -1f;
        }
        lastRack = rack.copy();
        if (t < 0) {
            lastT = t;
            return;
        }
        boolean assemble = menu.rackMode() == FletchingRecipes.Mode.ASSEMBLE;
        if (assemble && crossed(HEAD_LAND, t)) {   // the head seats: a tap and a few chips
            sound(SoundEvents.WOODEN_BUTTON_CLICK_ON, 1.5f + random.nextFloat() * 0.2f, 0.25f);
            int c = headChip(specOf(rack).head());
            for (int k = 0; k < 5; k++) {
                bits.add(new Bit(FletchingGui.HEAD_X + 4 + random.nextFloat() * 8, FletchingGui.ARROW_CY - 3, (random.nextFloat() - 0.5f) * 2f,
                        -0.8f - random.nextFloat(), 0.18f, 8 + random.nextInt(6), c, false));
            }
        }
        if (coatOf(rack) != -1 && crossed(DRIP_LAND, t)) {
            sound(SoundEvents.POINTED_DRIPSTONE_DRIP_WATER, 1.3f + random.nextFloat() * 0.3f, 0.35f);
            for (int k = 0; k < 3; k++) {
                bits.add(new Bit(FletchingGui.NOZZLE_X + 1, FletchingGui.DRIP_LAND_Y, (random.nextFloat() - 0.5f) * 1.6f, -0.6f - random.nextFloat() * 0.4f,
                        0.2f, 5 + random.nextInt(4), lighten(coatOf(rack), 0.3f), false));
            }
        }
        if (crossed(FLY, t)) {
            sound(SoundEvents.ARROW_SHOOT, 1.8f + random.nextFloat() * 0.2f, 0.12f);
        }
        lastT = t;
    }

    private boolean crossed(float mark, float t) {
        return lastT < mark && t >= mark;
    }

    private static int headChip(Head h) {
        return switch (h) {
            case FLINT -> 0x9298A2;
            case IRON -> 0xDFE2E6;
            case GOLD -> 0xFDE27A;
            case GUNPOWDER -> 0x5A555A;
        };
    }

    // ------------------------------------------------------------------------------------------------ over the slots

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partial) {
        super.render(g, mouseX, mouseY, partial);
        drawFlight(g, partial);
        renderTooltip(g, mouseX, mouseY);
        if (hoveredSlot != null && hoveredSlot.hasItem()) {
            return;
        }
        double mx = mouseX - leftPos, my = mouseY - topPos;
        if (FletchingGui.BUTTON.contains(mx, my)) {
            g.renderComponentTooltip(font, buttonTooltip(), mouseX, mouseY);
        } else if (FletchingGui.VIAL.contains(mx, my)) {
            g.renderComponentTooltip(font, vialTooltip(), mouseX, mouseY);
        } else if (FletchingGui.QUILLS.contains(mx, my)) {
            g.renderComponentTooltip(font, quillTooltip(), mouseX, mouseY);
        } else if (FletchingGui.CARD.contains(mx, my) && !menu.preview().isEmpty()) {
            g.renderTooltip(font, menu.preview(), mouseX, mouseY);
        } else if (FletchingGui.RACK.contains(mx, my) && !menu.rack().isEmpty()) {
            g.renderTooltip(font, menu.rack(), mouseX, mouseY);
        }
    }

    /** The finished arrow, lifted off the rack, flies in an arc into the output. */
    private void drawFlight(GuiGraphics g, float partial) {
        float t = stage(partial);
        if (t < FLY) {
            return;
        }
        float u = easeInOut(Mth.clamp((t - FLY) / (1f - FLY), 0f, 1f));
        float scale = Mth.lerp(u, 2f, 1f);
        float fromX = FletchingGui.ARROW_CX - 8 * 2f, fromY = FletchingGui.ARROW_CY - 8 * 2f;
        float toX = FletchingTableMenu.OUTPUT_X, toY = FletchingTableMenu.OUTPUT_Y;
        float px = Mth.lerp(u, fromX, toX), py = Mth.lerp(u, fromY, toY) - 12f * Mth.sin(u * Mth.PI);
        g.pose().pushPose();
        g.pose().translate(leftPos + px, topPos + py, 200f);
        g.pose().scale(scale, scale, 1f);
        g.renderItem(menu.rack(), 0, 0);
        g.pose().popPose();
    }

    private List<Component> buttonTooltip() {
        List<Component> tip = new ArrayList<>();
        tip.add(Component.translatable(menu.running() ? "gui.winterworks.fletching.stop" : "gui.winterworks.fletching.start"));
        int p = menu.problem();
        if (!menu.running() && p != FletchingRecipes.OK) {
            tip.add(Component.translatable("gui.winterworks.fletching.problem." + p).withStyle(ChatFormatting.RED));
        } else if (!menu.running()) {
            tip.add(Component.translatable("gui.winterworks.fletching.start.hint", canMake()).withStyle(ChatFormatting.GRAY));
        }
        return tip;
    }

    private List<Component> vialTooltip() {
        List<Component> tip = new ArrayList<>();
        if (menu.charges() <= 0) {
            tip.add(Component.translatable("gui.winterworks.fletching.vial.empty"));
            tip.add(Component.translatable("gui.winterworks.fletching.vial.hint", FletchingRecipes.VIAL_SIZE, FletchingRecipes.GLOW_DOSES)
                    .withStyle(ChatFormatting.GRAY));
            return tip;
        }
        Component what = menu.vialCoat() == FletchingRecipes.Coat.GLOW ? Component.translatable("item.minecraft.glowstone_dust")
                : Component.translatable("gui.winterworks.fletching.vial.potion");
        tip.add(Component.translatable("gui.winterworks.fletching.vial", menu.charges(), what)
                .withColor(lighten(menu.vialColor(), 0.35f)));
        tip.add(Component.translatable("gui.winterworks.fletching.vial.discard").withStyle(ChatFormatting.DARK_GRAY));
        return tip;
    }

    private List<Component> quillTooltip() {
        List<Component> tip = new ArrayList<>();
        if (menu.quills() <= 0) {
            tip.add(Component.translatable("gui.winterworks.fletching.quills.empty", FletchingRecipes.QUILLS_PER_FEATHER));
            return tip;
        }
        tip.add(Component.translatable("gui.winterworks.fletching.quills", menu.quills(),
                Component.translatable("tooltip.winterworks.arrow.fletching." + menu.quillType().getSerializedName())));
        tip.add(Component.translatable("gui.winterworks.fletching.quills.discard").withStyle(ChatFormatting.DARK_GRAY));
        return tip;
    }

    @Override
    protected void renderLabels(GuiGraphics g, int mouseX, int mouseY) {
        g.drawString(font, title, titleLabelX, titleLabelY, 0xFF000000 | FletchingGui.LABEL_COLOR, false);
        g.drawString(font, playerInventoryTitle, inventoryLabelX, inventoryLabelY, 0xFF000000 | FletchingGui.LABEL_COLOR, false);
    }

    // ------------------------------------------------------------------------------------------------ input

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        double mx = mouseX - leftPos, my = mouseY - topPos;
        if (button == 0 && FletchingGui.BUTTON.contains(mx, my)) {
            if (canRun()) {
                press(FletchingTableMenu.BUTTON_RUN);
                pressAt = ticks;
            }
            return true;
        }
        if (button == 0 && Screen.hasShiftDown() && FletchingGui.VIAL.contains(mx, my) && menu.charges() > 0) {
            press(FletchingTableMenu.BUTTON_EMPTY_VIAL);
            return true;
        }
        if (button == 0 && Screen.hasShiftDown() && FletchingGui.QUILLS.contains(mx, my) && menu.quills() > 0) {
            press(FletchingTableMenu.BUTTON_EMPTY_QUILLS);
            return true;
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    private void press(int id) {
        if (minecraft != null && minecraft.gameMode != null) {
            minecraft.gameMode.handleInventoryButtonClick(menu.containerId, id);
            minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1f));
        }
    }

    private void sound(SoundEvent sound, float pitch, float volume) {
        if (minecraft != null) {
            minecraft.getSoundManager().play(SimpleSoundInstance.forUI(sound, pitch, volume));
        }
    }

    // ------------------------------------------------------------------------------------------------ colour and easing

    private static void tint(GuiGraphics g, int rgb, float alpha) {
        g.setColor((rgb >> 16 & 255) / 255f, (rgb >> 8 & 255) / 255f, (rgb & 255) / 255f, alpha);
    }

    static int argb(float alpha, int rgb) {
        return (int) (Mth.clamp(alpha, 0f, 1f) * 255) << 24 | rgb & 0xFFFFFF;
    }

    static int lighten(int rgb, float k) {
        int r = rgb >> 16 & 255, g = rgb >> 8 & 255, b = rgb & 255;
        return Math.round(r + (255 - r) * k) << 16 | Math.round(g + (255 - g) * k) << 8 | Math.round(b + (255 - b) * k);
    }

    static int darken(int rgb, float k) {
        return Math.round((rgb >> 16 & 255) * k) << 16 | Math.round((rgb >> 8 & 255) * k) << 8 | Math.round((rgb & 255) * k);
    }

    private static float easeOut(float u) {
        u = Mth.clamp(u, 0f, 1f);
        return 1f - (1f - u) * (1f - u) * (1f - u);
    }

    private static float easeInOut(float u) {
        return u * u * (3f - 2f * u);
    }
}
