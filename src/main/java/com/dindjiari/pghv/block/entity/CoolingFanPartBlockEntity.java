package com.dindjiari.pghv.block.entity;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;

/** Lower right cell (part 1) of both cooling fans: stores nothing, only answers for its air current. */
public class CoolingFanPartBlockEntity extends BlockEntity implements FanAirCell {
    public CoolingFanPartBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
    }

    @Override
    public BlockEntity self() {
        return this;
    }
}
