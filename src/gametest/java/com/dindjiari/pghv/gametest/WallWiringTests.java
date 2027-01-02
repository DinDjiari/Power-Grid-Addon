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
import com.dindjiari.pghv.registry.PghvBlocks;
import com.dindjiari.pghv.registry.PghvDataComponents;
import com.dindjiari.pghv.wiring.InWallCable;
import com.dindjiari.pghv.wiring.InWallLaying;
import com.dindjiari.pghv.wiring.InWallRouting;
import com.dindjiari.pghv.wiring.WallBoxBlockEntity;
import com.dindjiari.pghv.wiring.WallDeviceBlock;
import com.dindjiari.pghv.wiring.WallDeviceBlockEntity;
import com.dindjiari.pghv.wiring.WallOutletBlock;
import com.dindjiari.pghv.wiring.WallOutletBlockEntity;
import com.dindjiari.pghv.wiring.WallSwitchBlock;
import com.dindjiari.pghv.wiring.WallSwitchBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;
import org.patryk3211.powergrid.collections.ModdedBlocks;
import org.patryk3211.powergrid.collections.ModdedDataComponents;
import org.patryk3211.powergrid.electricity.base.ElectricBlockEntity;
import org.patryk3211.powergrid.electricity.wire.BaseWireEntity;
import org.patryk3211.powergrid.electricity.wire.BlockWireEndpoint;

/**
 * In-wall installation: devices, laying with waypoints, switch function, auto route, outlet voltage, removal, reload.
 * Layout: stone wall z = 5 (x 0..13, y 1..3), devices at z = 4 facing north (out of the wall).
 */
@GameTestHolder(Pghv.MOD_ID)
@PrefixGameTestTemplate(false)
public class WallWiringTests {
    private static final Direction OUT = Direction.NORTH;
    private static final BlockPos BOX = new BlockPos(2, 2, 4);
    private static final BlockPos SWITCH = new BlockPos(6, 2, 4);
    private static final BlockPos LOAD_BOX = new BlockPos(11, 2, 4);
    private static final BlockPos SOURCE = new BlockPos(2, 1, 1);

    private static void wall(GameTestHelper helper) {
        PghvTestUtil.floor(helper);
        for (int x = 0; x <= 13; ++x)
            for (int y = 1; y <= 3; ++y)
                helper.setBlock(new BlockPos(x, y, 5), Blocks.STONE);
    }

    private static void device(GameTestHelper helper, BlockPos pos, Block block) {
        helper.setBlock(pos, block.defaultBlockState().setValue(WallDeviceBlock.HORIZONTAL_FACING, OUT));
    }

    private static Item wire() {
        return BuiltInRegistries.ITEM.get(WallDeviceBlockEntity.WIRE_ID);
    }

