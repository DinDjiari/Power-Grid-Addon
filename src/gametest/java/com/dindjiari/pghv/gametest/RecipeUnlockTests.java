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
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

@GameTestHolder(Pghv.MOD_ID)
@PrefixGameTestTemplate(false)
public class RecipeUnlockTests {
    /** Every pghv recipe is unlocked in the recipe book by some advancement. */
    @GameTest(template = PghvTestUtil.TEMPLATE)
    public static void everyRecipeIsUnlockable(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        Set<ResourceLocation> unlocked = server.getAdvancements().getAllAdvancements().stream()
                .flatMap(advancement -> advancement.value().rewards().recipes().stream())
                .collect(Collectors.toSet());
        List<ResourceLocation> missing = server.getRecipeManager().getRecipes().stream()
                .map(RecipeHolder::id)
                .filter(id -> id.getNamespace().equals(Pghv.MOD_ID) && !unlocked.contains(id))
                .sorted().toList();
        helper.assertTrue(missing.isEmpty(), "recipes without unlock advancement: " + missing);
        helper.succeed();
    }
}
