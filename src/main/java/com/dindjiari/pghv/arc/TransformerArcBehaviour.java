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
import com.dindjiari.pghv.PghvConfig;
import com.dindjiari.pghv.registry.PghvSounds;
import com.simibubi.create.foundation.blockEntity.behaviour.BehaviourType;
import com.simibubi.create.foundation.blockEntity.behaviour.BlockEntityBehaviour;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jetbrains.annotations.Nullable;
import org.patryk3211.powergrid.collections.ModdedBlocks;
import org.patryk3211.powergrid.electricity.base.ElectricBehaviour;
import org.patryk3211.powergrid.electricity.base.IElectric;
import org.patryk3211.powergrid.electricity.particles.SparkParticleData;
import org.patryk3211.powergrid.electricity.particles.ZapParticleData;
import org.patryk3211.powergrid.electricity.sim.node.OwnedFloatingNode;
import org.patryk3211.powergrid.electricity.transformer.TransformerBlock;
import org.patryk3211.powergrid.electricity.transformer.TransformerBlockEntity;
import org.patryk3211.powergrid.electricity.transformer.TransformerCoilParameters;
import org.patryk3211.powergrid.electricity.transformer.TransformerMediumBlock;

import java.util.ArrayList;
import java.util.List;

/**
 * Arc flash of a Power Grid transformer (Discord request "it can arc to things like people"): above the threshold
 * voltage its terminals crackle when somebody comes near and strike them when they come too close. An earthing rod or
 * lightning rod near the terminal takes the arc instead. Server side only, not saved; attached by {@link TransformerArcs}.
 */
public class TransformerArcBehaviour extends BlockEntityBehaviour {
    public static final BehaviourType<TransformerArcBehaviour> TYPE = new BehaviourType<>("pghv_transformer_arc");
    public static final ResourceKey<DamageType> DAMAGE = ResourceKey.create(Registries.DAMAGE_TYPE,
            ResourceLocation.fromNamespaceAndPath(Pghv.MOD_ID, "arc"));

    public static final int CHECK_INTERVAL = 5;
    public static final int RECHARGE_TICKS = 20;
    private static final int TERMINALS = 4;
    private static final int ARC_LIFE = 8;
    private static final float[] ARC_SPREAD = { 0.08f, 0.12f, 0.2f, 0.32f };

    private final TransformerBlockEntity transformer;
    private int timer;
    private int recharge;

    public TransformerArcBehaviour(TransformerBlockEntity transformer) {
        super(transformer);
        this.transformer = transformer;
        // Spread the checks of many transformers over different ticks
        this.timer = Math.floorMod(transformer.getBlockPos().hashCode(), CHECK_INTERVAL);
    }

    @Override
    public BehaviourType<?> getType() {
        return TYPE;
    }

    /** A terminal above the threshold voltage. */
    private record HotTerminal(Vec3 pos, double volts, double reach) {
    }

    /** Arc from a terminal to {@code end}; {@code victim} is null if a rod takes it. */
    private record Strike(HotTerminal from, Vec3 end, @Nullable LivingEntity victim) {
    }

    @Override
    public void tick() {
        if (!(getWorld() instanceof ServerLevel level))
            return;
        if (recharge > 0)
            --recharge;
        if (++timer % CHECK_INTERVAL != 0 || !PghvConfig.ARCS_ENABLED.get())
            return;
        List<HotTerminal> hot = hotTerminals(level);
        if (hot.isEmpty())
            return;

        List<LivingEntity> nearby = nearby(level, hot);
        if (nearby.isEmpty())
            return;
        Strike strike = null;
        double strikeDistance = Double.MAX_VALUE;
        HotTerminal warning = null;
        double warningDistance = Double.MAX_VALUE;
        for (HotTerminal t : hot) {
            for (LivingEntity e : nearby) {
                Vec3 end = nearestPoint(e.getBoundingBox(), t.pos);
                double distance = end.distanceTo(t.pos);
                if (distance > t.reach * ArcPhysics.WARNING_FACTOR || distance >= strikeDistance
                        || !isOpen(level, t.pos, end))
                    continue;
                if (distance < warningDistance) {
                    warning = t;
                    warningDistance = distance;
                }
                if (distance <= t.reach) {
                    strike = new Strike(t, end, e);
                    strikeDistance = distance;
                }
            }
        }
        if (strike != null && recharge <= 0) {
            recharge = RECHARGE_TICKS + level.random.nextInt(RECHARGE_TICKS / 2 + 1);
            Vec3 rod = closestRod(level, strike.from);
            strike(level, rod == null ? strike : new Strike(strike.from, rod, null));
        } else if (strike == null && warning != null) {
            crackle(level, hot, warning);
        }
    }

