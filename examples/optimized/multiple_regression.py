from __future__ import annotations

from math import sin

import array
import cython


def build_dataset(sample_count: int, feature_count: int) -> tuple[list[list[float]], list[float]]:
    rows: list[list[float]] = []
    targets: list[float] = []
    for row_index in range(sample_count):
        row = []
        for feature_index in range(feature_count):
            value = ((row_index + 1) * (feature_index + 2)) / (feature_index + 3)
            value += sin(row_index * 0.01 + feature_index)
            row.append(value)
        target = 3.0
        for feature_index, value in enumerate(row):
            target += value * (feature_index + 1.5)
        rows.append(row)
        targets.append(target)
    return rows, targets


def fit_multiple_regression(
    features: list[list[float]],
    targets: list[float],
    learning_rate: float = 0.000001,
    epochs: int = 300,
) -> list[float]:
    feature_count: cython.Py_ssize_t = len(features[0])
    weights = [0.0] * (feature_count + 1)

    row_index: cython.Py_ssize_t
    feature_index: cython.Py_ssize_t
    weight_index: cython.Py_ssize_t
    epoch_index: cython.Py_ssize_t
    epoch_count: cython.Py_ssize_t
    offset: cython.Py_ssize_t
    prediction: cython.double
    error: cython.double
    value: cython.double

    if (
        type(features) is list
        and type(targets) is list
        and type(learning_rate) is float
        and type(epochs) is int
        and -2147483648 <= epochs <= 2147483647
        and len(features) == len(targets)
        and all(type(target) is float for target in targets)
        and all(
            type(row) is list
            and len(row) == feature_count
            and all(type(value) is float for value in row)
            for row in features
        )
    ):
        flat = array.array("d")
        for row in features:
            flat.extend(row)
        flat_view: cython.double[::1] = flat
        target_buffer = array.array("d", targets)
        target_view: cython.double[::1] = target_buffer
        weight_buffer = array.array("d", weights)
        weight_view: cython.double[::1] = weight_buffer
        gradient_buffer = array.array("d", [0.0] * (feature_count + 1))
        gradient_view: cython.double[::1] = gradient_buffer

        rate: cython.double = learning_rate
        row_count: cython.double = float(len(features))
        epoch_count = epochs
        epoch_index = 0

        while epoch_index < epoch_count:
            weight_index = 0
            while weight_index < feature_count + 1:
                gradient_view[weight_index] = 0.0
                weight_index += 1

            offset = 0
            row_index = 0
            while row_index < len(features):
                prediction = weight_view[0]
                feature_index = 0
                while feature_index < feature_count:
                    value = flat_view[offset + feature_index]
                    prediction += weight_view[feature_index + 1] * value
                    feature_index += 1

                error = prediction - target_view[row_index]
                gradient_view[0] += error
                feature_index = 0
                while feature_index < feature_count:
                    value = flat_view[offset + feature_index]
                    gradient_view[feature_index + 1] += error * value
                    feature_index += 1
                offset += feature_count
                row_index += 1

            weight_index = 0
            while weight_index < feature_count + 1:
                weight_view[weight_index] -= (
                    rate * gradient_view[weight_index] / row_count
                )
                weight_index += 1
            epoch_index += 1

        return list(weight_view)

    for _epoch in range(epochs):
        gradients = [0.0] * (feature_count + 1)
        for row, target in zip(features, targets, strict=True):
            prediction = weights[0]
            for feature_index, value in enumerate(row):
                prediction += weights[feature_index + 1] * value
            error = prediction - target
            gradients[0] += error
            for feature_index, value in enumerate(row):
                gradients[feature_index + 1] += error * value

        row_count = float(len(features))
        for weight_index in range(len(weights)):
            weights[weight_index] -= learning_rate * gradients[weight_index] / row_count

    return weights


def score_model(features: list[list[float]], targets: list[float], weights: list[float]) -> float:
    squared_error = 0.0

    if (
        type(features) is list
        and type(targets) is list
        and type(weights) is list
        and len(features) > 0
        and len(features) == len(targets)
        and len(weights) == len(features[0]) + 1
        and all(type(target) is float for target in targets)
        and all(type(weight) is float for weight in weights)
        and all(
            type(row) is list
            and len(row) == len(weights) - 1
            and all(type(value) is float for value in row)
            for row in features
        )
    ):
        feature_count: cython.Py_ssize_t = len(weights) - 1
        flat = array.array("d")
        for row in features:
            flat.extend(row)
        flat_view: cython.double[::1] = flat
        target_buffer = array.array("d", targets)
        target_view: cython.double[::1] = target_buffer
        weight_buffer = array.array("d", weights)
        weight_view: cython.double[::1] = weight_buffer

        row_index: cython.Py_ssize_t = 0
        feature_index: cython.Py_ssize_t
        offset: cython.Py_ssize_t = 0
        prediction: cython.double
        diff: cython.double
        squared_error_c: cython.double = 0.0
        value: cython.double

        while row_index < len(features):
            prediction = weight_view[0]
            feature_index = 0
            while feature_index < feature_count:
                value = flat_view[offset + feature_index]
                prediction += weight_view[feature_index + 1] * value
                feature_index += 1
            diff = prediction - target_view[row_index]
            squared_error_c += diff * diff
            offset += feature_count
            row_index += 1

        return squared_error_c / float(len(features))

    for row, target in zip(features, targets, strict=True):
        prediction = weights[0]
        for feature_index, value in enumerate(row):
            prediction += weights[feature_index + 1] * value
        diff = prediction - target
        squared_error += diff * diff
    return squared_error / float(len(features))


def run() -> None:
    features, targets = build_dataset(sample_count=800, feature_count=5)
    weights = fit_multiple_regression(features, targets)
    mean_squared_error = score_model(features, targets, weights)
    print("weights:", weights)
    print("mse:", round(mean_squared_error, 6))


if __name__ == "__main__":
    run()
