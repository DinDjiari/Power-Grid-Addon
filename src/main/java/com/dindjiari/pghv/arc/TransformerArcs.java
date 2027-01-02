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
package com.dindjiari.pghv.arc;

import com.dindjiari.pghv.Pghv;
import com.simibubi.create.api.event.BlockEntityBehaviourEvent;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import org.patryk3211.powergrid.collections.ModdedBlockEntities;

/** Attaches {@link TransformerArcBehaviour} to Power Grid's small and medium transformers. */
@EventBusSubscriber(modid = Pghv.MOD_ID)
public final class TransformerArcs {
    private TransformerArcs() {
    }

    @SubscribeEvent
    public static void attach(BlockEntityBehaviourEvent event) {
        event.forType(ModdedBlockEntities.TRANSFORMER_SMALL.get(), be -> event.attach(new TransformerArcBehaviour(be)));
        event.forType(ModdedBlockEntities.TRANSFORMER_MEDIUM.get(), be -> {
            // Only the main part carries the coils and terminals
            if (be.isMain())
                event.attach(new TransformerArcBehaviour(be));
        });
    }
}
