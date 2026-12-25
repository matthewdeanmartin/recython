from __future__ import annotations

from dataclasses import dataclass
from math import sqrt

import cython
from cython.cimports.libc.math import sqrt as c_sqrt

GRAVITATIONAL_CONSTANT = 6.67430e-11


@dataclass(slots=True)
class Body:
    mass: float
    x: float
    y: float
    vx: float
    vy: float


@cython.cclass
class _State:
    mass: cython.double
    x: cython.double
    y: cython.double
    vx: cython.double
    vy: cython.double
    ax: cython.double
    ay: cython.double


def _eligible(bodies):
    if type(bodies) is not list:
        return False

    seen = set()
    for body in bodies:
        if type(body) is not Body or id(body) in seen:
            return False
        seen.add(id(body))
        if (
            type(body.mass) is not float
            or type(body.x) is not float
            or type(body.y) is not float
            or type(body.vx) is not float
            or type(body.vy) is not float
        ):
            return False
    return True


@cython.cfunc
def _advance_numeric(
    bodies: list, dt: cython.double, steps: cython.Py_ssize_t
) -> cython.void:
    n: cython.Py_ssize_t = len(bodies)
    i: cython.Py_ssize_t
    j: cython.Py_ssize_t
    step: cython.Py_ssize_t = 0
    ax: cython.double
    ay: cython.double
    dx: cython.double
    dy: cython.double
    distance_sq: cython.double
    distance: cython.double
    scale: cython.double
    softening: cython.double = 1.0e3
    grav: cython.double = GRAVITATIONAL_CONSTANT
    states: list = []
    state: _State
    other: _State

    for i in range(n):
        body = bodies[i]
        state = _State()
        state.mass = body.mass
        state.x = body.x
        state.y = body.y
        state.vx = body.vx
        state.vy = body.vy
        state.ax = 0.0
        state.ay = 0.0
        states.append(state)

    while step < steps:
        for i in range(n):
            state = states[i]
            ax = 0.0
            ay = 0.0
            for j in range(n):
                if j == i:
                    continue
                other = states[j]
                dx = other.x - state.x
                dy = other.y - state.y
                distance_sq = dx * dx + dy * dy + softening
                distance = c_sqrt(distance_sq)
                scale = grav * other.mass / (distance_sq * distance)
                ax += dx * scale
                ay += dy * scale
            state.ax = ax
            state.ay = ay

        for i in range(n):
            state = states[i]
            state.vx += state.ax * dt
            state.vy += state.ay * dt
            state.x += state.vx * dt
            state.y += state.vy * dt

        step += 1

    for i in range(n):
        body = bodies[i]
        state = states[i]
        body.vx = state.vx
        body.vy = state.vy
        body.x = state.x
        body.y = state.y


@cython.cfunc
def _energy_numeric(bodies: list) -> cython.double:
    n: cython.Py_ssize_t = len(bodies)
    index: cython.Py_ssize_t
    j: cython.Py_ssize_t
    kinetic: cython.double = 0.0
    potential: cython.double = 0.0
    dx: cython.double
    dy: cython.double
    distance: cython.double
    grav: cython.double = GRAVITATIONAL_CONSTANT
    states: list = []
    state: _State
    other: _State

    for index in range(n):
        body = bodies[index]
        state = _State()
        state.mass = body.mass
        state.x = body.x
        state.y = body.y
        state.vx = body.vx
        state.vy = body.vy
        state.ax = 0.0
        state.ay = 0.0
        states.append(state)

    for index in range(n):
        state = states[index]
        kinetic += 0.5 * state.mass * (
            state.vx * state.vx + state.vy * state.vy
        )
        for j in range(index + 1, n):
            other = states[j]
            dx = other.x - state.x
            dy = other.y - state.y
            distance = c_sqrt(dx * dx + dy * dy)
            if distance == 0.0:
                raise ZeroDivisionError("float division by zero")
            potential -= grav * state.mass * other.mass / distance
    return kinetic + potential


def advance_system(bodies: list[Body], dt: float, steps: int) -> None:
    if (
        type(dt) is float
        and type(steps) is int
        and 0 <= steps <= 2147483647
        and _eligible(bodies)
    ):
        _advance_numeric(bodies, dt, steps)
        return

    softening = 1.0e3
    for _step in range(steps):
        accelerations: list[tuple[float, float]] = []
        for body in bodies:
            ax = 0.0
            ay = 0.0
            for other in bodies:
                if other is body:
                    continue
                dx = other.x - body.x
                dy = other.y - body.y
                distance_sq = dx * dx + dy * dy + softening
                distance = sqrt(distance_sq)
                scale = GRAVITATIONAL_CONSTANT * other.mass / (distance_sq * distance)
                ax += dx * scale
                ay += dy * scale
            accelerations.append((ax, ay))

        for body, (ax, ay) in zip(bodies, accelerations, strict=True):
            body.vx += ax * dt
            body.vy += ay * dt
            body.x += body.vx * dt
            body.y += body.vy * dt


def total_energy(bodies: list[Body]) -> float:
    if _eligible(bodies):
        return _energy_numeric(bodies)

    kinetic = 0.0
    potential = 0.0
    for index, body in enumerate(bodies):
        kinetic += 0.5 * body.mass * (body.vx * body.vx + body.vy * body.vy)
        for other in bodies[index + 1 :]:
            dx = other.x - body.x
            dy = other.y - body.y
            distance = sqrt(dx * dx + dy * dy)
            potential -= GRAVITATIONAL_CONSTANT * body.mass * other.mass / distance
    return kinetic + potential


def run() -> None:
    bodies = [
        Body(1.9885e30, 0.0, 0.0, 0.0, 0.0),
        Body(5.972e24, 1.496e11, 0.0, 0.0, 29_780.0),
        Body(6.39e23, 2.279e11, 0.0, 0.0, 24_077.0),
    ]
    advance_system(bodies, dt=60.0 * 60.0, steps=2_000)
    print("final energy:", f"{total_energy(bodies):.6e}")
    for body in bodies:
        print(body)


if __name__ == "__main__":
    run()