    // ---- what is under voltage ----

    private List<HotTerminal> hotTerminals(ServerLevel level) {
        ElectricBehaviour electric = transformer.getBehaviour(ElectricBehaviour.TYPE);
        if (electric == null || !transformer.hasPrimary() && !transformer.hasSecondary())
            return List.of();
        List<HotTerminal> hot = new ArrayList<>(TERMINALS);
        addCoil(level, electric, transformer.getPrimary(), hot);
        addCoil(level, electric, transformer.getSecondary(), hot);
        return hot;
    }

    private void addCoil(ServerLevel level, ElectricBehaviour electric, TransformerCoilParameters coil, List<HotTerminal> out) {
        if (!coil.isDefined())
            return;
        double v1 = voltage(electric, coil.getTerminal1());
        double v2 = voltage(electric, coil.getTerminal2());
        addTerminal(level, coil.getTerminal1(), ArcPhysics.terminalVoltage(v1, v2), out);
        addTerminal(level, coil.getTerminal2(), ArcPhysics.terminalVoltage(v2, v1), out);
    }

    private static double voltage(ElectricBehaviour electric, int terminal) {
        OwnedFloatingNode node = electric.getTerminal(terminal);
        return node == null ? 0 : node.getVoltage();
    }

    private void addTerminal(ServerLevel level, int index, double volts, List<HotTerminal> out) {
        double reach = ArcPhysics.reach(volts);
        if (reach > 0)
            out.add(new HotTerminal(terminalPosition(level, getPos(), index), volts, reach));
    }

    /** World position of a terminal of the transformer whose block entity is at {@code main}. */
    public static Vec3 terminalPosition(ServerLevel level, BlockPos main, int index) {
        BlockState state = level.getBlockState(main);
        BlockPos pos = main;
        if (state.getBlock() instanceof TransformerMediumBlock) {
            // Terminals 0/1 are on part 2 (above the main part), 2/3 on part 3 next to it
            pos = main.above();
            if (index >= 2)
                pos = pos.relative(state.getValue(TransformerMediumBlock.HORIZONTAL_AXIS), 1);
        }
        return IElectric.getTerminalPos(level, pos, index);
    }

    // ---- what is in reach ----

    private static List<LivingEntity> nearby(ServerLevel level, List<HotTerminal> hot) {
        AABB area = null;
        for (HotTerminal t : hot) {
            AABB box = AABB.ofSize(t.pos, 0, 0, 0).inflate(t.reach * ArcPhysics.WARNING_FACTOR);
            area = area == null ? box : area.minmax(box);
        }
        return level.getEntitiesOfClass(LivingEntity.class, area,
                e -> e.isAlive() && !e.isSpectator() && !(e instanceof ArmorStand));
    }

    /** Point of the body closest to the terminal (not the very top or bottom of the hitbox). */
    private static Vec3 nearestPoint(AABB box, Vec3 from) {
        double inset = box.getYsize() * 0.15;
        return new Vec3(Math.clamp(from.x, box.minX, box.maxX),
                Math.clamp(from.y, box.minY + inset, box.maxY - inset),
                Math.clamp(from.z, box.minZ, box.maxZ));
    }

    /** True if no block but the transformer itself is between the terminal and the target. */
    private static boolean isOpen(ServerLevel level, Vec3 from, Vec3 to) {
        return level.clip(new ArcClipContext(from, to, null)).getType() == HitResult.Type.MISS;
    }

