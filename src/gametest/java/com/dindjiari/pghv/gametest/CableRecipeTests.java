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

import com.simibubi.create.AllBlocks;
import com.simibubi.create.content.kinetics.crafter.RecipeGridHandler;
import com.simibubi.create.content.kinetics.press.MechanicalPressBlockEntity;
import com.simibubi.create.content.processing.basin.BasinBlockEntity;
import com.simibubi.create.content.processing.basin.BasinOperatingBlockEntity;
import com.dindjiari.pghv.Pghv;
import com.dindjiari.pghv.cable.CableCores;
import com.dindjiari.pghv.registry.PghvDataComponents;
import com.dindjiari.pghv.registry.PghvItems;
import io.netty.buffer.Unpooled;
import net.createmod.catnip.math.Pointing;
import net.minecraft.core.BlockPos;
import net.minecraft.core.NonNullList;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.CraftingMenu;
import net.minecraft.world.inventory.RecipeBookMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.CraftingRecipe;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;
import net.neoforged.neoforge.network.connection.ConnectionType;

import java.lang.reflect.Method;
import java.util.List;

/** Cable recipes outside the plain crafting grid: Create machines, recipe book, network. */
@GameTestHolder(Pghv.MOD_ID)
@PrefixGameTestTemplate(false)
public class CableRecipeTests {
    private static final ResourceLocation ASSEMBLY = ResourceLocation.fromNamespaceAndPath(Pghv.MOD_ID, "bare_cable");
    private static final ResourceLocation INSULATION = ResourceLocation.fromNamespaceAndPath(Pghv.MOD_ID, "underground_cable");
    private static final CableCores IRON3 = CableCores.of(CableCores.IRON, CableCores.IRON, CableCores.IRON);
    private static final CableCores GOLD3 = CableCores.of(CableCores.GOLD, CableCores.GOLD, CableCores.GOLD);

    private static ItemStack wire(ResourceLocation id, int count) {
        return new ItemStack(BuiltInRegistries.ITEM.get(id), count);
    }

    private static ItemStack bareCable(CableCores cores) {
        ItemStack stack = new ItemStack(PghvItems.BARE_CABLE.get());
        stack.set(PghvDataComponents.CABLE_CORES.get(), cores);
        return stack;
    }

    private static RecipeHolder<?> recipe(GameTestHelper helper, ResourceLocation id) {
        return helper.getLevel().getRecipeManager().byKey(id)
                .orElseThrow(() -> new IllegalStateException("no recipe " + id));
    }

    /** Recipes a mechanical mixer finds for a basin with these items. */
    @SuppressWarnings("unchecked")
    private static List<Recipe<?>> mixerRecipes(GameTestHelper helper, BlockPos basinPos, ItemStack... items) {
        BasinBlockEntity basin = helper.getBlockEntity(basinPos);
        basin.getInputInventory().clearContent();
        for (int i = 0; i < items.length; ++i)
            basin.getInputInventory().setStackInSlot(i, items[i]);
        try {
            Method m = BasinOperatingBlockEntity.class.getDeclaredMethod("getMatchingRecipes");
            m.setAccessible(true);
            return (List<Recipe<?>>) m.invoke(helper.<BasinOperatingBlockEntity>getBlockEntity(basinPos.above(2)));
        } catch (ReflectiveOperationException e) {
            throw new RuntimeException(e);
        }
    }

    private static void assertNoCable(GameTestHelper helper, List<Recipe<?>> recipes, String what) {
        for (Recipe<?> r : recipes) {
            ItemStack out = r.getResultItem(helper.getLevel().registryAccess());
            if (out.is(PghvItems.BARE_CABLE.get()) || out.is(PghvItems.UNDERGROUND_CABLE.get()))
                helper.fail("mixer turns " + what + " into " + out + " with cores " + CableCores.get(out).cores());
        }
    }

