"""Integer hashing, where a careless C type gives fast wrong answers."""

from __future__ import annotations


def fnv1a_64(data: bytes, seed: int = 0xCBF29CE484222325) -> int:
    """64-bit FNV-1a."""
    value = seed
    for byte in data:
        value = ((value ^ byte) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return value


def adler32(data: bytes) -> int:
    """Adler-32, as used by zlib."""
    low, high = 1, 0
    for byte in data:
        low = (low + byte) % 65521
        high = (high + low) % 65521
    return (high << 16) | low


def weighted_sum(values: list[int]) -> int:
    """Sum of position times value. The result has no upper bound."""
    total = 0
    for position, value in enumerate(values, start=1):
        total += position * value
    return total