    /** Tip of the closest earthing rod or lightning rod within the warning distance of the terminal, or null. */
    @Nullable
    private static Vec3 closestRod(ServerLevel level, HotTerminal from) {
        Vec3 closest = null;
        double best = from.reach * ArcPhysics.WARNING_FACTOR;
        AABB area = AABB.ofSize(from.pos, 0, 0, 0).inflate(best);
        for (BlockPos pos : BlockPos.betweenClosed(BlockPos.containing(area.minX, area.minY, area.minZ),
                BlockPos.containing(area.maxX, area.maxY, area.maxZ))) {
            if (!level.isLoaded(pos))
                continue;
            BlockState state = level.getBlockState(pos);
            boolean lightningRod = state.is(Blocks.LIGHTNING_ROD);
            if (!lightningRod && !state.is(ModdedBlocks.GROUNDING_ROD.get()))
                continue;
            Vec3 tip = lightningRod ? Vec3.atCenterOf(pos) : IElectric.getTerminalPos(level, pos, 0);
            double distance = tip.distanceTo(from.pos);
            if (distance <= best && level.clip(new ArcClipContext(from.pos, tip, pos.immutable())).getType() == HitResult.Type.MISS) {
                best = distance;
                closest = tip;
            }
        }
        return closest;
    }

    /** Ray that passes through transformers (the terminals sit on top of one) and through the targeted rod. */
    private static class ArcClipContext extends ClipContext {
        @Nullable
        private final BlockPos target;

        ArcClipContext(Vec3 from, Vec3 to, @Nullable BlockPos target) {
            super(from, to, Block.COLLIDER, Fluid.NONE, CollisionContext.empty());
            this.target = target;
        }

        @Override
        public VoxelShape getBlockShape(BlockState state, BlockGetter level, BlockPos pos) {
            return state.getBlock() instanceof TransformerBlock || pos.equals(target) ? Shapes.empty()
                    : super.getBlockShape(state, level, pos);
        }
    }

    // ---- effects ----

    private static void strike(ServerLevel level, Strike strike) {
        Vec3 from = strike.from.pos;
        Vec3 end = strike.end;
        // Flickering strands on top of each other: a tight core and two wilder ones (Power Grid's own arc effect)
        int segments = Math.max(6, (int) Math.round(from.distanceTo(end) * 3));
        for (int i = 0; i < ARC_SPREAD.length; ++i)
            level.sendParticles(new ZapParticleData(end, true, ARC_LIFE - i, segments, ARC_SPREAD[i]),
                    from.x, from.y, from.z, 1, 0, 0, 0, 0);
        level.sendParticles(ParticleTypes.ELECTRIC_SPARK, from.x, from.y, from.z, 12, 0.1, 0.1, 0.1, 0.4);
        level.sendParticles(ParticleTypes.ELECTRIC_SPARK, end.x, end.y, end.z, 16, 0.15, 0.2, 0.15, 0.6);
        level.sendParticles(SparkParticleData.INSTANCE, end.x, end.y, end.z, 8, 0.1, 0.1, 0.1, 0.25);
        level.sendParticles(ParticleTypes.SMOKE, end.x, end.y, end.z, 8, 0.15, 0.2, 0.15, 0.02);
        level.playSound(null, from.x, from.y, from.z, PghvSounds.TRANSFORMER_ARC.get(), SoundSource.BLOCKS,
                1.5f, 0.92f + level.random.nextFloat() * 0.16f);
        float damage = ArcPhysics.damage(strike.from.volts);
        if (strike.victim != null && damage > 0)
            // With a source position the victim is thrown away from the transformer
            strike.victim.hurt(new DamageSource(level.registryAccess().registryOrThrow(Registries.DAMAGE_TYPE)
                    .getHolderOrThrow(DAMAGE), from), damage);
    }

    /** Warning: all live terminals spark, the nearest one crackles. */
    private static void crackle(ServerLevel level, List<HotTerminal> hot, HotTerminal nearest) {
        for (HotTerminal t : hot)
            level.sendParticles(ParticleTypes.ELECTRIC_SPARK, t.pos.x, t.pos.y + 0.1, t.pos.z, 2, 0.1, 0.08, 0.1, 0.08);
        if (level.random.nextInt(2) == 0)
            level.playSound(null, nearest.pos.x, nearest.pos.y, nearest.pos.z, PghvSounds.TRANSFORMER_CORONA.get(),
                    SoundSource.BLOCKS, 0.5f, 0.9f + level.random.nextFloat() * 0.2f);
    }
}
