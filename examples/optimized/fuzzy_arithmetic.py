from __future__ import annotations

from dataclasses import dataclass

import array
import cython


@dataclass(slots=True)
class TriangularFuzzyNumber:
    low: float
    peak: float
    high: float

    def add(self, other: TriangularFuzzyNumber) -> TriangularFuzzyNumber:
        return TriangularFuzzyNumber(self.low + other.low, self.peak + other.peak, self.high + other.high)

    def scale(self, factor: float) -> TriangularFuzzyNumber:
        if factor >= 0:
            return TriangularFuzzyNumber(self.low * factor, self.peak * factor, self.high * factor)
        return TriangularFuzzyNumber(self.high * factor, self.peak * factor, self.low * factor)

    def multiply(self, other: TriangularFuzzyNumber) -> TriangularFuzzyNumber:
        candidates = [
            self.low * other.low,
            self.low * other.high,
            self.high * other.low,
            self.high * other.high,
        ]
        return TriangularFuzzyNumber(min(candidates), self.peak * other.peak, max(candidates))

    def centroid(self) -> float:
        return (self.low + self.peak + self.high) / 3.0


def combine_sensor_readings(
    signals: list[TriangularFuzzyNumber],
    weights: list[float],
    iterations: int = 400,
) -> TriangularFuzzyNumber:
    iteration_range = range(iterations)

    signal_count: cython.Py_ssize_t
    index: cython.Py_ssize_t
    iteration: cython.Py_ssize_t
    iteration_count: cython.Py_ssize_t
    signal_low: cython.double
    signal_peak: cython.double
    signal_high: cython.double
    weight_value: cython.double
    weighted_low: cython.double
    weighted_peak: cython.double
    weighted_high: cython.double
    candidate_1: cython.double
    candidate_2: cython.double
    candidate_3: cython.double
    candidate_4: cython.double
    product_low: cython.double
    product_high: cython.double
    accumulator_low: cython.double
    accumulator_peak: cython.double
    accumulator_high: cython.double
    combined_low: cython.double
    combined_peak: cython.double
    combined_high: cython.double
    factor: cython.double
    final_factor: cython.double
    signal_low_view: cython.double[:]
    signal_peak_view: cython.double[:]
    signal_high_view: cython.double[:]
    weight_view: cython.double[:]

    low_0: cython.double
    peak_0: cython.double
    high_0: cython.double
    weight_0: cython.double
    low_1: cython.double
    peak_1: cython.double
    high_1: cython.double
    weight_1: cython.double
    low_2: cython.double
    peak_2: cython.double
    high_2: cython.double
    weight_2: cython.double
    low_3: cython.double
    peak_3: cython.double
    high_3: cython.double
    weight_3: cython.double

    if (
        type(iterations) is int
        and 0 < iterations <= 2147483647
        and type(signals) is list
        and type(weights) is list
        and len(signals) == len(weights)
        and len(signals) == 4
    ):
        signal_0 = signals[0]
        signal_1 = signals[1]
        signal_2 = signals[2]
        signal_3 = signals[3]
        if (
            type(signal_0) is TriangularFuzzyNumber
            and type(signal_1) is TriangularFuzzyNumber
            and type(signal_2) is TriangularFuzzyNumber
            and type(signal_3) is TriangularFuzzyNumber
            and type(signal_0.low) is float
            and type(signal_0.peak) is float
            and type(signal_0.high) is float
            and type(signal_1.low) is float
            and type(signal_1.peak) is float
            and type(signal_1.high) is float
            and type(signal_2.low) is float
            and type(signal_2.peak) is float
            and type(signal_2.high) is float
            and type(signal_3.low) is float
            and type(signal_3.peak) is float
            and type(signal_3.high) is float
            and type(weights[0]) is float
            and type(weights[1]) is float
            and type(weights[2]) is float
            and type(weights[3]) is float
        ):
            low_0 = signal_0.low
            peak_0 = signal_0.peak
            high_0 = signal_0.high
            weight_0 = weights[0]
            low_1 = signal_1.low
            peak_1 = signal_1.peak
            high_1 = signal_1.high
            weight_1 = weights[1]
            low_2 = signal_2.low
            peak_2 = signal_2.peak
            high_2 = signal_2.high
            weight_2 = weights[2]
            low_3 = signal_3.low
            peak_3 = signal_3.peak
            high_3 = signal_3.high
            weight_3 = weights[3]

            factor = 0.25
            combined_low = 0.0
            combined_peak = 0.0
            combined_high = 0.0
            iteration_count = iterations
            iteration = 0

            while iteration < iteration_count:
                accumulator_low = 0.0
                accumulator_peak = 0.0
                accumulator_high = 0.0

                if weight_0 >= 0:
                    weighted_low = low_0 * weight_0
                    weighted_peak = peak_0 * weight_0
                    weighted_high = high_0 * weight_0
                else:
                    weighted_low = high_0 * weight_0
                    weighted_peak = peak_0 * weight_0
                    weighted_high = low_0 * weight_0
                candidate_1 = weighted_low * low_0
                candidate_2 = weighted_low * high_0
                candidate_3 = weighted_high * low_0
                candidate_4 = weighted_high * high_0
                product_low = candidate_1
                if candidate_2 < product_low:
                    product_low = candidate_2
                if candidate_3 < product_low:
                    product_low = candidate_3
                if candidate_4 < product_low:
                    product_low = candidate_4
                product_high = candidate_1
                if candidate_2 > product_high:
                    product_high = candidate_2
                if candidate_3 > product_high:
                    product_high = candidate_3
                if candidate_4 > product_high:
                    product_high = candidate_4
                accumulator_low = accumulator_low + product_low
                accumulator_peak = accumulator_peak + weighted_peak * peak_0
                accumulator_high = accumulator_high + product_high

                if weight_1 >= 0:
                    weighted_low = low_1 * weight_1
                    weighted_peak = peak_1 * weight_1
                    weighted_high = high_1 * weight_1
                else:
                    weighted_low = high_1 * weight_1
                    weighted_peak = peak_1 * weight_1
                    weighted_high = low_1 * weight_1
                candidate_1 = weighted_low * low_1
                candidate_2 = weighted_low * high_1
                candidate_3 = weighted_high * low_1
                candidate_4 = weighted_high * high_1
                product_low = candidate_1
                if candidate_2 < product_low:
                    product_low = candidate_2
                if candidate_3 < product_low:
                    product_low = candidate_3
                if candidate_4 < product_low:
                    product_low = candidate_4
                product_high = candidate_1
                if candidate_2 > product_high:
                    product_high = candidate_2
                if candidate_3 > product_high:
                    product_high = candidate_3
                if candidate_4 > product_high:
                    product_high = candidate_4
                accumulator_low = accumulator_low + product_low
                accumulator_peak = accumulator_peak + weighted_peak * peak_1
                accumulator_high = accumulator_high + product_high

                if weight_2 >= 0:
                    weighted_low = low_2 * weight_2
                    weighted_peak = peak_2 * weight_2
                    weighted_high = high_2 * weight_2
                else:
                    weighted_low = high_2 * weight_2
                    weighted_peak = peak_2 * weight_2
                    weighted_high = low_2 * weight_2
                candidate_1 = weighted_low * low_2
                candidate_2 = weighted_low * high_2
                candidate_3 = weighted_high * low_2
                candidate_4 = weighted_high * high_2
                product_low = candidate_1
                if candidate_2 < product_low:
                    product_low = candidate_2
                if candidate_3 < product_low:
                    product_low = candidate_3
                if candidate_4 < product_low:
                    product_low = candidate_4
                product_high = candidate_1
                if candidate_2 > product_high:
                    product_high = candidate_2
                if candidate_3 > product_high:
                    product_high = candidate_3
                if candidate_4 > product_high:
                    product_high = candidate_4
                accumulator_low = accumulator_low + product_low
                accumulator_peak = accumulator_peak + weighted_peak * peak_2
                accumulator_high = accumulator_high + product_high

                if weight_3 >= 0:
                    weighted_low = low_3 * weight_3
                    weighted_peak = peak_3 * weight_3
                    weighted_high = high_3 * weight_3
                else:
                    weighted_low = high_3 * weight_3
                    weighted_peak = peak_3 * weight_3
                    weighted_high = low_3 * weight_3
                candidate_1 = weighted_low * low_3
                candidate_2 = weighted_low * high_3
                candidate_3 = weighted_high * low_3
                candidate_4 = weighted_high * high_3
                product_low = candidate_1
                if candidate_2 < product_low:
                    product_low = candidate_2
                if candidate_3 < product_low:
                    product_low = candidate_3
                if candidate_4 < product_low:
                    product_low = candidate_4
                product_high = candidate_1
                if candidate_2 > product_high:
                    product_high = candidate_2
                if candidate_3 > product_high:
                    product_high = candidate_3
                if candidate_4 > product_high:
                    product_high = candidate_4
                accumulator_low = accumulator_low + product_low
                accumulator_peak = accumulator_peak + weighted_peak * peak_3
                accumulator_high = accumulator_high + product_high

                combined_low = combined_low + accumulator_low * factor
                combined_peak = combined_peak + accumulator_peak * factor
                combined_high = combined_high + accumulator_high * factor
                iteration += 1

            final_factor = 1.0 / float(iterations)
            return TriangularFuzzyNumber(
                combined_low * final_factor,
                combined_peak * final_factor,
                combined_high * final_factor,
            )

    if (
        type(iterations) is int
        and 0 < iterations <= 2147483647
        and type(signals) is list
        and type(weights) is list
        and len(signals) == len(weights)
        and len(signals) > 0
    ):
        signal_count = len(signals)
        signal_low_array = array.array("d")
        signal_peak_array = array.array("d")
        signal_high_array = array.array("d")
        weight_array = array.array("d")

        index = 0
        while index < signal_count:
            signal = signals[index]
            if type(signal) is not TriangularFuzzyNumber:
                break
            if (
                type(signal.low) is not float
                or type(signal.peak) is not float
                or type(signal.high) is not float
                or type(weights[index]) is not float
            ):
                break
            signal_low_array.append(signal.low)
            signal_peak_array.append(signal.peak)
            signal_high_array.append(signal.high)
            weight_array.append(weights[index])
            index += 1
        else:
            signal_low_view = signal_low_array
            signal_peak_view = signal_peak_array
            signal_high_view = signal_high_array
            weight_view = weight_array

            factor = 1.0 / float(signal_count)
            combined_low = 0.0
            combined_peak = 0.0
            combined_high = 0.0
            iteration_count = iterations
            iteration = 0

            while iteration < iteration_count:
                accumulator_low = 0.0
                accumulator_peak = 0.0
                accumulator_high = 0.0

                index = 0
                while index < signal_count:
                    signal_low = signal_low_view[index]
                    signal_peak = signal_peak_view[index]
                    signal_high = signal_high_view[index]
                    weight_value = weight_view[index]

                    if weight_value >= 0:
                        weighted_low = signal_low * weight_value
                        weighted_peak = signal_peak * weight_value
                        weighted_high = signal_high * weight_value
                    else:
                        weighted_low = signal_high * weight_value
                        weighted_peak = signal_peak * weight_value
                        weighted_high = signal_low * weight_value

                    candidate_1 = weighted_low * signal_low
                    candidate_2 = weighted_low * signal_high
                    candidate_3 = weighted_high * signal_low
                    candidate_4 = weighted_high * signal_high

                    product_low = candidate_1
                    if candidate_2 < product_low:
                        product_low = candidate_2
                    if candidate_3 < product_low:
                        product_low = candidate_3
                    if candidate_4 < product_low:
                        product_low = candidate_4

                    product_high = candidate_1
                    if candidate_2 > product_high:
                        product_high = candidate_2
                    if candidate_3 > product_high:
                        product_high = candidate_3
                    if candidate_4 > product_high:
                        product_high = candidate_4

                    accumulator_low = accumulator_low + product_low
                    accumulator_peak = accumulator_peak + weighted_peak * signal_peak
                    accumulator_high = accumulator_high + product_high
                    index += 1

                combined_low = combined_low + accumulator_low * factor
                combined_peak = combined_peak + accumulator_peak * factor
                combined_high = combined_high + accumulator_high * factor
                iteration += 1

            return TriangularFuzzyNumber(
                combined_low * (1.0 / float(iterations)),
                combined_peak * (1.0 / float(iterations)),
                combined_high * (1.0 / float(iterations)),
            )

    combined = TriangularFuzzyNumber(0.0, 0.0, 0.0)
    for _iteration in iteration_range:
        accumulator = TriangularFuzzyNumber(0.0, 0.0, 0.0)
        for signal, weight in zip(signals, weights, strict=True):
            weighted = signal.scale(weight)
            accumulator = accumulator.add(weighted.multiply(signal))
        combined = combined.add(accumulator.scale(1.0 / float(len(signals))))
    return combined.scale(1.0 / float(iterations))


def run() -> None:
    signals = [
        TriangularFuzzyNumber(1.0, 1.3, 1.8),
        TriangularFuzzyNumber(0.9, 1.1, 1.6),
        TriangularFuzzyNumber(1.2, 1.4, 1.9),
        TriangularFuzzyNumber(1.1, 1.5, 2.0),
    ]
    weights = [0.25, 0.35, 0.2, 0.2]
    combined = combine_sensor_readings(signals, weights)
    print("combined:", combined)
    print("centroid:", round(combined.centroid(), 6))


if __name__ == "__main__":
    run()
