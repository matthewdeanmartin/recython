"""What correct and fast mean for multiple_regression.py."""


def cases(m):
    features, targets = m.build_dataset(40, 3)
    yield "build_dataset", lambda: m.build_dataset(12, 4)
    yield "build an empty dataset", lambda: m.build_dataset(0, 4)
    yield "fit", lambda: m.fit_multiple_regression(features, targets, epochs=25)
    yield "fit by keyword", lambda: m.fit_multiple_regression(features, targets, learning_rate=1e-5, epochs=3)
    yield "fit for no epochs", lambda: m.fit_multiple_regression(features, targets, epochs=0)
    yield "fit with a missing target", lambda: m.fit_multiple_regression(features, targets[:-1], epochs=1)
    yield "fit nothing", lambda: m.fit_multiple_regression([], [])
    yield "score", lambda: m.score_model(features, targets, [1.0, 2.0, 3.0, 4.0])
    yield "score with a missing weight", lambda: m.score_model(features, targets, [1.0, 2.0])


def bench(m):
    features, targets = m.build_dataset(200, 5)
    m.score_model(features, targets, m.fit_multiple_regression(features, targets, epochs=50))
