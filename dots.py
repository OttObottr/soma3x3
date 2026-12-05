L, R = (4, 6, 7), (32, 48, 56)

def soma3x3_dots(x):
    if type(x) is int and 1 <= x <= 729:
        return "".join(chr(0x2800 | L[(x - 1) // 3**(5 - 2*i) % 3] | R[(x - 1) // 3**(4 - 2*i) % 3]) for i in range(3))
    if type(x) is str and len(x) == 3:
        return 1 + sum((L.index((ord(c) - 0x2800) & 7) * 3 + R.index((ord(c) - 0x2800) & ~7)) * 9**(2 - i) for i, c in enumerate(x))
    raise ValueError(f"Expected int in 1..729 or 3-char soma glyph, got {x!r}")
