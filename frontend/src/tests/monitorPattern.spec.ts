import { describe, it, expect } from 'vitest'
import { matchesMonitorKeyPattern } from '../entities/monitoring/monitoring.utils';

describe('monitorKeyPatternMatching', () => {

    // Pattern, FullKey, Expected Value
    const patternMap = new Map<[string, string[]], boolean>([
        [["Predictor*", ["Predictor"]], true],
        [["Predictor", ["General"]], false],
        [["Predictor.Model*", ["Predictor.Model", "Predictor.Model_0", "Predictor.Model_1"]], true],
        [["Predictor.Model_*_N0", ["Predictor.Model_0_N0", "Predictor.Model_1_N0"]], true],
        [["Predictor.Model_*_N0", ["Predictor.Model_0_N1", "Predictor.Model_1_N1"]], false],
        [["Predictor.Model_0_*", ["Predictor.Model_0_N0", "Predictor.Model_0_N1"]], true],
        [["Predictor.Model_0_*", ["Predictor.Model_1_N0", "Predictor.Model_1_N1"]], false],
        [["Predictor.Model_0_*", ["Predictor.Model_0_N0.Surrogate_0_X1", "Predictor.Model_0_N1.Surrogate_0_X2"]], false],
        [["Predictor.Model*", ["Predictor.Model_0_N0.Surrogate_0_X1", "Predictor.Model_0_N1.Surrogate_0_X2"]], false],
    ]);

    it("matches patterns exactly", () => {
        for(const [p, v] of patternMap.entries()) {
            for (const key of p[1]) {
                expect(matchesMonitorKeyPattern(p[0], key), p[0] + " -> " + key + " should be " + v).toEqual(v);
            }
        }
    });

});