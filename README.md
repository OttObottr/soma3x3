# soma3x3

**A ternary encoding for the felt, non-topical context around any topic.**

Standard embeddings index **nouns and surface subject matter**—grouping a buzzing Saturday morning espresso table with coffee-roasting articles instead of a late-night studio jam where every riff clicks. `soma3x3` captures how a moment *feels from the inside* across a `3 × 3 × 3` triad grid, projecting to a Realm-balanced 27D unit vector (`soma27`) and a compact `1..729` ternary ID (`soma_id`).

Every `soma_id` (`1..729`) also packs losslessly into a zero-free 3-character Braille vibe glyph—from resting floor `1` (`⠤⠤⠤`) through balanced center `365` (`⠶⠶⠶`) to `693` (`⠿⠶⠿`).

---

## Scale (`1..9`)

Nothing alive has a zero state. Every channel starts at `1` (the natural resting hum) and rises across three ternary bands only when active inside the moment:

- **`1..3` — Hushed:** resting hum (`1`) to subtle trace or spark (`2..3`)
- **`4..6` — Present:** clear, steady current moving through the moment
- **`7..9` — Vivid:** fills awareness (`7..8`) to peak crest (`9`)

Before scoring, inhabit the primary actor inside the moment (`role`, $\le 8$ words) and name its concrete sensory/emotional texture (`feel`, 15–25 words). For media or artifacts (a film, song, or article), inhabit the person *experiencing* it unless the prompt specifies a character inside the work.

---

## The 3×3×3 Grid

Six triads encode **opponent** tensions (3 pure notes and 3 two-note chords around a $\pi = 3$ hexagon); three encode **additive** richness (orthogonal axes that stack without cancelling).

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

Project each triad $(a, b, c) \in [1, 9]^3$ directly without zero-shifting:

- **Opponent triads** (`Spirit`, `Pull`, `Edge`, `Tempo`, `Agency`, `Field`) map onto a shifted hexagonal cone:
  $$x = \frac{2a - b - c}{\sqrt{6}}, \qquad y = \frac{b - c}{\sqrt{2}}, \qquad z = \frac{a + b + c - 2}{3\sqrt{3}}$$

- **Additive triads** (`Medium`, `Mind`, `Weight`) map onto energy-matched orthogonal axes so multi-channel richness stacks instead of cancelling:
  $$(x, y, z) = \left(\frac{9a - 7}{18},\; \frac{9b - 7}{18},\; \frac{9c - 7}{18}\right)$$

Every resting triad `(1, 1, 1)` carries identical squared norm $\frac{1}{27}$—giving each 9D Realm vector $\mathbf{r}_m \in \mathbb{R}^9$ ($m \in \{1, 2, 3\}$) an exact resting squared norm of $\frac{1}{9}$ (norm $\frac{1}{3}$) and the full 27D vector $\mathbf{v} = [\mathbf{r}_1, \mathbf{r}_2, \mathbf{r}_3]$ a resting squared norm of $\frac{1}{3}$.

- **Realm-Balanced Unit Vector (Default):** L2-normalize each 9D Realm slice $\hat{\mathbf{r}}_m = \mathbf{r}_m / \Vert\mathbf{r}_m\Vert_2$ and concatenate $\hat{\mathbf{v}} = \frac{1}{\sqrt{3}}[\hat{\mathbf{r}}_1, \hat{\mathbf{r}}_2, \hat{\mathbf{r}}_3] \in \mathbb{R}^{27}$. Standard 27D cosine similarity $\hat{\mathbf{a}}\cdot\hat{\mathbf{b}} = \frac{1}{3}(c_1 + c_2 + c_3)$ weights `Heart`, `Sensorium`, and `Horizon` equally ($c_m = \hat{\mathbf{a}}_m\cdot\hat{\mathbf{b}}_m$), preventing intense focus or social buzz from drowning out quiet emotion.
- **Heart-Alignment Gate (Affect-Safe Retrieval):** When vivid opposite emotional states should never match on shared pace or focus alone, re-rank with $S_{\text{vibe}}(\mathbf{a}, \mathbf{b}) = \frac{1}{3}\big(c_1 + g_1(c_2 + c_3)\big)$ where $g_1 = \frac{1 + \Vert\mathbf{a}_1\Vert_2\Vert\mathbf{b}_1\Vert_2\big((1 + c_1)/2\big)^3}{1 + \Vert\mathbf{a}_1\Vert_2\Vert\mathbf{b}_1\Vert_2} \in (0, 1]$ stays strictly zero-free and prevents hushed `1..2` affect jitter from vetoing matching craft.
- **Radial Energy Gate:** Store $\Vert\mathbf{r}_m\Vert_2$ (or global $\Vert\mathbf{v}\Vert_2$) alongside $\hat{\mathbf{v}}$ and weight each cosine by $\frac{2\,\Vert\mathbf{a}_m\Vert_2\Vert\mathbf{b}_m\Vert_2}{\Vert\mathbf{a}_m\Vert_2^2 + \Vert\mathbf{b}_m\Vert_2^2}$ when separating hushed sparks (`2..3`) from vivid peaks (`7..9`)—or collinear achromatic states like resting `(1, 1, 1)` vs. 3-way conflict `(9, 9, 9)` (`+1.000` pure Heart cosine vs. `+0.080` Heart / `+0.068` 3-realm energy-gated).

### 2. `1..729` Ternary ID (`soma_id`)

With $\text{pool}(S) = \frac{2}{3}\max(S) + \frac{1}{3}\,\text{mean}(S)$ and $\text{tri}(\Delta) = 1 \text{ if } \Delta \lt -1.5,\; 3 \text{ if } \Delta \gt 1.5,\; \text{else } 2$:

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

**Boundary Probes:** When querying by bucket, flag any trit within $\pm 0.5$ of a threshold ($\vert\Delta\vert \in [1.0, 2.0]$, or $h \in [3.0, 4.0] \cup [5.5, 6.5]$). Expand up to the **2 tightest** borderline trits (at most 4 bucket IDs total, strictly in `1..729`) so edge moments never miss across a boundary without combinatorially exploding.

---

## Example

> **Role:** Friend jamming on wild ideas over Saturday espresso  
> **Feel:** Rich espresso warmth and sunlit patio hum, leaning in over notebooks, trading rapid-fire riffs and easy laughs as half-formed sparks click into something real.

~~~yaml
heart:     [[8, 1, 1], [8, 3, 1], [6, 1, 1]]
sensorium: [[5, 7, 2], [6, 7, 8], [7, 7, 6]]
horizon:   [[7, 8, 2], [2, 8, 4], [4, 8, 4]]

# trits:  [3, 3, 2, 2, 3, 3] -> realms: [9, 5, 9] -> soma_id: 693
# probes: [693, 720, 690, 717] (d_tempo = +1.33, d_agency = +1.82 -> also checks R2=8, R3=6)
# dots:   ⠿⠶⠿ (soma_id: 693)
~~~
