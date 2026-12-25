"""What correct and fast mean for checksums.py."""

TEXT = bytes(range(256)) * 40


def cases(m):
    for data in (b"", b"a", b"foobar", TEXT):
        yield f"fnv1a_64 of {len(data)} bytes", lambda data=data: m.fnv1a_64(data)
        yield f"adler32 of {len(data)} bytes", lambda data=data: m.adler32(data)
    yield "fnv1a_64 with a zero seed", lambda: m.fnv1a_64(b"abc", seed=0)
    yield "fnv1a_64 of a bytearray", lambda: m.fnv1a_64(bytearray(b"abc"))
    yield "fnv1a_64 of text", lambda: m.fnv1a_64("abc")
    yield "weighted_sum of nothing", lambda: m.weighted_sum([])
    yield "weighted_sum of small numbers", lambda: m.weighted_sum([3, -1, 4])
    yield "weighted_sum past 32 bits", lambda: m.weighted_sum([2**31, 2**31])
    yield "weighted_sum past 64 bits", lambda: m.weighted_sum([2**62, 2**62, 2**62])
    yield "weighted_sum of huge numbers", lambda: m.weighted_sum([10**30, 1])


def bench(m):
    m.fnv1a_64(TEXT)
    m.adler32(TEXT)
    m.weighted_sum(list(range(5000)))