    /** The mixer only knows the fixed recipe result (3x copper), so it must not offer the cable recipes at all. */
    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void cableRecipesNotInMixer(GameTestHelper helper) {
        PghvTestUtil.floor(helper);
        BlockPos basin = new BlockPos(5, 1, 5);
        helper.setBlock(basin, AllBlocks.BASIN.get());
        helper.setBlock(basin.above(2), AllBlocks.MECHANICAL_MIXER.get());
        helper.runAfterDelay(5, () -> {
            helper.assertFalse(mixerRecipes(helper, basin, new ItemStack(Items.IRON_INGOT), new ItemStack(Items.FLINT)).isEmpty(),
                    "control: the mixer must find flint and steel");
            assertNoCable(helper, mixerRecipes(helper, basin, wire(CableCores.IRON, 3)), "3 iron wires");
            assertNoCable(helper, mixerRecipes(helper, basin, bareCable(GOLD3), new ItemStack(Items.DRIED_KELP, 8)),
                    "a gold cable and 8 kelp");
            helper.assertFalse(MechanicalPressBlockEntity.canCompress(recipe(helper, ASSEMBLY).value()), "press: bare cable");
            helper.assertFalse(MechanicalPressBlockEntity.canCompress(recipe(helper, INSULATION).value()), "press: underground cable");
            helper.succeed();
        });
    }

    private static RecipeGridHandler.GroupedItems row(ItemStack... stacks) {
        RecipeGridHandler.GroupedItems row = new RecipeGridHandler.GroupedItems(stacks[0]);
        for (int i = 1; i < stacks.length; ++i) {
            RecipeGridHandler.GroupedItems next = new RecipeGridHandler.GroupedItems(stacks[i]);
            row.mergeOnto(next, Pointing.LEFT);
            row = next;
        }
        return row;
    }

    /** Mechanical crafters craft both cables with the cores that were put in. */
    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void cableRecipesInMechanicalCrafter(GameTestHelper helper) {
        Level level = helper.getLevel();
        ItemStack bare = RecipeGridHandler.tryToApplyRecipe(level,
                row(wire(CableCores.IRON, 1), wire(CableCores.COPPER, 1), wire(CableCores.IRON, 1)));
        helper.assertTrue(bare != null && bare.is(PghvItems.BARE_CABLE.get()), "crafter: 3 wires -> bare cable, got " + bare);
        helper.assertValueEqual(CableCores.get(bare), CableCores.of(CableCores.IRON, CableCores.COPPER, CableCores.IRON),
                "crafter: bare cable cores");

        RecipeGridHandler.GroupedItems grid = null;
        for (int y = 0; y < 3; ++y) {
            ItemStack kelp = new ItemStack(Items.DRIED_KELP);
            RecipeGridHandler.GroupedItems next = row(kelp, y == 1 ? bareCable(GOLD3) : kelp, kelp);
            if (grid != null)
                grid.mergeOnto(next, Pointing.DOWN);
            grid = next;
        }
        ItemStack cable = RecipeGridHandler.tryToApplyRecipe(level, grid);
        helper.assertTrue(cable != null && cable.is(PghvItems.UNDERGROUND_CABLE.get()), "crafter: underground cable, got " + cable);
        helper.assertValueEqual(CableCores.get(cable), GOLD3, "crafter: underground cable cores");
        helper.succeed();
    }

