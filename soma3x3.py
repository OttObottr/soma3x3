"""
soma3x3.py — Reference SDK & runtime engine for Soma 3x3 (v0.4).

Exports:
- soma3x3_dots(x):       1..729 <-> 3-char Braille glyph codec (numpy & bool safe)
- soma729_rollup(grid):  6 trits, 3 realm digits, soma_id, glyph, and <=4 probes
- soma27_raw(grid):      Unnormalized 27D projection (resting norm^2 = 1/3)
- soma27_unit(grid):     Realm-balanced (or flat) 27D unit vector for vector DBs
- soma_similarity(...):  Realm, Heart-gated, energy-gated, or flat similarity
- expected_channel_from_logprobs(...): BPE whitespace-safe logprob expectation
"""

from __future__ import annotations

import math
import numbers
from dataclasses import dataclass
from typing import Literal, Mapping, Sequence

SQRT2 = math.sqrt(2.0)
SQRT3 = math.sqrt(3.0)
SQRT6 = math.sqrt(6.0)

# True = Opponent hexagonal cone, False = Additive orthogonal axes (T1..T9)
TRIAD_IS_OPPONENT: tuple[bool, ...] = (
    True, True, True,    # Heart:     T1_Spirit, T2_Pull,   T3_Edge
    True, False, False,  # Sensorium: T4_Tempo,  T5_Medium, T6_Mind
    True, True, False,   # Horizon:   T7_Agency, T8_Field,  T9_Weight
)

L_DOTS = (4, 6, 7)
R_DOTS = (32, 48, 56)

Triad = tuple[float, float, float]
RealmGrid = tuple[Triad, Triad, Triad]
SomaGrid = tuple[RealmGrid, RealmGrid, RealmGrid]


@dataclass(frozen=True)
class SomaRollup:
    trits: tuple[int, int, int, int, int, int]
    realms: tuple[int, int, int]
    soma_id: int
    glyph: str
    probes: tuple[int, ...]


def validate_grid(grid: Sequence[Sequence[Sequence[float]]]) -> SomaGrid:
    """Validate and coerce any nested 3x3x3 sequence (or ndarray) into [1.0, 9.0] floats."""
    if len(grid) != 3:
        raise ValueError(f"Expected 3 realms, got {len(grid)}")
    realms: list[RealmGrid] = []
    for r_idx, realm in enumerate(grid):
        if len(realm) != 3:
            raise ValueError(f"Realm {r_idx} must have 3 triads, got {len(realm)}")
        triads: list[Triad] = []
        for t_idx, triad in enumerate(realm):
            if len(triad) != 3:
                raise ValueError(f"Triad ({r_idx}, {t_idx}) must have 3 channels, got {len(triad)}")
            vals: list[float] = []
            for v in triad:
                if isinstance(v, bool):
                    raise ValueError(f"Boolean {v!r} is not a valid channel score")
                fv = float(v)
                if math.isnan(fv) or not (1.0 <= fv <= 9.0):
                    raise ValueError(f"Channel value {v!r} out of valid [1.0, 9.0] range")
                vals.append(fv)
            triads.append((vals[0], vals[1], vals[2]))
        realms.append((triads[0], triads[1], triads[2]))
    return (realms[0], realms[1], realms[2])


# ---------------------------------------------------------------------------
# 1. Braille Glyph Codec (1..729 <-> 3-char zero-free Braille equalizer)
# ---------------------------------------------------------------------------

