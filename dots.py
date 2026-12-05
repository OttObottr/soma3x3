L, R = (4, 6, 7), (32, 48, 56)

soma3x3_dots = lambda x: (
    "".join(chr(0x2800 | L[(x - 1) // 3**(5 - 2*i) % 3] | R[(x - 1) // 3**(4 - 2*i) % 3]) for i in range(3))
    if isinstance(x, int) else
    1 + sum((L.index((ord(c) - 0x2800) & 7) * 3 + R.index((ord(c) - 0x2800) & 56)) * 9**(2 - i) for i, c in enumerate(x))
)
