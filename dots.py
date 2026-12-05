import numbers

L, R = (4, 6, 7), (32, 48, 56)


def soma3x3_dots(x: int | str) -> str | int:
    if isinstance(x, numbers.Integral) and not isinstance(x, bool) and 1 <= x <= 729:
        n = int(x) - 1
        return "".join(
            chr(0x2800 | L[n // 3 ** (5 - 2 * i) % 3] | R[n // 3 ** (4 - 2 * i) % 3])
            for i in range(3)
        )
    if isinstance(x, str) and len(x) == 3:
        try:
            return 1 + sum(
                (L.index((ord(c) - 0x2800) & 7) * 3 + R.index((ord(c) - 0x2800) & ~7)) * 9 ** (2 - i)
                for i, c in enumerate(x)
            )
        except ValueError:
            pass
    raise ValueError(f"Expected int in 1..729 or 3-char soma glyph, got {x!r}")
