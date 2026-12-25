"""Integer hashing, where a careless C type gives fast wrong answers."""

from __future__ import annotations

import cython


def fnv1a_64(data, seed=0xCBF29CE484222325):
    """64-bit FNV-1a."""
    view: cython.const[cython.uchar][:]
    value: cython.ulonglong
    prime: cython.ulonglong
    mask: cython.ulonglong
    i: cython.Py_ssize_t

    if (type(data) is bytes or type(data) is bytearray) and type(seed) is int:
        if len(data) == 0:
            return seed

        view = data
        value = seed & 0xFFFFFFFFFFFFFFFF
        prime = 0x100000001B3
        mask = 0xFFFFFFFFFFFFFFFF
        for i in range(view.shape[0]):
            value = ((value ^ view[i]) * prime) & mask
        return value

    value = seed
    for byte in data:
        value = ((value ^ byte) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return value


def adler32(data):
    """Adler-32, as used by zlib."""
    view: cython.const[cython.uchar][:]
    low: cython.ulonglong
    high: cython.ulonglong
    i: cython.Py_ssize_t

    if type(data) is bytes or type(data) is bytearray:
        view = data
        low = 1
        high = 0
        for i in range(view.shape[0]):
            low = (low + view[i]) % 65521
            high = (high + low) % 65521
        return (high << 16) | low

    low = 1
    high = 0
    for byte in data:
        low = (low + byte) % 65521
        high = (high + low) % 65521
    return (high << 16) | low


def weighted_sum(values):
    """Sum of position times value. The result has no upper bound."""
    items: list
    item: object
    i: cython.Py_ssize_t
    total_fast: cython.longlong
    value_fast: cython.int
    total: object
    fast: bint

    if type(values) is list and len(values) <= 50000:
        items = values
        fast = True
        for i in range(len(items)):
            item = items[i]
            if type(item) is not int or item < -2147483648 or item > 2147483647:
                fast = False
                break

        if fast:
            total_fast = 0
            for i in range(len(items)):
                value_fast = items[i]
                total_fast += (i + 1) * value_fast
            return total_fast

    total = 0
    for position, value in enumerate(values, start=1):
        total += position * value
    return total
