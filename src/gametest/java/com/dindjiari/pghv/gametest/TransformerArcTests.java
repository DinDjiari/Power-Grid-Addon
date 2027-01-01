/*
 * Copyright 2026 DinDjiari
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
package com.dindjiari.pghv.gametest;

import com.dindjiari.pghv.Pghv;
import com.dindjiari.pghv.arc.ArcPhysics;
import com.dindjiari.pghv.arc.TransformerArcBehaviour;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;
import org.patryk3211.powergrid.collections.ModdedBlocks;
import org.patryk3211.powergrid.collections.ModdedItems;
import org.patryk3211.powergrid.electricity.transformer.TransformerBlockEntity;
import org.patryk3211.powergrid.electricity.transformer.TransformerMediumBlock;

/** Arc flash of high-voltage transformers (docs/LICHTBOGEN_SPEZIFIKATION.md). */
@GameTestHolder(Pghv.MOD_ID)
@PrefixGameTestTemplate(false)
public class TransformerArcTests {
    private static final BlockPos SOURCE = new BlockPos(2, 1, 2);
    /** Main part; the medium transformer covers x 7..8, y 1..2 at z 7, terminals on top. */
    private static final BlockPos MAIN = new BlockPos(7, 1, 7);
    /** Right in front of the transformer, about 1 block from the terminals. */
    private static final BlockPos CLOSE = new BlockPos(7, 1, 8);

    private static TransformerBlockEntity mediumTransformer(GameTestHelper helper) {
        BlockState base = ModdedBlocks.TRANSFORMER_MEDIUM.getDefaultState()
                .setValue(TransformerMediumBlock.HORIZONTAL_AXIS, Direction.Axis.X);
        for (int part = 0; part < 4; ++part)
            helper.setBlock(MAIN.relative(Direction.Axis.X, part & 1).above(part >> 1),
                    base.setValue(TransformerMediumBlock.PART, part));
        return helper.getBlockEntity(MAIN);
    }

    /** One coil on terminals 0/1, directly on a creative source. */
    private static void energize(GameTestHelper helper, float volts) {
        PghvTestUtil.floor(helper);
        mediumTransformer(helper).makePrimary(0, 1, 100, ModdedItems.WIRE.get());
        helper.runAfterDelay(2, () -> {
            PghvTestUtil.voltageSource(helper, SOURCE, volts);
            PghvTestUtil.wire(helper, SOURCE, 0, MAIN.above(), 0, 0.01f);
            PghvTestUtil.wire(helper, SOURCE, 1, MAIN.above(), 1, 0.01f);
        });
    }

    private static LivingEntity target(GameTestHelper helper, BlockPos pos) {
        // 100 health, so it survives several arcs
        return helper.spawnWithNoFreeWill(EntityType.IRON_GOLEM, pos);
    }

    private static boolean unharmed(LivingEntity e) {
        return e.getHealth() == e.getMaxHealth();
    }

