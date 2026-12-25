"""What correct and fast mean for orbital_mechanics.py."""

BODIES = [
    (1.9885e30, 0.0, 0.0, 0.0, 0.0),
    (5.972e24, 1.496e11, 0.0, 0.0, 29_780.0),
    (6.39e23, 2.279e11, 0.0, 0.0, 24_077.0),
]


def system(m, count=3):
    return [m.Body(*body) for body in BODIES[:count]]


def after(m, bodies, *args, **kwargs):
    m.advance_system(bodies, *args, **kwargs)
    return [(b.mass, b.x, b.y, b.vx, b.vy) for b in bodies]


def cases(m):
    yield "advance", lambda: after(m, system(m), 3600.0, 100)
    yield "advance by keyword", lambda: after(m, system(m), dt=60.0, steps=2)
    yield "advance one lonely body", lambda: after(m, system(m, 1), 3600.0, 5)
    yield "advance nothing", lambda: after(m, [], 3600.0, 5)
    yield "energy", lambda: m.total_energy(system(m))
    yield "energy of two bodies in one place", lambda: m.total_energy([m.Body(1.0, 0.0, 0.0, 0.0, 0.0)] * 2)
    yield "constant is public", lambda: m.GRAVITATIONAL_CONSTANT
    yield "repr", lambda: repr(system(m)[1])


def bench(m):
    bodies = system(m)
    m.advance_system(bodies, 3600.0, 500)
    m.total_energy(bodies)
