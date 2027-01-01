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
import com.dindjiari.pghv.block.HvCoolingFanBlock;
import com.dindjiari.pghv.block.entity.HvCoolingFanBlockEntity;
import com.dindjiari.pghv.registry.PghvBlockEntities;
import com.dindjiari.pghv.registry.PghvBlocks;
import com.dindjiari.pghv.registry.PghvItems;
import com.simibubi.create.content.schematics.requirement.ItemRequirement;
import com.simibubi.create.foundation.utility.BlockHelper;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Vec3i;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.event.level.ExplosionEvent;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;
import org.patryk3211.powergrid.collections.ModdedBlocks;
import org.patryk3211.powergrid.electricity.base.ThermalBehaviour;
import org.patryk3211.powergrid.electricity.creative.CreativeSourceBlockEntity;
import org.patryk3211.powergrid.electricity.transformer.TransformerBlockEntity;
import org.patryk3211.powergrid.electricity.transformer.TransformerMediumBlock;

import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.function.Consumer;
import java.util.stream.IntStream;

@GameTestHolder(Pghv.MOD_ID)
@PrefixGameTestTemplate(false)
public class CoolingFanTests {
    private static final BlockPos FREE = new BlockPos(7, 1, 7);

    // ---- helpers ----

    /** Places a fan like a player clicking the top of the floor below {@code pos}, fan front = {@code facing}. */
    private static FakePlayer placeOnFloor(GameTestHelper helper, BlockPos pos, Direction facing) {
        FakePlayer player = PghvTestUtil.player(helper, GameType.SURVIVAL, pos.relative(facing, 3));
        player.setYRot(facing.getOpposite().toYRot());
        player.setYHeadRot(player.getYRot());
        player.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND, new ItemStack(PghvItems.COOLING_FAN.get(), 4));
        PghvTestUtil.use(helper, player, pos.below(), Direction.UP);
        return player;
    }

    /** Asserts a complete fan with main part at {@code main}; returns the main state. */
    private static BlockState assertFan(GameTestHelper helper, BlockPos main, Direction facing, int slot) {
        for (int part = 0; part < 4; ++part) {
            BlockPos cell = HvCoolingFanBlock.cellOf(main, facing, part);
            BlockState state = helper.getBlockState(cell);
            if (!state.is(PghvBlocks.COOLING_FAN.get())) {
                helper.fail("fan part " + part + " missing (facing " + facing + ")", cell);
                return state;
            }
            helper.assertValueEqual(state.getValue(HvCoolingFanBlock.FACING), facing, "facing of part " + part);
            helper.assertValueEqual(state.getValue(HvCoolingFanBlock.PART), part, "part index at " + cell);
            helper.assertValueEqual(state.getValue(HvCoolingFanBlock.SLOT), slot, "slot of part " + part);
            net.minecraft.world.level.block.entity.BlockEntity be = helper.getLevel().getBlockEntity(helper.absolutePos(cell));
            net.minecraft.world.level.block.entity.BlockEntityType<?> expected = part == 0 ? PghvBlockEntities.COOLING_FAN.get()
                    : part == 1 ? PghvBlockEntities.COOLING_FAN_PART.get() : PghvBlockEntities.COOLING_FAN_TOP.get();
            helper.assertTrue(be != null && be.getType() == expected,
                    "main block entity on part 0, air cell on part 1, value box on parts 2/3 (part " + part + " has " + be + ")");
        }
        return helper.getBlockState(main);
    }

    private static void clearFan(GameTestHelper helper, BlockPos main, Direction facing) {
        for (int part = 3; part >= 0; --part)
            helper.setBlock(HvCoolingFanBlock.cellOf(main, facing, part), Blocks.AIR);
        helper.killAllEntitiesOfClass(ItemEntity.class);
    }

    /** Medium transformer with origin (part 0) at {@code origin}, parts along +axis and +y. */
    private static void placeTransformer(GameTestHelper helper, BlockPos origin, Direction.Axis axis) {
        BlockState base = ModdedBlocks.TRANSFORMER_MEDIUM.getDefaultState()
                .setValue(TransformerMediumBlock.HORIZONTAL_AXIS, axis);
        for (int part = 0; part < 4; ++part) {
            BlockPos cell = origin.relative(axis, part & 1).above((part & 2) >> 1);
            helper.setBlock(cell, base.setValue(TransformerMediumBlock.PART, part));
        }
    }

    // ---- placement ----

    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void fanPlaceFreeAllDirections(GameTestHelper helper) {
        PghvTestUtil.floor(helper);
        for (Direction facing : Direction.Plane.HORIZONTAL) {
            placeOnFloor(helper, FREE, facing);
            assertFan(helper, FREE, facing, 2);
            clearFan(helper, FREE, facing);
        }
        helper.succeed();
    }

    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void fanPlaceBlocked(GameTestHelper helper) {
        PghvTestUtil.floor(helper);
        Direction facing = Direction.NORTH;
        BlockPos blocker = HvCoolingFanBlock.cellOf(FREE, facing, 3);
        helper.setBlock(blocker, Blocks.STONE);
        FakePlayer player = placeOnFloor(helper, FREE, facing);
        for (int part = 0; part < 3; ++part)
            helper.assertBlockNotPresent(PghvBlocks.COOLING_FAN.get(), HvCoolingFanBlock.cellOf(FREE, facing, part));
        helper.assertValueEqual(player.getMainHandItem().getCount(), 4, "fan items after blocked placement");
        helper.succeed();
    }

    /** Clicking any of the four transformer cells on a large face must snap the fan onto the 2x2 face. */
    private static void snapAllCells(GameTestHelper helper, Direction.Axis axis) {
        PghvTestUtil.floor(helper);
        BlockPos origin = new BlockPos(6, 1, 6);
        placeTransformer(helper, origin, axis);
        for (Direction side : Direction.Plane.HORIZONTAL) {
            if (side.getAxis() == axis)
                continue;
            for (int trafoPart = 0; trafoPart < 4; ++trafoPart) {
                BlockPos clicked = origin.relative(axis, trafoPart & 1).above((trafoPart & 2) >> 1);
                FakePlayer player = PghvTestUtil.player(helper, GameType.SURVIVAL, origin.relative(side, 4));
                player.setYRot(side.getOpposite().toYRot());
                player.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND, new ItemStack(PghvItems.COOLING_FAN.get()));
                PghvTestUtil.use(helper, player, clicked, side);

                // Expected main cell: in front of the transformer column that lies "left" seen from the front.
                Direction right = side.getCounterClockWise();
                BlockPos main = (right.getAxisDirection() == Direction.AxisDirection.POSITIVE ? origin : origin.relative(axis, 1))
                        .relative(side);
                assertFan(helper, main, side, 2);
                for (int part = 0; part < 4; ++part) {
                    BlockPos behind = HvCoolingFanBlock.cellOf(main, side, part).relative(side.getOpposite());
                    helper.assertBlockPresent(ModdedBlocks.TRANSFORMER_MEDIUM.get(), behind);
                }
                HvCoolingFanBlockEntity fan = helper.getBlockEntity(main);
                helper.assertValueEqual(fan.findTransformers().size(), 1, "transformers found behind fan");
                clearFan(helper, main, side);
            }
        }
        helper.succeed();
    }

    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void fanSnapToTransformerAxisX(GameTestHelper helper) {
        snapAllCells(helper, Direction.Axis.X);
    }

    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void fanSnapToTransformerAxisZ(GameTestHelper helper) {
        snapAllCells(helper, Direction.Axis.Z);
    }

    // ---- breaking ----

    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void fanBreakEachPartDropsOne(GameTestHelper helper) {
        PghvTestUtil.floor(helper);
        Direction facing = Direction.EAST;
        for (int part = 0; part < 4; ++part) {
            placeOnFloor(helper, FREE, facing);
            assertFan(helper, FREE, facing, 2);
            FakePlayer breaker = PghvTestUtil.player(helper, GameType.SURVIVAL, FREE.relative(facing, 2));
            breaker.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND, new ItemStack(Items.IRON_PICKAXE));
            BlockPos cell = HvCoolingFanBlock.cellOf(FREE, facing, part);
            PghvTestUtil.breakBlock(helper, breaker, cell);
            for (int p = 0; p < 4; ++p)
                helper.assertBlockNotPresent(PghvBlocks.COOLING_FAN.get(), HvCoolingFanBlock.cellOf(FREE, facing, p));
            int drops = PghvTestUtil.countDrops(helper, PghvItems.COOLING_FAN.get());
            helper.assertValueEqual(drops, 1, "fan items dropped when breaking part " + part);
            helper.killAllEntitiesOfClass(ItemEntity.class);
        }
        helper.succeed();
    }

    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void fanBreakCreativeNoDrop(GameTestHelper helper) {
        PghvTestUtil.floor(helper);
        Direction facing = Direction.SOUTH;
        for (int part = 0; part < 4; ++part) {
            placeOnFloor(helper, FREE, facing);
            FakePlayer breaker = PghvTestUtil.player(helper, GameType.CREATIVE, FREE.relative(facing, 2));
            PghvTestUtil.breakBlock(helper, breaker, HvCoolingFanBlock.cellOf(FREE, facing, part));
            for (int p = 0; p < 4; ++p)
                helper.assertBlockNotPresent(PghvBlocks.COOLING_FAN.get(), HvCoolingFanBlock.cellOf(FREE, facing, p));
            helper.assertValueEqual(PghvTestUtil.countDrops(helper, PghvItems.COOLING_FAN.get()), 0,
                    "creative drops for part " + part);
        }
        helper.succeed();
    }

    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void fanExplosionDropsAtMostOne(GameTestHelper helper) {
        PghvTestUtil.floor(helper);
        Direction facing = Direction.WEST;
        placeOnFloor(helper, FREE, facing);
        BlockPos abs = helper.absolutePos(HvCoolingFanBlock.cellOf(FREE, facing, 3));
        helper.getLevel().explode(null, abs.getX() + 0.5, abs.getY() + 0.5, abs.getZ() + 0.5, 3.0f,
                net.minecraft.world.level.Level.ExplosionInteraction.BLOCK);
        for (int p = 0; p < 4; ++p)
            helper.assertBlockNotPresent(PghvBlocks.COOLING_FAN.get(), HvCoolingFanBlock.cellOf(FREE, facing, p));
        int drops = PghvTestUtil.countDrops(helper, PghvItems.COOLING_FAN.get());
        helper.assertTrue(drops <= 1, "explosion dropped " + drops + " fans");
        helper.succeed();
    }

    // ---- overvoltage ----

    /** "Destroyed without drop" must also hold when another mod cancels the explosion (claim protection). */
    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 250)
    public static void fanOvervoltageDropsNothingWithoutExplosion(GameTestHelper helper) {
        PghvTestUtil.floor(helper);
        placeOnFloor(helper, FREE, Direction.SOUTH);
        BlockPos source = new BlockPos(2, 1, 2);
        int[] cancelled = { 0 };
        Consumer<ExplosionEvent.Start> protection = event -> {
            if (event.getLevel() == helper.getLevel() && helper.getBounds().contains(event.getExplosion().center())) {
                ++cancelled[0];
                event.setCanceled(true);
            }
        };
        NeoForge.EVENT_BUS.addListener(ExplosionEvent.Start.class, protection);
        helper.runAfterDelay(2, () -> {
            PghvTestUtil.voltageSource(helper, source, HvCoolingFanBlockEntity.RATED_VOLTAGE);
            PghvTestUtil.wire(helper, source, 0, FREE, 0, 0.01f);
            PghvTestUtil.wire(helper, source, 1, FREE, 1, 0.01f);
        });
        helper.runAfterDelay(40, () -> {
            CreativeSourceBlockEntity be = helper.getBlockEntity(source);
            be.setValue(600f);
        });
        helper.runAfterDelay(170, () -> {
            NeoForge.EVENT_BUS.unregister(protection);
            helper.assertValueEqual(cancelled[0], 1, "cancelled explosions");
            for (int part = 0; part < 4; ++part)
                helper.assertBlockNotPresent(PghvBlocks.COOLING_FAN.get(), HvCoolingFanBlock.cellOf(FREE, Direction.SOUTH, part));
            helper.assertValueEqual(PghvTestUtil.countDrops(helper, PghvItems.COOLING_FAN.get()), 0, "drops of the fried fan");
            helper.succeed();
        });
    }

    // ---- schematics and structures ----

    /** Fan copied with Create's schematic: complete, and the speed setting survives in every direction. */
    private static void printFans(GameTestHelper helper, boolean cannon) {
        PghvTestUtil.floor(helper);
        for (Direction facing : Direction.Plane.HORIZONTAL) {
            placeOnFloor(helper, FREE, facing);
            HvCoolingFanBlockEntity original = helper.getBlockEntity(FREE);
            original.setSpeedValue(30);

            // Same order as SchematicPrinter: y, then z, then x.
            Map<BlockPos, BlockState> states = new TreeMap<>(
                    Comparator.<BlockPos>comparingInt(BlockPos::getY).thenComparingInt(BlockPos::getZ).thenComparingInt(BlockPos::getX));
            Map<BlockPos, CompoundTag> data = new HashMap<>();
            for (int part = 0; part < 4; ++part) {
                BlockPos abs = helper.absolutePos(HvCoolingFanBlock.cellOf(FREE, facing, part));
                BlockState state = helper.getLevel().getBlockState(abs);
                states.put(abs, state);
                data.put(abs, BlockHelper.prepareBlockEntityData(helper.getLevel(), state, helper.getLevel().getBlockEntity(abs)));
            }
            clearFan(helper, FREE, facing);

            // As in SchematicPlacePacket (stack null) and SchematicannonBlockEntity (stack = first required item, else
            // empty): cells that already hold the wanted state are skipped.
            states.forEach((abs, state) -> {
                if (helper.getLevel().getBlockState(abs) == state)
                    return;
                List<ItemRequirement.StackRequirement> required = ItemRequirement.of(state, null).getRequiredItems();
                ItemStack stack = !cannon ? null : required.isEmpty() ? ItemStack.EMPTY : required.get(0).stack;
                BlockHelper.placeSchematicBlock(helper.getLevel(), state, abs, stack, data.get(abs));
            });
            assertFan(helper, FREE, facing, 2);
            HvCoolingFanBlockEntity printed = helper.getBlockEntity(FREE);
            helper.assertValueEqual(printed.getSpeedValue(), 30, "speed setting of the printed fan, facing " + facing);
            clearFan(helper, FREE, facing);
        }
        helper.succeed();
    }

    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void fanSchematicKeepsSpeedSetting(GameTestHelper helper) {
        printFans(helper, false);
    }

    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void fanSchematicannonKeepsSpeedSetting(GameTestHelper helper) {
        printFans(helper, true);
    }

    /** The schematicannon must charge one fan item for the 2x2 fan, the same as breaking it gives back. */
    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void fanSchematicCostsOneItem(GameTestHelper helper) {
        for (Block block : List.of(PghvBlocks.COOLING_FAN.get(), PghvBlocks.BRASS_COOLING_FAN.get())) {
            int items = IntStream.range(0, 4)
                    .mapToObj(part -> ItemRequirement.of(block.defaultBlockState().setValue(HvCoolingFanBlock.PART, part), null))
                    .flatMap(requirement -> requirement.getRequiredItems().stream())
                    .peek(required -> helper.assertTrue(required.stack.is(block.asItem()), "requires " + required.stack))
                    .mapToInt(required -> required.stack.getCount()).sum();
            helper.assertValueEqual(items, 1, "fan items for one printed " + block);
        }
        helper.succeed();
    }

    /** Structure copied with every mirror setting: exactly one complete fan, front mirrored. */
    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void fanMirroredStructure(GameTestHelper helper) {
        PghvTestUtil.floor(helper);
        for (Direction facing : Direction.Plane.HORIZONTAL) {
            placeOnFloor(helper, FREE, facing);
            BlockPos min = helper.absolutePos(FREE.offset(-1, 0, -1));
            StructureTemplate template = new StructureTemplate();
            template.fillFromWorld(helper.getLevel(), min, new Vec3i(3, 2, 3), false, Blocks.AIR);
            clearFan(helper, FREE, facing);

            for (Mirror mirror : Mirror.values()) {
                StructurePlaceSettings settings = new StructurePlaceSettings().setMirror(mirror).setIgnoreEntities(true);
                BlockPos at = helper.absolutePos(FREE);
                template.placeInWorld(helper.getLevel(), at, at, settings, helper.getLevel().getRandom(), Block.UPDATE_ALL);

                String what = "facing " + facing + ", mirror " + mirror;
                BlockPos main = null;
                int parts = 0;
                for (BlockPos pos : BlockPos.betweenClosed(FREE.offset(-4, 0, -4), FREE.offset(4, 2, 4))) {
                    BlockState state = helper.getBlockState(pos);
                    if (!state.is(PghvBlocks.COOLING_FAN.get()))
                        continue;
                    ++parts;
                    if (state.getValue(HvCoolingFanBlock.PART) == 0)
                        main = pos.immutable();
                }
                helper.assertValueEqual(parts, 4, "fan parts, " + what);
                helper.assertTrue(main != null, "no main part, " + what);
                assertFan(helper, main, mirror.mirror(facing), 2);
                clearFan(helper, main, mirror.mirror(facing));
            }
        }
        helper.succeed();
    }

    // ---- slot switching ----

    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void fanSlotCycle(GameTestHelper helper) {
        PghvTestUtil.floor(helper);
        Direction facing = Direction.NORTH;
        placeOnFloor(helper, FREE, facing);
        FakePlayer player = PghvTestUtil.player(helper, GameType.SURVIVAL, FREE.relative(facing, 2));
        player.setShiftKeyDown(true);
        int[] expected = { 0, 1, 2, 0 };
        for (int i = 0; i < expected.length; ++i) {
            // click a different part each time
            PghvTestUtil.use(helper, player, HvCoolingFanBlock.cellOf(FREE, facing, i % 4), facing);
            assertFan(helper, FREE, facing, expected[i]);
        }
        HvCoolingFanBlockEntity reloaded = PghvTestUtil.reload(helper, FREE);
        helper.assertTrue(reloaded != null, "fan block entity after reload");
        helper.succeed();
    }

    // ---- cooling ----

    @GameTest(template = PghvTestUtil.TEMPLATE, timeoutTicks = 400)
    public static void fanCoolsTransformer(GameTestHelper helper) {
        PghvTestUtil.floor(helper);
        BlockPos cooled = new BlockPos(2, 1, 3);
        BlockPos reference = new BlockPos(10, 1, 3);
        placeTransformer(helper, cooled, Direction.Axis.X);
        placeTransformer(helper, reference, Direction.Axis.X);

        // Fan on the south face of the first transformer, powered with 240 V.
        Direction facing = Direction.SOUTH;
        BlockPos main = cooled.relative(facing);
        FakePlayer player = PghvTestUtil.player(helper, GameType.SURVIVAL, main.relative(facing, 3));
        player.setYRot(facing.getOpposite().toYRot());
        player.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND, new ItemStack(PghvItems.COOLING_FAN.get()));
        PghvTestUtil.use(helper, player, cooled, facing);
        assertFan(helper, main, facing, 2);

        BlockPos source = new BlockPos(2, 1, 10);
        helper.runAfterDelay(2, () -> {
            PghvTestUtil.voltageSource(helper, source, HvCoolingFanBlockEntity.RATED_VOLTAGE);
            PghvTestUtil.wire(helper, source, 0, main, 0, 0.01f);
            PghvTestUtil.wire(helper, source, 1, main, 1, 0.01f);
        });

        float start = 150.0f;
        helper.runAfterDelay(80, () -> {
            HvCoolingFanBlockEntity fan = helper.getBlockEntity(main);
            helper.assertTrue(fan.getFanFraction() > 0.9f, "fan should run at rated speed, is " + fan.getFanFraction());
            thermal(helper, cooled).setTemperature(start);
            thermal(helper, reference).setTemperature(start);
        });
        // Compare at the moment the reference transformer has lost half of its excess temperature.
        boolean[] done = { false };
        for (int t = 81; t < 380; ++t) {
            helper.runAfterDelay(t, () -> {
                if (done[0])
                    return;
                float ambient = ThermalBehaviour.getAmbientTemperature(helper.getLevel(), helper.absolutePos(cooled));
                float withFan = thermal(helper, cooled).getTemperature() - ambient;
                float without = thermal(helper, reference).getTemperature() - ambient;
                if (without > (start - ambient) * 0.5f)
                    return;
                done[0] = true;
                // One fan at full speed doubles the dissipation: the excess temperature decays about twice as fast.
                helper.assertTrue(withFan < without * 0.75f,
                        "fan does not cool: dT with fan " + withFan + " K, without " + without + " K");
                helper.succeed();
            });
        }
    }

    private static ThermalBehaviour thermal(GameTestHelper helper, BlockPos trafoOrigin) {
        TransformerBlockEntity be = helper.getBlockEntity(trafoOrigin);
        ThermalBehaviour thermal = be.getBehaviour(ThermalBehaviour.TYPE);
        if (thermal == null)
            throw new IllegalStateException("transformer without thermal behaviour");
        return thermal;
    }
}
