"""What correct and fast mean for fuzzy_arithmetic.py."""

POINTS = [(1.0, 1.3, 1.8), (0.9, 1.1, 1.6), (1.2, 1.4, 1.9), (1.1, 1.5, 2.0)]
WEIGHTS = [0.25, 0.35, 0.2, 0.2]


def plain(number):
    return (number.low, number.peak, number.high)


def cases(m):
    number = m.TriangularFuzzyNumber
    a, b = number(1.0, 2.0, 3.0), number(-1.0, 0.5, 4.0)
    signals = [number(*point) for point in POINTS]
    yield "add", lambda: plain(a.add(b))
    yield "scale up", lambda: plain(b.scale(2.0))
    yield "scale by a negative swaps the ends", lambda: plain(b.scale(-2.0))
    yield "multiply across zero", lambda: plain(a.multiply(b))
    yield "centroid", lambda: b.centroid()
    yield "equality", lambda: (a == number(1.0, 2.0, 3.0), a == b)
    yield "repr", lambda: repr(a)
    yield "combine", lambda: plain(m.combine_sensor_readings(signals, WEIGHTS, 50))
    yield "combine with a missing weight", lambda: plain(m.combine_sensor_readings(signals, WEIGHTS[:3]))
    yield "combine nothing", lambda: plain(m.combine_sensor_readings([], []))
    yield "combine zero times", lambda: plain(m.combine_sensor_readings(signals, WEIGHTS, 0))


def bench(m):
    signals = [m.TriangularFuzzyNumber(*point) for point in POINTS]
    m.combine_sensor_readings(signals, WEIGHTS)