def soma3x3_dots(x: int | str) -> str | int:
    """Encode a 1..729 integer (including numpy integers) to 3 Braille chars, or decode back."""
    if isinstance(x, numbers.Integral) and not isinstance(x, bool):
        val = int(x)
        if 1 <= val <= 729:
            n = val - 1
            return "".join(
                chr(0x2800 | L_DOTS[n // 3 ** (5 - 2 * i) % 3] | R_DOTS[n // 3 ** (4 - 2 * i) % 3])
                for i in range(3)
            )
    elif isinstance(x, str) and len(x) == 3:
        try:
            return 1 + sum(
                (L_DOTS.index((ord(c) - 0x2800) & 7) * 3 + R_DOTS.index((ord(c) - 0x2800) & ~7)) * (9 ** (2 - i))
                for i, c in enumerate(x)
            )
        except ValueError:
            pass
    raise ValueError(f"Expected int in 1..729 or valid 3-char soma glyph, got {x!r}")


# ---------------------------------------------------------------------------
# 2. Direct 1..9 Vector Projection (soma27 & 3x9D Realm Slices)
# ---------------------------------------------------------------------------

def _project_triad(a: float, b: float, c: float, opponent: bool) -> Triad:
    if opponent:
        return (
            (2.0 * a - b - c) / SQRT6,
            (b - c) / SQRT2,
            (a + b + c - 2.0) / (3.0 * SQRT3),
        )
    return (
        (9.0 * a - 7.0) / 18.0,
        (9.0 * b - 7.0) / 18.0,
        (9.0 * c - 7.0) / 18.0,
    )


def soma27_raw(grid: Sequence[Sequence[Sequence[float]]]) -> tuple[float, ...]:
    """Project a 3x3x3 grid in [1, 9] to its unnormalized 27D vector (resting norm^2 = 1/3)."""
    g = validate_grid(grid)
    flat_triads = [triad for realm in g for triad in realm]
    coords: list[float] = []
    for (a, b, c), is_opp in zip(flat_triads, TRIAD_IS_OPPONENT):
        coords.extend(_project_triad(a, b, c, is_opp))
    return tuple(coords)


def _dot(u: Sequence[float], v: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(u, v))


def _norm(u: Sequence[float]) -> float:
    return math.sqrt(_dot(u, u))


def _cosine_and_gate(u: Sequence[float], v: Sequence[float], energy_gated: bool) -> float:
    nu, nv = _norm(u), _norm(v)
    cos = _dot(u, v) / (nu * nv)
    if energy_gated:
        radial_gate = (2.0 * nu * nv) / (nu * nu + nv * nv)
        return cos * radial_gate
    return cos


def soma27_unit(
    grid: Sequence[Sequence[Sequence[float]]],
    mode: Literal["realm", "flat"] = "realm",
) -> tuple[tuple[float, ...], tuple[float, float, float]]:
    """
    Return (unit_27d_vector, realm_l2_norms) for vector DB indexing.
    - mode="realm" (v0.4 default): Packs [r1_hat, r2_hat, r3_hat] / sqrt(3) so standard
      27D cosine / dot product in pgvector or FAISS equals 3x9D Realm similarity.
    - mode="flat": Global v / ||v||_2 normalization.
    """
    raw = soma27_raw(grid)
    r1, r2, r3 = raw[0:9], raw[9:18], raw[18:27]
    norms = (_norm(r1), _norm(r2), _norm(r3))

    if mode == "realm":
        packed: list[float] = []
        for slc, n_m in zip((r1, r2, r3), norms):
            scale = n_m * SQRT3
            packed.extend(x / scale for x in slc)
        return tuple(packed), norms

    if mode == "flat":
        global_n = _norm(raw)
        return tuple(x / global_n for x in raw), norms

    raise ValueError(f"Unknown mode {mode!r}; expected 'realm' or 'flat'")


def soma_similarity(
    grid_a: Sequence[Sequence[Sequence[float]]],
    grid_b: Sequence[Sequence[Sequence[float]]],
    mode: Literal["realm", "flat"] = "realm",
    *,
    heart_gated: bool = False,
    energy_gated: bool = False,
) -> float:
    """
    Compute similarity between two 3x3x3 Soma grids:
    - mode="realm": Equal 1/3 chord across 9D Heart, Sensorium, and Horizon vectors.
    - mode="flat":  Global 27D cosine similarity.
    - heart_gated:  In "realm" mode, scales Sensorium & Horizon by the zero-free,
                    norm-weighted cubic gate g1 = (1 + ||a1||*||b1|| * ((1 + c1)/2)^3) /
                    (1 + ||a1||*||b1||) so vivid opposite emotional states cannot match
                    on high pace/focus alone without letting hushed 1..2 jitter veto flow.
    - energy_gated: Multiplies cosine(s) by 2*||a||*||b|| / (||a||^2 + ||b||^2).
    """
    va = soma27_raw(grid_a)
    vb = soma27_raw(grid_b)

    if mode == "flat":
        return _cosine_and_gate(va, vb, energy_gated=energy_gated)

    if mode == "realm":
        c_heart = _cosine_and_gate(va[0:9], vb[0:9], energy_gated=energy_gated)
        c_sens = _cosine_and_gate(va[9:18], vb[9:18], energy_gated=energy_gated)
        c_horiz = _cosine_and_gate(va[18:27], vb[18:27], energy_gated=energy_gated)
        if heart_gated:
            na, nb = _norm(va[0:9]), _norm(vb[0:9])
            c1 = _dot(va[0:9], vb[0:9]) / (na * nb)
            g1 = (1.0 + na * nb * ((1.0 + c1) * 0.5) ** 3) / (1.0 + na * nb)
            return (c_heart + g1 * (c_sens + c_horiz)) / 3.0
        return (c_heart + c_sens + c_horiz) / 3.0

    raise ValueError(f"Unknown mode {mode!r}; expected 'realm' or 'flat'")


def realm_cosines(
    grid_a: Sequence[Sequence[Sequence[float]]],
    grid_b: Sequence[Sequence[Sequence[float]]],
) -> tuple[float, float, float]:
    """Return individual (cos_Heart, cos_Sensorium, cos_Horizon) 9D cosines."""
    va, vb = soma27_raw(grid_a), soma27_raw(grid_b)
    return (
        _cosine_and_gate(va[0:9], vb[0:9], False),
        _cosine_and_gate(va[9:18], vb[9:18], False),
        _cosine_and_gate(va[18:27], vb[18:27], False),
    )


# ---------------------------------------------------------------------------
# 3. 1..729 Ternary Rollup & Top-2 Boundary Probes
# ---------------------------------------------------------------------------

def _pool(vals: Sequence[float]) -> float:
    return (2.0 / 3.0) * max(vals) + (1.0 / 3.0) * (sum(vals) / len(vals))


def _tri_with_probe(delta: float) -> tuple[int, tuple[float, int] | None]:
    """Quantize delta into {1, 2, 3} and return (margin, neighbor_trit) if within +-0.5 of +-1.5."""
    trit = 1 if delta < -1.5 else (3 if delta > 1.5 else 2)
    if -2.0 <= delta <= -1.0:
        neighbor = 2 if trit == 1 else 1
        return trit, (abs(delta + 1.5), neighbor)
    if 1.0 <= delta <= 2.0:
        neighbor = 2 if trit == 3 else 3
        return trit, (abs(delta - 1.5), neighbor)
    return trit, None


def _surge_with_probe(h_peak: float) -> tuple[int, tuple[float, int] | None]:
    """Quantize Heart surge h_peak against 3.5 and 6.0 with +-0.5 boundary detection."""
    trit = 1 if h_peak < 3.5 else (3 if h_peak > 6.0 else 2)
    if 3.0 <= h_peak <= 4.0:
        neighbor = 2 if trit == 1 else 1
        return trit, (abs(h_peak - 3.5), neighbor)
    if 5.5 <= h_peak <= 6.5:
        neighbor = 2 if trit == 3 else 3
        return trit, (abs(h_peak - 6.0), neighbor)
    return trit, None


def _trits_to_soma_id(trits: Sequence[int]) -> tuple[tuple[int, int, int], int]:
    r1 = 3 * (trits[0] - 1) + trits[1]
    r2 = 3 * (trits[2] - 1) + trits[3]
    r3 = 3 * (trits[4] - 1) + trits[5]
    return (r1, r2, r3), 81 * (r1 - 1) + 9 * (r2 - 1) + r3


def soma729_rollup(grid: Sequence[Sequence[Sequence[float]]]) -> SomaRollup:
    """Compute 6 trits, 3 Base-9 realm digits, 1..729 soma_id, Braille glyph, and <=4 boundary probes."""
    heart, sensorium, horizon = validate_grid(grid)

    (joy, sadness, fear), (warmth, longing, disgust), (awe, exposure, anger) = heart
    (stillness, pace, strain), (body, texture, idea), (focus, depth, surprise) = sensorium
    (command, flow, yield_ch), (solitude, social, vastness), (roots, future, stakes) = horizon

    # 1. Heart (t1_Tone, t2_Surge) — Longing intentionally excluded from t1
    d1 = _pool((joy, warmth, awe)) - _pool((sadness, fear, disgust, exposure, anger))
    t1, p1 = _tri_with_probe(d1)

    heart_sorted = sorted((joy, sadness, fear, warmth, longing, disgust, awe, exposure, anger), reverse=True)
    h_peak = (2.0 / 3.0) * heart_sorted[0] + (1.0 / 3.0) * heart_sorted[1]
    t2, p2 = _surge_with_probe(h_peak)

    # 2. Sensorium (t3_Tempo, t4_Medium)
    d3 = _pool((pace, strain, surprise)) - stillness
    t3, p3 = _tri_with_probe(d3)

    d4 = _pool((idea, focus, depth)) - _pool((body, texture))
    t4, p4 = _tri_with_probe(d4)

    # 3. Horizon (t5_Agency, t6_Reach)
    d5 = 4.0 * (command - yield_ch) / (flow + 3.0)
    t5, p5 = _tri_with_probe(d5)

    outward = (2.0 / 3.0) * _pool((social, vastness)) + (1.0 / 3.0) * _pool((roots, future, stakes))
    d6 = outward - solitude
    t6, p6 = _tri_with_probe(d6)

    base_trits = (t1, t2, t3, t4, t5, t6)
    realms, soma_id = _trits_to_soma_id(base_trits)

    borderline: list[tuple[float, int, int]] = []
    for idx, probe in enumerate((p1, p2, p3, p4, p5, p6)):
        if probe is not None:
            margin, neighbor = probe
            borderline.append((margin, idx, neighbor))
    borderline.sort(key=lambda item: (item[0], item[1]))

    trit_combos: list[list[int]] = [list(base_trits)]
    for _, idx, neighbor in borderline[:2]:
        expanded: list[list[int]] = []
        for combo in trit_combos:
            flipped = list(combo)
            flipped[idx] = neighbor
            expanded.append(flipped)
        trit_combos.extend(expanded)

    probes = tuple(_trits_to_soma_id(c)[1] for c in trit_combos)
    glyph = str(soma3x3_dots(soma_id))
    return SomaRollup(trits=base_trits, realms=realms, soma_id=soma_id, glyph=glyph, probes=probes)


# ---------------------------------------------------------------------------
# 4. BPE Whitespace-Safe Logprob Expectation Helper
# ---------------------------------------------------------------------------

def expected_channel_from_logprobs(token_logprobs: Mapping[str, float]) -> float:
    """
    Compute E[s] = sum_{k=1..9} k * P(k) in [1.0, 9.0], coalescing BPE whitespace
    variants such as '8' and ' 8' via log-sum-exp before normalizing over 1..9.
    """
    digit_logs: dict[int, list[float]] = {k: [] for k in range(1, 10)}
    for tok, lp in token_logprobs.items():
        stripped = tok.strip()
        if len(stripped) == 1 and "1" <= stripped <= "9":
            digit_logs[int(stripped)].append(float(lp))

    active = {k: lps for k, lps in digit_logs.items() if lps}
    if not active:
        raise ValueError("No probability mass found on digit tokens '1'..'9'")

    merged_lp: dict[int, float] = {}
    for k, lps in active.items():
        m = max(lps)
        merged_lp[k] = m + math.log(sum(math.exp(lp - m) for lp in lps))

    max_lp = max(merged_lp.values())
    unnorm = {k: math.exp(lp - max_lp) for k, lp in merged_lp.items()}
    total = sum(unnorm.values())
    return sum(k * (w / total) for k, w in unnorm.items())


# ---------------------------------------------------------------------------
# 5. Self-Contained Unit Tests & 5-Pair Benchmark Suite
# ---------------------------------------------------------------------------

def _run_tests() -> None:
    for sid in range(1, 730):
        g = soma3x3_dots(sid)
        assert isinstance(g, str) and len(g) == 3 and "\u2800" not in g
        assert soma3x3_dots(g) == sid

    for bad in (True, False, 0, 730, "abc"):
        try:
            soma3x3_dots(bad)  # type: ignore[arg-type]
            raise AssertionError(f"Should have rejected {bad!r}")
        except ValueError:
            pass

    rest_grid = [[[1, 1, 1]] * 3 for _ in range(3)]
    v_rest = soma27_raw(rest_grid)
    assert math.isclose(_dot(v_rest, v_rest), 1.0 / 3.0, rel_tol=1e-12)
    u_rest, r_norms = soma27_unit(rest_grid, mode="realm")
    assert math.isclose(_dot(u_rest, u_rest), 1.0, rel_tol=1e-12)
    assert all(math.isclose(rn, 1.0 / 3.0, rel_tol=1e-12) for rn in r_norms)

    mid_rollup = soma729_rollup([[[5, 5, 5]] * 3 for _ in range(3)])
    assert mid_rollup.soma_id == 365 and mid_rollup.glyph == "⠶⠶⠶"

    ev = expected_channel_from_logprobs({"8": math.log(0.35), " 8": math.log(0.45), " 7": math.log(0.20)})
    assert math.isclose(ev, 7.80, rel_tol=1e-12)

    moments = {
        "1A_grief_watch":  [[[1,4,1],[1,4,1],[1,3,1]], [[7,3,2],[4,7,7],[8,8,2]], [[7,7,2],[8,1,1],[6,4,5]]],
        "1B_joy_watch":    [[[4,1,1],[4,1,1],[3,1,1]], [[7,3,2],[4,7,7],[8,8,2]], [[7,7,2],[8,1,1],[6,4,5]]],
        "2A_sat_espresso": [[[8,1,1],[8,3,1],[6,1,1]], [[5,7,2],[6,7,8],[7,7,6]], [[7,8,2],[2,8,4],[4,8,4]]],
        "2B_er_code_blue": [[[1,3,8],[2,1,5],[1,6,5]], [[1,8,9],[8,7,7],[9,7,7]], [[8,6,4],[1,8,3],[2,6,9]]],
        "3A_lonely_crowd": [[[1,6,3],[1,7,1],[6,7,1]], [[2,7,5],[5,8,3],[3,4,5]], [[2,3,7],[7,7,8],[1,4,3]]],
        "3B_cozy_cabin":   [[[5,1,1],[8,3,1],[3,1,1]], [[9,1,1],[7,8,5],[7,7,2]], [[5,7,1],[9,1,1],[6,2,1]]],
        "4A_roast_battle": [[[5,1,2],[2,1,5],[2,5,7]], [[2,8,5],[5,5,8],[8,6,8]], [[8,6,2],[1,8,3],[3,5,6]]],
        "5B_studio_jam":   [[[8,1,1],[7,4,1],[7,2,1]], [[3,8,3],[8,9,6],[8,6,7]], [[6,9,2],[1,9,3],[5,7,4]]],
    }

    r_esp = soma729_rollup(moments["2A_sat_espresso"])
    assert (r_esp.trits, r_esp.realms, r_esp.soma_id) == ((3, 3, 2, 2, 3, 3), (9, 5, 9), 693)
    assert r_esp.probes == (693, 720, 690, 717) and r_esp.glyph == "⠿⠶⠿"

    # Guard 1: Hushed 1..2 Heart jitter must not veto identical Sensorium/Horizon
    hush_a = [[[2, 1, 1], [1, 1, 1], [1, 1, 1]], *moments["1A_grief_watch"][1:]]
    hush_b = [[[1, 2, 1], [1, 1, 1], [1, 1, 1]], *moments["1A_grief_watch"][1:]]
    assert soma_similarity(hush_a, hush_b, mode="realm", heart_gated=True) > 0.30

    # Guard 2: Equal 3-way conflict (9,9,9) collides with rest (1,1,1) in pure cosine; energy_gated separates them
    all_nines = [[[9, 9, 9]] * 3 for _ in range(3)]
    assert math.isclose(realm_cosines(rest_grid, all_nines)[0], 1.0, abs_tol=1e-12)
    assert soma_similarity(rest_grid, all_nines, mode="realm", energy_gated=True) < 0.10

    pairs = [
        ("1. Grief vs Joy Craft",    "1A_grief_watch",  "1B_joy_watch",    0.858, 0.547, -0.060),
        ("2. Espresso vs ER Trauma", "2A_sat_espresso", "2B_er_code_blue", 0.376, 0.342, -0.163),
        ("3. Lonely Crowd vs Cabin", "3A_lonely_crowd", "3B_cozy_cabin",   0.015, 0.002, -0.040),
        ("4. Roast vs Espresso",     "4A_roast_battle", "2A_sat_espresso", 0.645, 0.609,  0.101),
        ("5. Espresso vs 1AM Jam",   "2A_sat_espresso", "5B_studio_jam",   0.965, 0.967,  0.951),
    ]

    print(f"{'Pair':<26} | {'Flat 27D':>8} | {'3x9D':>7} | {'H-Gated':>8} | {'IDs & Glyphs'}")
    print("-" * 78)
    for label, ka, kb, exp_flat, exp_realm, exp_gated in pairs:
        ga, gb = moments[ka], moments[kb]
        ra, rb = soma729_rollup(ga), soma729_rollup(gb)
        c_flat = soma_similarity(ga, gb, mode="flat")
        c_realm = soma_similarity(ga, gb, mode="realm")
        c_gated = soma_similarity(ga, gb, mode="realm", heart_gated=True)

        # Verify single-vector DB dot product matches 3x9D Realm cosine identically
        ua, _ = soma27_unit(ga, mode="realm")
        ub, _ = soma27_unit(gb, mode="realm")
        assert math.isclose(_dot(ua, ub), c_realm, abs_tol=1e-12)

        assert abs(c_flat - exp_flat) < 1e-3 and abs(c_realm - exp_realm) < 1e-3 and abs(c_gated - exp_gated) < 1e-3
        print(
            f"{label:<26} | {c_flat:>+8.3f} | {c_realm:>+7.3f} | {c_gated:>+8.3f} | "
            f"{ra.soma_id:>3} ({ra.glyph}) vs {rb.soma_id:>3} ({rb.glyph})"
        )
    print("\nAll soma3x3 v0.4 assertions passed.")


if __name__ == "__main__":
    _run_tests()
