package com.dindjiari.pghv.block.entity;

import com.dindjiari.pghv.block.HvCoolingFanBlock;
import com.simibubi.create.content.kinetics.fan.AirCurrent;
import com.simibubi.create.content.kinetics.fan.IAirCurrentSource;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import org.jetbrains.annotations.Nullable;

/**
 * Block entity of a secondary fan cell (part 1..3). Create's air particle looks its source up by the block entity at
 * the cell it starts from and vanishes if there is none, so every cell has to answer for its own air current.
 * The current itself lives in the main part.
 */
public interface FanAirCell extends IAirCurrentSource {
    /** The block entity of this cell (always {@code this}). */
    BlockEntity self();

    @Nullable
    static HvCoolingFanBlockEntity mainOf(BlockEntity cell) {
        BlockState state = cell.getBlockState();
        Level level = cell.getLevel();
        if (level == null || !(state.getBlock() instanceof HvCoolingFanBlock))
            return null;
        BlockPos main = HvCoolingFanBlock.mainPos(cell.getBlockPos(), state);
        return level.isLoaded(main) && level.getBlockEntity(main) instanceof HvCoolingFanBlockEntity be ? be : null;
    }

    @Nullable
    private HvCoolingFanBlockEntity main() {
        return mainOf(self());
    }

    @Nullable
    @Override
    default AirCurrent getAirCurrent() {
        HvCoolingFanBlockEntity main = main();
        return main == null ? null : main.getPartAirCurrent(self().getBlockState().getValue(HvCoolingFanBlock.PART));
    }

    @Nullable
    @Override
    default Level getAirCurrentWorld() {
        return self().getLevel();
    }

    @Override
    default BlockPos getAirCurrentPos() {
        return self().getBlockPos();
    }

    @Override
    default float getSpeed() {
        HvCoolingFanBlockEntity main = main();
        return main == null ? 0 : main.getSpeed();
    }

    @Override
    default Direction getAirflowOriginSide() {
        return self().getBlockState().getValue(HvCoolingFanBlock.FACING);
    }

    @Nullable
    @Override
    default Direction getAirFlowDirection() {
        HvCoolingFanBlockEntity main = main();
        return main == null ? null : main.getAirFlowDirection();
    }

    @Override
    default boolean isSourceRemoved() {
        return self().isRemoved() || main() == null;
    }
}
