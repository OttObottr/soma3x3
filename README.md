# soma3x3

**A ternary encoding for the felt, non-topical context around any topic.**

Standard embeddings index **nouns and surface subject matter**—grouping a buzzing Saturday morning espresso table with coffee-roasting articles instead of a late-night studio jam where every riff clicks. `soma3x3` captures how a moment *feels from the inside* across a `3 × 3 × 3` triad grid, projecting to a 27D unit vector and a compact `1..729` ternary ID.

Every `soma_id` (`1..729`) also packs losslessly into a 3-character Braille vibe glyph—e.g., `693` → `⠿⠶⠿`.

---

## Scale (`1..9`)

Every channel starts at `1` (the natural resting hum) and rises across three ternary bands only when active inside the moment:

- **`1..3` — Hushed:** resting hum (`1`) to subtle trace or spark (`2..3`)
- **`4..6` — Present:** clear, steady current moving through the moment
- **`7..9` — Vivid:** fills awareness (`7..8`) to peak crest (`9`)

Before scoring, inhabit the primary actor inside the moment (`role`, $\le 8$ words) and name its concrete sensory/emotional texture (`feel`, 15–25 words). For media or artifacts (a film, song, or article), inhabit the person *experiencing* it unless the prompt specifies a character inside the work.

---

## The 3×3×3 Grid

Six triads encode **opponent** tensions (pure notes and two-note chords around a hexagon); three encode **additive** richness (orthogonal axes that stack without cancelling).

| Realm | Triad | Mode | Channels | Example Chord / Blend |
| :--- | :--- | :--- | :--- | :--- |
| **Heart** | `Spirit` | Opponent | `Joy` · `Sadness` · `Fear` | `Joy + Fear` = electric thrill |
| **Heart** | `Pull` | Opponent | `Warmth` · `Longing` · `Disgust` | `Warmth + Longing` = bittersweet pull |
| **Heart** | `Edge` | Opponent | `Awe` · `Exposure` · `Anger` | `Awe + Exposure` = wide-open wonder |
| **Sensorium** | `Tempo` | Opponent | `Stillness` · `Pace` · `Strain` | `Stillness + Pace` = unhurried liveliness |
| **Sensorium** | `Medium` | Additive | `Body` · `Texture` · `Idea` | `Body + Texture + Idea` = full-spectrum craft |
| **Sensorium** | `Mind` | Additive | `Focus` · `Depth` · `Surprise` | `Focus + Depth + Surprise` = playful mastery |
| **Horizon** | `Agency` | Opponent | `Command` · `Flow` · `Yield` | `Command + Flow` = effortless mastery |
| **Horizon** | `Field` | Opponent | `Solitude` · `Social` · `Vastness` | `Social + Vastness` = crowd/city buzz |
| **Horizon** | `Weight` | Additive | `Roots` · `Future` · `Stakes` | `Roots + Future + Stakes` = living legacy |

---

## Encoding Math

### 1. 27D Vector (`soma27`)

Shift each triad $(a, b, c) \in [1, 9]^3$ to baseline-zero activations $u = a - 1,\; v = b - 1,\; w = c - 1 \in [0, 8]$:

- **Opponent triads** (`Spirit`, `Pull`, `Edge`, `Tempo`, `Agency`, `Field`) map onto a shifted hexagonal cone:
  $$x = \frac{2u - v - w}{\sqrt{6}}, \qquad y = \frac{v - w}{\sqrt{2}}, \qquad z = \frac{u + v + w + 1}{3\sqrt{3}}$$

- **Additive triads** (`Medium`, `Mind`, `Weight`) map onto matched orthogonal axes so multi-channel richness stacks instead of cancelling:
  $$(x, y, z) = \left(\frac{9u + 2}{18},\; \frac{9v + 2}{18},\; \frac{9w + 2}{18}\right)$$

Every resting triad `(1, 1, 1)` carries identical squared norm $\frac{1}{27}$—giving a total resting squared norm of $\frac{1}{3}$ across all 9 triads (no division-by-zero, clean angular separation even for hushed `2..3` moments) when concatenated into $\mathbf{v} \in \mathbb{R}^{27}$ and L2-normalized to $\hat{\mathbf{v}} = \mathbf{v} / \Vert{}\mathbf{v}\Vert{}_2$. When separating hushed sparks from vivid peaks matters, weight $\hat{\mathbf{a}}\cdot\hat{\mathbf{b}}$ by the radial gate $\frac{2\,\Vert{}\mathbf{a}\Vert{}_2\Vert{}\mathbf{b}\Vert{}_2}{\Vert{}\mathbf{a}\Vert{}_2^2 + \Vert{}\mathbf{b}\Vert{}_2^2}$.

### 2. `1..729` Ternary ID (`soma_id`)

With $\text{pool}(S) = \frac{2}{3}\max(S) + \frac{1}{3}\,\text{mean}(S)$ and $\text{tri}(\Delta) = 1 \text{ if } \Delta < -1.5,\; 3 \text{ if } \Delta > 1.5,\; \text{else } 2$:

- **Heart (`t1, t2`):**
  - `t1 = tri(pool(Joy, Warmth, Awe) - pool(Sadness, Fear, Disgust, Exposure, Anger))` *(note: `Longing` is liminal—it drives `t2` without biasing `t1`)*
  - `t2 = 1 if h < 3.5, 3 if h > 6.0, else 2` where $h = \frac{2}{3}\text{top}_1(\text{Heart}) + \frac{1}{3}\text{top}_2(\text{Heart})$
- **Sensorium (`t3, t4`):**
  - `t3 = tri(pool(Pace, Strain, Surprise) - Stillness)`
  - `t4 = tri(pool(Idea, Focus, Depth) - pool(Body, Texture))`
- **Horizon (`t5, t6`):**
  - `t5 = tri(4 * (Command - Yield) / (Flow + 3))` *(`Flow` pulls steering/yielding toward the attuned center)*
  - `t6 = tri((2/3)*pool(Social, Vastness) + (1/3)*pool(Roots, Future, Stakes) - Solitude)`

Fold each realm's trit pair into `1..9` via $R_m = 3(t_{2m-1} - 1) + t_{2m}$, then into `1..729` (balanced center `[5, 5, 5] = 365`):

$$\text{soma\_id} = 81(R_1 - 1) + 9(R_2 - 1) + R_3$$

**Boundary Probes:** When querying by bucket, flag any trit within $\pm 0.5$ of a threshold ($\vert{}\Delta\vert{} \in [1.0, 2.0]$, or $h \in [3.0, 4.0] \cup [5.5, 6.5]$). Expand up to the **2 tightest** borderline trits (at most 4 bucket IDs total, strictly in `1..729`) so edge moments never miss across a boundary without combinatorially exploding.

---

## Example

> **Role:** Friend jamming on wild ideas over Saturday espresso  
> **Feel:** Rich espresso warmth and sunlit patio hum, leaning in over notebooks, trading rapid-fire riffs and easy laughs as half-formed sparks click into something real.

```yaml
heart:     [[8, 1, 1], [8, 3, 1], [6, 1, 1]]
sensorium: [[5, 7, 2], [6, 7, 8], [7, 7, 6]]
horizon:   [[7, 8, 2], [2, 8, 4], [4, 8, 4]]

# trits:  [3, 3, 2, 2, 3, 3] -> realms: [9, 5, 9] -> soma_id: 693
# probes: [693, 720, 690, 717] (d_tempo = +1.33, d_agency = +1.82 -> also checks R2=8, R3=6)
# dots:   ⠿⠶⠿ (soma_id: 693)
```