    private static FakePlayer layer(GameTestHelper helper, GameType mode, int wires) {
        FakePlayer p = PghvTestUtil.player(helper, mode, new BlockPos(6, 1, 2));
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(wire(), wires));
        return p;
    }

    /** 230 V source on the box terminals (L = 0, N = 1). */
    private static void feed(GameTestHelper helper) {
        PghvTestUtil.voltageSource(helper, SOURCE, 230f);
    }

    private static void feedWires(GameTestHelper helper) {
        PghvTestUtil.wire(helper, SOURCE, 0, BOX, 0, 0.01f);
        PghvTestUtil.wire(helper, SOURCE, 1, BOX, 1, 0.01f);
    }

    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void wallDevicesTerminalsAndPorts(GameTestHelper helper) {
        wall(helper);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        device(helper, SWITCH, PghvBlocks.WALL_SWITCH.get());
        device(helper, new BlockPos(8, 2, 4), PghvBlocks.WALL_BUTTON.get());
        device(helper, new BlockPos(9, 2, 4), PghvBlocks.OUTLET_EU.get());
        device(helper, new BlockPos(10, 2, 4), PghvBlocks.OUTLET_US.get());
        helper.runAfterDelay(2, () -> {
            WallSwitchBlockEntity sw = helper.getBlockEntity(SWITCH);
            helper.assertTrue(sw.getElectricBehaviour().hasTerminal(3), "switch has 4 terminals");
            helper.assertValueEqual(((WallSwitchBlock) PghvBlocks.WALL_SWITCH.get()).portCount(), 2, "switch ports");
            WallBoxBlockEntity box = helper.getBlockEntity(BOX);
            helper.assertTrue(box.getElectricBehaviour().hasTerminal(1), "box has 2 terminals");
            helper.assertValueEqual(((WallOutletBlock) PghvBlocks.OUTLET_EU.get()).nominalVoltage(), 230.0, "EU nominal");
            helper.assertValueEqual(((WallOutletBlock) PghvBlocks.OUTLET_US.get()).nominalVoltage(), 120.0, "US nominal");
            helper.assertValueEqual(WallOutletBlockEntity.status(229, 230), "ok", "status ok");
            helper.assertValueEqual(WallOutletBlockEntity.status(120, 230), "under", "status under");
            helper.assertValueEqual(WallOutletBlockEntity.status(230, 120), "over", "status over");
            helper.assertValueEqual(WallOutletBlockEntity.status(1, 120), "dead", "status dead");
            helper.succeed();
        });
    }

    /** Box -> (waypoint) -> switch -> load box; switch off: no voltage at the load, on: 230 V. Wire items used by length. */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 200)
    public static void switchControlsLoadOverInWallCables(GameTestHelper helper) {
        wall(helper);
        feed(helper);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        device(helper, SWITCH, PghvBlocks.WALL_SWITCH.get());
        device(helper, LOAD_BOX, PghvBlocks.WALL_BOX.get());
        helper.runAfterDelay(3, () -> {
            feedWires(helper);
            PghvTestUtil.wire(helper, LOAD_BOX, 0, LOAD_BOX, 1, 100f); // the "lamp"
            FakePlayer p = layer(helper, GameType.SURVIVAL, 64);
            PghvTestUtil.use(helper, p, BOX, OUT);
            helper.assertTrue(p.getMainHandItem().has(PghvDataComponents.INWALL_LAYING.get()), "laying started");
            PghvTestUtil.use(helper, p, new BlockPos(4, 3, 5), OUT); // waypoint in the wall
            helper.assertValueEqual(InWallLaying.points(p.getMainHandItem().get(PghvDataComponents.INWALL_LAYING.get())).size(),
                    1, "one waypoint");
            PghvTestUtil.use(helper, p, SWITCH, OUT);
            helper.assertFalse(p.getMainHandItem().has(PghvDataComponents.INWALL_LAYING.get()), "laying finished");
            WallBoxBlockEntity box = helper.getBlockEntity(BOX);
            helper.assertValueEqual(box.getOwned().size(), 1, "box owns the first cable");
            InWallCable c1 = box.getOwned().get(0);
            helper.assertValueEqual(c1.portB(), 0, "first cable on the switch input");
            helper.assertValueEqual(p.getMainHandItem().getCount(), 64 - c1.wires(), "wires used by length");
            helper.assertTrue(c1.wires() == InWallLaying.wiresFor(helper.getLevel(), c1.length()), "wire count from length");

            PghvTestUtil.use(helper, p, SWITCH, OUT);
            PghvTestUtil.use(helper, p, LOAD_BOX, OUT);
            WallSwitchBlockEntity sw = helper.getBlockEntity(SWITCH);
            helper.assertValueEqual(sw.getOwned().size(), 1, "switch owns the second cable");
            helper.assertValueEqual(sw.getOwned().get(0).portA(), 1, "second cable on the switch output");
        });
        helper.runAfterDelay(40, () -> {
            WallBoxBlockEntity load = helper.getBlockEntity(LOAD_BOX);
            helper.assertTrue(Math.abs(load.portVoltage(0)) < 1.0, "switch off: no voltage at the load, is " + load.portVoltage(0));
            FakePlayer hand = PghvTestUtil.player(helper, GameType.SURVIVAL, new BlockPos(6, 1, 2));
            PghvTestUtil.use(helper, hand, SWITCH, OUT);
            helper.assertTrue(helper.getBlockState(SWITCH).getValue(WallSwitchBlock.POWERED), "switch on");
        });
        helper.runAfterDelay(80, () -> {
            WallBoxBlockEntity load = helper.getBlockEntity(LOAD_BOX);
            helper.assertTrue(Math.abs(load.portVoltage(0)) > 200.0, "switch on: 230 V at the load, is " + load.portVoltage(0));
            helper.succeed();
        });
    }

    /** Key R: auto route from the box through the wall to an outlet; outlet shows 230 V (ok). */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 200)
    public static void autoRouteToOutlet(GameTestHelper helper) {
        wall(helper);
        feed(helper);
        BlockPos outlet = new BlockPos(10, 2, 4);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        device(helper, outlet, PghvBlocks.OUTLET_EU.get());
        helper.runAfterDelay(3, () -> {
            feedWires(helper);
            FakePlayer p = layer(helper, GameType.SURVIVAL, 64);
            PghvTestUtil.use(helper, p, BOX, OUT);
            InWallLaying.autoRoute(p, helper.absolutePos(outlet));
            WallBoxBlockEntity box = helper.getBlockEntity(BOX);
            helper.assertValueEqual(box.getOwned().size(), 1, "auto route laid one cable");
            InWallCable c = box.getOwned().get(0);
            for (Vec3 pt : c.points())
                helper.assertTrue(InWallRouting.isWall(helper.getLevel(), BlockPos.containing(pt)), "waypoint inside the wall: " + pt);
            WallOutletBlockEntity o = helper.getBlockEntity(outlet);
            helper.assertValueEqual(o.incomingCount(), 1, "outlet knows the cable");
        });
        helper.runAfterDelay(40, () -> {
            WallOutletBlockEntity o = helper.getBlockEntity(outlet);
            helper.assertValueEqual(WallOutletBlockEntity.status(o.portVoltage(0), o.nominal()), "ok",
                    "outlet voltage ok, is " + o.portVoltage(0));
            helper.succeed();
        });
    }

    /** Breaking the far end drops the wire items there and removes the cable; reload keeps cables. */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 200)
    public static void removalDropsWireAndReloadKeepsCable(GameTestHelper helper) {
        wall(helper);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        device(helper, SWITCH, PghvBlocks.WALL_SWITCH.get());
        BlockPos outlet = new BlockPos(9, 2, 4);
        device(helper, outlet, PghvBlocks.OUTLET_US.get());
        helper.runAfterDelay(3, () -> {
            FakePlayer p = layer(helper, GameType.SURVIVAL, 64);
            PghvTestUtil.use(helper, p, BOX, OUT);
            PghvTestUtil.use(helper, p, SWITCH, OUT);
            PghvTestUtil.use(helper, p, BOX, OUT);
            PghvTestUtil.use(helper, p, outlet, OUT);
            WallBoxBlockEntity box = helper.getBlockEntity(BOX);
            helper.assertValueEqual(box.getOwned().size(), 2, "two cables");
            int toSwitch = box.getOwned().get(0).wires();
            WallBoxBlockEntity reloaded = PghvTestUtil.reload(helper, BOX);
            helper.assertValueEqual(reloaded.getOwned().size(), 2, "cables survive reload");
            helper.destroyBlock(SWITCH);
            helper.assertValueEqual(((WallBoxBlockEntity) helper.getBlockEntity(BOX)).getOwned().size(), 1, "cable to the switch removed");
            helper.assertValueEqual(PghvTestUtil.countDrops(helper, wire()), toSwitch, "wire items dropped once");
            helper.succeed();
        });
    }

    /** Sneak + right-click into the air cancels; the button switches off by itself. */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 100)
    public static void cancelAndButton(GameTestHelper helper) {
        wall(helper);
        BlockPos button = new BlockPos(7, 2, 4);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        device(helper, button, PghvBlocks.WALL_BUTTON.get());
        helper.runAfterDelay(3, () -> {
            FakePlayer p = layer(helper, GameType.SURVIVAL, 8);
            PghvTestUtil.use(helper, p, BOX, OUT);
            p.setShiftKeyDown(true);
            p.gameMode.useItem(p, helper.getLevel(), p.getMainHandItem(), InteractionHand.MAIN_HAND);
            p.setShiftKeyDown(false);
            helper.assertFalse(p.getMainHandItem().has(PghvDataComponents.INWALL_LAYING.get()), "cancelled");
            helper.assertValueEqual(p.getMainHandItem().getCount(), 8, "nothing used");
            FakePlayer hand = PghvTestUtil.player(helper, GameType.SURVIVAL, new BlockPos(7, 1, 2));
            PghvTestUtil.use(helper, hand, button, OUT);
            helper.assertTrue(helper.getBlockState(button).getValue(WallSwitchBlock.POWERED), "button pressed");
        });
        helper.runAfterDelay(3 + WallSwitchBlock.BUTTON_TICKS + 5, () -> {
            helper.assertFalse(helper.getBlockState(button).getValue(WallSwitchBlock.POWERED), "button released");
            helper.succeed();
        });
    }

    /** EU 230 V bulb in a Power Grid light fixture, switched over in-wall cables: full power, not burned. */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 300)
    public static void euBulbInPowerGridFixture(GameTestHelper helper) {
        wall(helper);
        feed(helper);
        BlockPos fixture = new BlockPos(10, 2, 4);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        device(helper, SWITCH, PghvBlocks.WALL_SWITCH.get());
        helper.setBlock(fixture, org.patryk3211.powergrid.collections.ModdedBlocks.LIGHT_FIXTURE.getDefaultState());
        helper.runAfterDelay(3, () -> {
            feedWires(helper);
            FakePlayer p = layer(helper, GameType.CREATIVE, 1);
            var fx = (org.patryk3211.powergrid.electricity.light.fixture.AbstractLightFixtureBlockEntity) helper.getBlockEntity(fixture);
            helper.assertTrue(fx.replaceBulb(p, InteractionHand.MAIN_HAND,
                    new ItemStack(com.dindjiari.pghv.registry.PghvItems.EU_LIGHT_BULB.get())), "bulb inserted");
            PghvTestUtil.use(helper, p, BOX, OUT);
            PghvTestUtil.use(helper, p, SWITCH, OUT);
            PghvTestUtil.use(helper, p, SWITCH, OUT);
            PghvTestUtil.use(helper, p, fixture, OUT);
            WallSwitchBlockEntity sw = helper.getBlockEntity(SWITCH);
            helper.assertValueEqual(sw.getOwned().size(), 1, "switch feeds the fixture");
            FakePlayer hand = PghvTestUtil.player(helper, GameType.SURVIVAL, new BlockPos(6, 1, 2));
            PghvTestUtil.use(helper, hand, SWITCH, OUT);
        });
        helper.runAfterDelay(200, () -> {
            var fx = (org.patryk3211.powergrid.electricity.light.fixture.AbstractLightFixtureBlockEntity) helper.getBlockEntity(fixture);
            helper.assertTrue(fx.getBulbState() != null && !fx.getBulbState().isBurned(), "230 V bulb survives 230 V");
            helper.assertValueEqual(helper.getBlockState(fixture).getValue(
                    org.patryk3211.powergrid.electricity.light.fixture.LightFixtureBlock.POWER), 2, "full power");
            helper.succeed();
        });
    }

    /**
     * Wall connector (Tom 2026-10-29): extra terminal in the wall below the device; right-click with an empty hand
     * switches it between L and N. Box connector (L) + box N terminal -> load box: 230 V; connector on N: 0 V.
     */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 200)
    public static void wallConnectorSwitchesLineNeutral(GameTestHelper helper) {
        wall(helper);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        device(helper, LOAD_BOX, PghvBlocks.WALL_BOX.get());
        WallDeviceBlock<?> block = (WallDeviceBlock<?>) PghvBlocks.WALL_BOX.get();
        int connector = block.wallConnector();
        helper.runAfterDelay(2, () -> {
            helper.assertValueEqual(connector, 2, "wall box: connector is terminal 2");
            feed(helper);
            feedWires(helper);
            PghvTestUtil.wire(helper, BOX, connector, LOAD_BOX, 0, 0.01f);
            PghvTestUtil.wire(helper, BOX, 1, LOAD_BOX, 1, 0.01f);
        });
        helper.runAfterDelay(40, () -> {
            WallBoxBlockEntity load = helper.getBlockEntity(LOAD_BOX);
            helper.assertTrue(Math.abs(load.portVoltage(0)) > 200.0, "connector on L: 230 V at the load, is " + load.portVoltage(0));
            // right-click with an empty hand on the connector (north-local x 7..9, y 0..2, z 14..16; facing north)
            FakePlayer p = PghvTestUtil.player(helper, GameType.SURVIVAL, BOX.relative(OUT, 2));
            BlockPos abs = helper.absolutePos(BOX);
            Vec3 hit = Vec3.atLowerCornerOf(abs).add(0.5, 1 / 16.0, 14 / 16.0);
            p.gameMode.useItemOn(p, helper.getLevel(), ItemStack.EMPTY, InteractionHand.MAIN_HAND,
                    new BlockHitResult(hit, OUT, abs, false));
            helper.assertTrue(helper.getBlockState(BOX).getValue(WallDeviceBlock.WALL_NEUTRAL), "connector switched to N");
        });
        helper.runAfterDelay(80, () -> {
            WallBoxBlockEntity load = helper.getBlockEntity(LOAD_BOX);
            helper.assertTrue(Math.abs(load.portVoltage(0)) < 1.0, "connector on N: no voltage at the load, is " + load.portVoltage(0));
            helper.succeed();
        });
    }

    /** Insulated wire on the visible pins of the wall box starts an in-wall cable (Tom: cables could not be laid). */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 60)
    public static void insulatedWireOnBoxPinStartsInWallCable(GameTestHelper helper) {
        wall(helper);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        helper.runAfterDelay(2, () -> {
            FakePlayer p = layer(helper, GameType.SURVIVAL, 16);
            BlockPos abs = helper.absolutePos(BOX);
            Vec3 hit = Vec3.atLowerCornerOf(abs).add(5.5 / 16, 8 / 16.0, 11 / 16.0); // front face of the L pin
            p.gameMode.useItemOn(p, helper.getLevel(), p.getMainHandItem(), InteractionHand.MAIN_HAND,
                    new BlockHitResult(hit, OUT, abs, false));
            helper.assertTrue(InWallLaying.laying(p.getMainHandItem()) != null, "laying started on the pin");
            helper.succeed();
        });
    }

    /** Held stack smaller than the cable needs: the rest comes from the inventory, no wire is gained when it is removed. */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 60)
    public static void wireTakenFromWholeInventory(GameTestHelper helper) {
        wall(helper);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        device(helper, LOAD_BOX, PghvBlocks.WALL_BOX.get());
        helper.runAfterDelay(2, () -> {
            FakePlayer p = layer(helper, GameType.SURVIVAL, 1);
            p.getInventory().setItem(9, new ItemStack(wire(), 63));
            PghvTestUtil.use(helper, p, BOX, OUT);
            PghvTestUtil.use(helper, p, LOAD_BOX, OUT);
            WallBoxBlockEntity box = helper.getBlockEntity(BOX);
            helper.assertValueEqual(box.getOwned().size(), 1, "cable laid");
            int wires = box.getOwned().get(0).wires();
            helper.assertTrue(wires > 1, "cable needs more than the held stack");
            helper.assertValueEqual(p.getInventory().countItem(wire()), 64 - wires, "wire left in the inventory");
            helper.destroyBlock(LOAD_BOX);
            helper.assertValueEqual(p.getInventory().countItem(wire()) + PghvTestUtil.countDrops(helper, wire()), 64,
                    "wire after removing the cable");
            helper.succeed();
        });
    }

    /** Right-click with the held wire on the front of the L pin of a north-facing wall box. */
    private static void usePin(GameTestHelper helper, FakePlayer p, BlockPos box) {
        BlockPos abs = helper.absolutePos(box);
        Vec3 hit = Vec3.atLowerCornerOf(abs).add(5.5 / 16, 8 / 16.0, 11 / 16.0);
        p.gameMode.useItemOn(p, helper.getLevel(), p.getMainHandItem(), InteractionHand.MAIN_HAND,
                new BlockHitResult(hit, OUT, abs, false));
    }

    /** Sneak + click on the visible pins: normal Power Grid wire between two boxes, no in-wall cable. */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 60)
    public static void sneakOnPinsLaysPowerGridWire(GameTestHelper helper) {
        wall(helper);
        BlockPos second = new BlockPos(5, 2, 4);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        device(helper, second, PghvBlocks.WALL_BOX.get());
        helper.runAfterDelay(2, () -> {
            FakePlayer p = layer(helper, GameType.SURVIVAL, 16);
            p.setShiftKeyDown(true);
            usePin(helper, p, BOX);
            helper.assertTrue(InWallLaying.laying(p.getMainHandItem()) == null, "no in-wall cable started");
            helper.assertTrue(p.getMainHandItem().has(ModdedDataComponents.CONNECTION_DATA.get()), "Power Grid wire started");
            usePin(helper, p, second);
            helper.assertFalse(p.getMainHandItem().has(ModdedDataComponents.CONNECTION_DATA.get()), "Power Grid wire finished");
            helper.assertValueEqual(helper.getLevel().getEntitiesOfClass(BaseWireEntity.class, helper.getBounds()).size(), 1,
                    "Power Grid wires between the boxes");
            WallBoxBlockEntity box = helper.getBlockEntity(BOX);
            helper.assertValueEqual(box.getOwned().size(), 0, "in-wall cables");
            helper.succeed();
        });
    }

    private static double volts(GameTestHelper helper, BlockPos pos, int a, int b) {
        var na = new BlockWireEndpoint(helper.absolutePos(pos), a).getNode(helper.getLevel());
        var nb = new BlockWireEndpoint(helper.absolutePos(pos), b).getNode(helper.getLevel());
        return Math.abs(na.getVoltage() - nb.getVoltage());
    }

    /** Box (230 V) -> in-wall cable -> Power Grid light fixture; change at tick 31, voltage must be back at tick 70. */
    private static void targetChange(GameTestHelper helper, Runnable change) {
        wall(helper);
        feed(helper);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        helper.setBlock(FIXTURE, ModdedBlocks.LIGHT_FIXTURE.getDefaultState());
        helper.runAfterDelay(3, () -> {
            feedWires(helper);
            FakePlayer p = layer(helper, GameType.CREATIVE, 1);
            PghvTestUtil.use(helper, p, BOX, OUT);
            PghvTestUtil.use(helper, p, FIXTURE, OUT);
        });
        helper.runAfterDelay(31, () -> {
            helper.assertTrue(volts(helper, FIXTURE, 0, 1) > 200, "230 V before the change, is " + volts(helper, FIXTURE, 0, 1));
            change.run();
        });
        helper.runAfterDelay(70, () -> {
            WallBoxBlockEntity box = helper.getBlockEntity(BOX);
            helper.assertValueEqual(box.getOwned().size(), 1, "cable still there");
            helper.assertTrue(volts(helper, FIXTURE, 0, 1) > 200, "230 V after the change, is " + volts(helper, FIXTURE, 0, 1));
            helper.succeed();
        });
    }

    private static final BlockPos FIXTURE = new BlockPos(10, 2, 4);

    /** Target broken and placed again at once (before the cable checks its end): the cable reconnects. */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 120)
    public static void cableReconnectsToReplacedTarget(GameTestHelper helper) {
        targetChange(helper, () -> {
            helper.destroyBlock(FIXTURE);
            helper.setBlock(FIXTURE, ModdedBlocks.LIGHT_FIXTURE.getDefaultState());
        });
    }

    /** Power Grid rebuilds the target's circuit with new nodes (contactor pulled in by its neighbour, circuit board). */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 120)
    public static void cableReconnectsAfterCircuitRebuild(GameTestHelper helper) {
        targetChange(helper, () -> ((ElectricBlockEntity) helper.getBlockEntity(FIXTURE)).getElectricBehaviour().rebuildCircuit(true));
    }

    /** The auto route packet only works on blocks the player can reach (the client sends the block under the crosshair). */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 60)
    public static void autoRouteOnlyWithinReach(GameTestHelper helper) {
        wall(helper);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        device(helper, LOAD_BOX, PghvBlocks.OUTLET_EU.get());
        helper.runAfterDelay(3, () -> {
            FakePlayer p = layer(helper, GameType.SURVIVAL, 64);
            PghvTestUtil.use(helper, p, BOX, OUT);
            Vec3 away = helper.absoluteVec(Vec3.atBottomCenterOf(new BlockPos(2, 1, 2)));
            p.moveTo(away.x, away.y, away.z, 0, 0);
            InWallLaying.autoRoute(p, helper.absolutePos(LOAD_BOX));
            WallBoxBlockEntity box = helper.getBlockEntity(BOX);
            helper.assertValueEqual(box.getOwned().size(), 0, "cables to an outlet 9 blocks away");
            Vec3 near = helper.absoluteVec(Vec3.atBottomCenterOf(LOAD_BOX.relative(OUT, 3)));
            p.moveTo(near.x, near.y, near.z, 0, 0);
            InWallLaying.autoRoute(p, helper.absolutePos(LOAD_BOX));
            helper.assertValueEqual(box.getOwned().size(), 1, "cables from in front of the outlet");
            helper.succeed();
        });
    }

    private static FakePlayer layingFrom(GameTestHelper helper, BlockPos absStart, String dimension) {
        FakePlayer p = layer(helper, GameType.CREATIVE, 1);
        PghvTestUtil.use(helper, p, BOX, OUT);
        CompoundTag t = InWallLaying.laying(p.getMainHandItem()).copy();
        t.putLong("S", absStart.asLong());
        t.putString("D", dimension);
        p.getMainHandItem().set(PghvDataComponents.INWALL_LAYING.get(), t);
        return p;
    }

    /** Cable started in another dimension: key R cancels it like a click does. */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 60)
    public static void autoRouteNotFromOtherDimension(GameTestHelper helper) {
        wall(helper);
        BlockPos outlet = new BlockPos(9, 2, 4);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        device(helper, outlet, PghvBlocks.OUTLET_EU.get());
        helper.runAfterDelay(3, () -> {
            FakePlayer p = layingFrom(helper, helper.absolutePos(BOX), "minecraft:the_nether");
            InWallLaying.autoRoute(p, helper.absolutePos(outlet));
            WallBoxBlockEntity box = helper.getBlockEntity(BOX);
            helper.assertValueEqual(box.getOwned().size(), 0, "cables started in the nether");
            helper.assertTrue(InWallLaying.laying(p.getMainHandItem()) == null, "laying cancelled");
            helper.succeed();
        });
    }

    /** Key R far away from the start: no chunk is loaded for the search. */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 60)
    public static void autoRouteLoadsNoChunks(GameTestHelper helper) {
        wall(helper);
        BlockPos outlet = new BlockPos(9, 2, 4);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        device(helper, outlet, PghvBlocks.OUTLET_EU.get());
        helper.runAfterDelay(3, () -> {
            ServerLevel level = helper.getLevel();
            BlockPos farStart = helper.absolutePos(BOX).offset(20000, 0, 0);
            BlockPos farRoute = helper.absolutePos(BOX).offset(40000, 0, 0);
            helper.assertFalse(level.isLoaded(farStart) || level.isLoaded(farRoute), "far chunks not loaded before");
            FakePlayer p = layingFrom(helper, farStart, level.dimension().location().toString());
            InWallLaying.autoRoute(p, helper.absolutePos(outlet));
            helper.assertFalse(level.isLoaded(farStart), "chunk of the start loaded by key R");
            InWallRouting.route(level, farRoute, farRoute.east(3));
            helper.assertFalse(level.isLoaded(farRoute), "chunk loaded by the route search");
            helper.succeed();
        });
    }

    /** Spectators change nothing: wall connector stays, no cable is started. */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 60)
    public static void spectatorCannotSwitchConnectorOrLay(GameTestHelper helper) {
        wall(helper);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        helper.runAfterDelay(2, () -> {
            FakePlayer p = PghvTestUtil.player(helper, GameType.SPECTATOR, BOX.relative(OUT, 2));
            BlockPos abs = helper.absolutePos(BOX);
            p.gameMode.useItemOn(p, helper.getLevel(), ItemStack.EMPTY, InteractionHand.MAIN_HAND,
                    new BlockHitResult(Vec3.atLowerCornerOf(abs).add(0.5, 1 / 16.0, 14 / 16.0), OUT, abs, false));
            helper.assertFalse(helper.getBlockState(BOX).getValue(WallDeviceBlock.WALL_NEUTRAL), "connector switched by a spectator");
            p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(wire(), 8));
            PghvTestUtil.use(helper, p, BOX, OUT);
            helper.assertTrue(InWallLaying.laying(p.getMainHandItem()) == null, "cable started by a spectator");
            helper.succeed();
        });
    }

    /** Outlet behind an open switch, nothing plugged in: no voltage shown. */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 100)
    public static void outletBehindOpenSwitchIsDead(GameTestHelper helper) {
        wall(helper);
        feed(helper);
        BlockPos outlet = new BlockPos(9, 2, 4);
        device(helper, BOX, PghvBlocks.WALL_BOX.get());
        device(helper, SWITCH, PghvBlocks.WALL_SWITCH.get());
        device(helper, outlet, PghvBlocks.OUTLET_EU.get());
        helper.runAfterDelay(3, () -> {
            feedWires(helper);
            FakePlayer p = layer(helper, GameType.CREATIVE, 1);
            PghvTestUtil.use(helper, p, BOX, OUT);
            PghvTestUtil.use(helper, p, SWITCH, OUT);
            PghvTestUtil.use(helper, p, SWITCH, OUT);
            PghvTestUtil.use(helper, p, outlet, OUT);
        });
        helper.runAfterDelay(60, () -> {
            WallOutletBlockEntity o = helper.getBlockEntity(outlet);
            helper.assertValueEqual(o.incomingCount(), 1, "outlet connected");
            helper.assertValueEqual(WallOutletBlockEntity.status(o.portVoltage(0), o.nominal()), "dead",
                    "outlet behind an open switch, " + o.portVoltage(0) + " V");
            helper.succeed();
        });
    }
}