    /** Recipes reach clients unchanged. */
    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void cableRecipesNetworkRoundTrip(GameTestHelper helper) {
        Level level = helper.getLevel();
        for (ResourceLocation id : List.of(ASSEMBLY, INSULATION)) {
            RecipeHolder<?> holder = recipe(helper, id);
            RegistryFriendlyByteBuf buf = new RegistryFriendlyByteBuf(Unpooled.buffer(), level.registryAccess(), ConnectionType.NEOFORGE);
            RecipeHolder.STREAM_CODEC.encode(buf, holder);
            CraftingRecipe copy = (CraftingRecipe) RecipeHolder.STREAM_CODEC.decode(buf).value();
            helper.assertValueEqual(buf.readableBytes(), 0, id + ": bytes left");
            helper.assertTrue(copy.getClass() == holder.value().getClass(), id + ": class " + copy.getClass());
            helper.assertValueEqual(copy.getIngredients().size(), holder.value().getIngredients().size(), id + ": ingredients");
            helper.assertTrue(ItemStack.matches(copy.getResultItem(level.registryAccess()),
                    holder.value().getResultItem(level.registryAccess())), id + ": result");
            NonNullList<ItemStack> grid = NonNullList.withSize(9, ItemStack.EMPTY);
            if (id.equals(ASSEMBLY)) {
                for (int slot : new int[]{2, 3, 7})
                    grid.set(slot, wire(CableCores.IRON, 1));
            } else {
                for (int slot = 0; slot < 9; ++slot)
                    grid.set(slot, slot == 4 ? bareCable(IRON3) : new ItemStack(Items.DRIED_KELP));
            }
            CraftingInput input = CraftingInput.of(3, 3, grid);
            helper.assertTrue(copy.matches(input, level), id + ": copy must match");
            helper.assertValueEqual(CableCores.get(copy.assemble(input, level.registryAccess())), IRON3, id + ": cores of the copy");
        }
        helper.succeed();
    }

    /** Clicks a recipe in the recipe book and returns what the grid makes of the placed items. */
    private static ItemStack clickRecipe(FakePlayer player, RecipeBookMenu<?, ?> menu, RecipeHolder<?> recipe) {
        player.containerMenu = menu;
        player.getRecipeBook().add(recipe);
        menu.handlePlacement(false, recipe, player);
        ItemStack result = menu.getSlot(menu.getResultSlotIndex()).getItem().copy();
        menu.clearCraftingContent();
        player.containerMenu = player.inventoryMenu;
        return result;
    }

    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void recipeBookPlacesCables(GameTestHelper helper) {
        Level level = helper.getLevel();
        FakePlayer player = PghvTestUtil.player(helper, GameType.SURVIVAL, new BlockPos(5, 1, 5));
        ContainerLevelAccess access = ContainerLevelAccess.create(level, helper.absolutePos(new BlockPos(5, 1, 5)));

        player.getInventory().setItem(0, wire(CableCores.IRON, 6));
        ItemStack table = clickRecipe(player, new CraftingMenu(1, player.getInventory(), access), recipe(helper, ASSEMBLY));
        helper.assertTrue(table.is(PghvItems.BARE_CABLE.get()) && CableCores.get(table).equals(IRON3),
                "recipe book in the crafting table: 3 iron wires, got " + table);
        ItemStack inventory = clickRecipe(player, player.inventoryMenu, recipe(helper, ASSEMBLY));
        helper.assertTrue(inventory.is(PghvItems.BARE_CABLE.get()) && CableCores.get(inventory).equals(IRON3),
                "recipe book in the 2x2 grid: 3 iron wires, got " + inventory);
        helper.assertTrue(player.getInventory().getItem(0).isEmpty(), "6 wires used");

        // crafted cable, as the crafting table hands it out
        CraftingInput wires = CraftingInput.of(3, 1, List.of(wire(CableCores.COPPER, 1), wire(CableCores.COPPER, 1), wire(CableCores.COPPER, 1)));
        ItemStack crafted = ((CraftingRecipe) recipe(helper, ASSEMBLY).value()).assemble(wires, level.registryAccess());
        player.getInventory().setItem(0, crafted);
        player.getInventory().setItem(1, new ItemStack(Items.DRIED_KELP, 8));
        ItemStack cable = clickRecipe(player, new CraftingMenu(2, player.getInventory(), access), recipe(helper, INSULATION));
        helper.assertTrue(cable.is(PghvItems.UNDERGROUND_CABLE.get()),
                "recipe book must place the crafted bare cable in the middle, result: " + cable);
        helper.assertValueEqual(CableCores.get(cable), CableCores.DEFAULT, "cores");
        helper.succeed();
    }
}
