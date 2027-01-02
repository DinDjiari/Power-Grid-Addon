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

import com.dindjiari.pghv.PghvConfig;

/** Formulas of the transformer arc flash, see docs/LICHTBOGEN_SPEZIFIKATION.md. */
public final class ArcPhysics {
    /** Reach in blocks at the threshold voltage. */
    public static final double REACH_AT_MIN = 1.5;
    /** Damage (half hearts) at the threshold voltage. */
    public static final double DAMAGE_AT_MIN = 6.0;
    /** The terminals crackle as a warning up to this multiple of the reach. */
    public static final double WARNING_FACTOR = 1.5;

    private ArcPhysics() {
    }

    /** Square root of the voltage relative to the threshold, 0 below it (also for NaN). */
    private static double scale(double volts) {
        double min = PghvConfig.ARC_MIN_VOLTAGE.get();
        double v = Math.abs(volts);
        return v >= min && Double.isFinite(v) ? Math.sqrt(v / min) : 0;
    }

    /** How far the arc jumps, in blocks; 0 below the threshold voltage. */
    public static double reach(double volts) {
        return Math.min(REACH_AT_MIN * scale(volts), PghvConfig.ARC_MAX_RANGE.get());
    }

    public static float damage(double volts) {
        return (float) (DAMAGE_AT_MIN * scale(volts) * PghvConfig.ARC_DAMAGE_MULTIPLIER.get());
    }

    /**
     * Effective voltage of a terminal: to earth or across its coil, whichever is higher (circuits without an earth have
     * no fixed potential). The terminal at the lower potential, e.g. the earthed end, only counts with its own voltage.
     */
    public static double terminalVoltage(double own, double otherEnd) {
        double v = Math.abs(own);
        return v >= Math.abs(otherEnd) ? Math.max(v, Math.abs(own - otherEnd)) : v;
    }
}