    private static void assertHitByArc(GameTestHelper helper, LivingEntity e, double volts) {
        DamageSource source = e.getLastDamageSource();
        helper.assertTrue(source != null && source.is(TransformerArcBehaviour.DAMAGE), "hit by the arc, source " + source);
        float expected = ArcPhysics.damage(volts);
        PghvTestUtil.assertNear(helper, e.getMaxHealth() - e.getHealth(), expected, 0.02, "damage of one arc");
    }

    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void arcFormulas(GameTestHelper helper) {
        helper.assertValueEqual(ArcPhysics.reach(9_999), 0.0, "no arc below 10 kV");
        helper.assertValueEqual(ArcPhysics.reach(Double.NaN), 0.0, "no arc for an unsolved network");
        PghvTestUtil.assertNear(helper, ArcPhysics.reach(-10_000), 1.5, 1e-6, "reach at 10 kV (sign does not matter)");
        PghvTestUtil.assertNear(helper, ArcPhysics.reach(110_000), 4.97, 0.01, "reach at 110 kV");
        PghvTestUtil.assertNear(helper, ArcPhysics.reach(2_000_000), 8, 1e-6, "reach is capped");
        PghvTestUtil.assertNear(helper, ArcPhysics.damage(10_000), 6, 1e-6, "damage at 10 kV");
        // Earthed coil: only the live end counts. Without an earth both ends see the coil voltage.
        PghvTestUtil.assertNear(helper, ArcPhysics.terminalVoltage(20_000, 0), 20_000, 1e-9, "live end");
        helper.assertValueEqual(ArcPhysics.terminalVoltage(0, 20_000), 0.0, "earthed end");
        PghvTestUtil.assertNear(helper, ArcPhysics.terminalVoltage(10_000, -10_000), 20_000, 1e-9, "floating coil");
        helper.succeed();
    }

    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 120)
    public static void arcHitsWhoComesTooClose(GameTestHelper helper) {
        energize(helper, 20_000);
        LivingEntity golem = target(helper, CLOSE);
        helper.succeedWhen(() -> assertHitByArc(helper, golem, 20_000));
    }

    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 120)
    public static void arcNeedsHighVoltage(GameTestHelper helper) {
        energize(helper, 9_000);
        LivingEntity golem = target(helper, CLOSE);
        helper.runAfterDelay(80, () -> {
            helper.assertTrue(unharmed(golem), "9 kV must not arc");
            helper.succeed();
        });
    }

    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 120)
    public static void arcDoesNotReachFar(GameTestHelper helper) {
        energize(helper, 20_000);
        LivingEntity golem = target(helper, CLOSE.south(4));
        helper.runAfterDelay(80, () -> {
            helper.assertTrue(unharmed(golem), "20 kV must not arc over 4 blocks");
            helper.succeed();
        });
    }

    /** Step-up transformer, secondary without any earth: 1 kV in, 20 kV out, only the secondary arcs. */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 120)
    public static void arcFromFloatingSecondary(GameTestHelper helper) {
        PghvTestUtil.floor(helper);
        TransformerBlockEntity be = mediumTransformer(helper);
        be.makePrimary(0, 1, 10, ModdedItems.WIRE.get());
        be.makeSecondary(2, 3, 200, ModdedItems.WIRE.get());
        helper.runAfterDelay(2, () -> {
            PghvTestUtil.voltageSource(helper, SOURCE, 1_000);
            PghvTestUtil.wire(helper, SOURCE, 0, MAIN.above(), 0, 0.01f);
            PghvTestUtil.wire(helper, SOURCE, 1, MAIN.above(), 1, 0.01f);
        });
        LivingEntity golem = target(helper, CLOSE.east());
        helper.succeedWhen(() -> assertHitByArc(helper, golem, 20_000));
    }

    /**
     * Small transformer: its coil does not survive 10 kV in Power Grid, but it arcs when the whole circuit is that high
     * above earth (20 kV source on an earthing rod, 100 V across the coil).
     */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 120)
    public static void arcFromSmallTransformer(GameTestHelper helper) {
        PghvTestUtil.floor(helper);
        BlockPos supply = new BlockPos(5, 1, 2), rod = new BlockPos(2, 1, 1);
        helper.setBlock(rod, ModdedBlocks.GROUNDING_ROD.getDefaultState());
        helper.setBlock(MAIN, ModdedBlocks.TRANSFORMER_SMALL.getDefaultState());
        helper.<TransformerBlockEntity>getBlockEntity(MAIN).makePrimary(0, 1, 30, ModdedItems.WIRE.get());
        helper.runAfterDelay(2, () -> {
            PghvTestUtil.voltageSource(helper, SOURCE, 20_000);
            PghvTestUtil.voltageSource(helper, supply, 100);
            PghvTestUtil.wire(helper, rod, 0, SOURCE, 1, 0.01f);
            PghvTestUtil.wire(helper, SOURCE, 0, supply, 1, 0.01f);
            PghvTestUtil.wire(helper, supply, 0, MAIN, 0, 0.01f);
            PghvTestUtil.wire(helper, supply, 1, MAIN, 1, 0.01f);
        });
        LivingEntity golem = target(helper, CLOSE);
        helper.succeedWhen(() -> assertHitByArc(helper, golem, 20_000));
    }

    /** A rod near the transformer takes the arc although the golem is closer; without it the golem is hit. */
    private static void rodTest(GameTestHelper helper, BlockPos rodPos, BlockState rod) {
        energize(helper, 20_000);
        helper.setBlock(rodPos, rod);
        LivingEntity golem = target(helper, CLOSE);
        helper.runAfterDelay(80, () -> {
            helper.assertTrue(unharmed(golem), "the rod takes the arc");
            helper.setBlock(rodPos, Blocks.AIR);
            helper.succeedWhen(() -> assertHitByArc(helper, golem, 20_000));
        });
    }

    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 200)
    public static void arcGoesToGroundingRod(GameTestHelper helper) {
        rodTest(helper, MAIN.west(2), ModdedBlocks.GROUNDING_ROD.getDefaultState());
    }

    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 200)
    public static void arcGoesToLightningRod(GameTestHelper helper) {
        rodTest(helper, MAIN.above(3), Blocks.LIGHTNING_ROD.defaultBlockState());
    }

    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 120)
    public static void arcIgnoresFarRod(GameTestHelper helper) {
        energize(helper, 20_000);
        helper.setBlock(MAIN.north(5), ModdedBlocks.GROUNDING_ROD.getDefaultState());
        LivingEntity golem = target(helper, CLOSE);
        helper.succeedWhen(() -> assertHitByArc(helper, golem, 20_000));
    }

    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 200)
    public static void arcIsStoppedByGlass(GameTestHelper helper) {
        energize(helper, 20_000);
        LivingEntity golem = target(helper, CLOSE.south());
        for (int x = 5; x <= 10; ++x)
            for (int y = 1; y <= 5; ++y)
                helper.setBlock(new BlockPos(x, y, 8), Blocks.GLASS);
        helper.runAfterDelay(80, () -> {
            helper.assertTrue(unharmed(golem), "glass shields");
            for (int x = 5; x <= 10; ++x)
                for (int y = 1; y <= 5; ++y)
                    helper.setBlock(new BlockPos(x, y, 8), Blocks.AIR);
            helper.succeedWhen(() -> assertHitByArc(helper, golem, 20_000));
        });
    }
}
