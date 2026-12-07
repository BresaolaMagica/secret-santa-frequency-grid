# Secret Santa Frequency-Grid Engine

A probabilistic Secret Santa assignment engine that pairs participants via combinatorial derangements and encodes each recipient inside an $L \times L$ character grid.

---

## 1. Overview & Motivation

A basic Secret Santa generator outputs a plain text pairing a giver to a receiver. This way, the host knows every giver-receiver pair and must be external to the game.

This project introduces an obfuscation layer: each giver receives a square matrix of 2-letter tokens where their assigned recipient appears slightly more frequently than any other participant.

In this way, if the host is careful and honest, he won't know all the pairs, keeping him flawlessly in the game. 

To make the puzzle non-trivial yet deterministic, generated grids must satisfy two competing criteria:
1. **Unambiguous solution:** There must be a single, strictly dominant token (no ties for the maximum frequency).
2. **Controlled visual entropy:** The winning token must not stand out immediately; background noise must remain close to a uniform distribution.

---

## 2. Tokenization & Combinatorial Pairing

### Bidirectional Token Encoding
Each participant's name is normalized and mapped to a 2-character token formed by concatenating its **last and first letter** (e.g., `"Marco"` $`\rightarrow`$ `"OM"`). 

This keeps all grid cells uniform in width while breaking immediate visual recognition. If two names collide on the same token, initialization fails explicitly (`[ERR 002]`).

> **NOTE:** This method of generating tokens is obviously not optimal because it's prone to collisions.
> I needed this program for myself and it worked for my use case and, despite being flawed, it serves well for the program demonstration.

### Derangements via Rejection Sampling
For $N \ge 3$ participants, a valid Secret Santa assignment is a **derangement**—a permutation $\sigma$ of the participant set $S$ with no fixed points:

$$\sigma(i) \neq i \quad \forall i \in \{1, \dots, N\}$$

The engine generates uniform random permutations via Fisher–Yates-style random extraction and applies rejection sampling until a valid derangement is found.

Since the asymptotic probability that a random permutation is a derangement converges rapidly to $1/e \approx 0.368$, expected generation requires fewer than $3$ trials on average.

---

## 3. Grid Model & Alphabet Restriction

For a given giver $g$, the engine builds a grid of side $L$ ($L^2$ total cells) by sampling uniformly from the reduced alphabet $S \setminus \{g\}$ of cardinality:

$$m = N - 1$$

Excluding the giver's own token prevents self-draws at the grid level and ensures that at least one token has zero frequency in the global count vector.

Although rendered as a 2D $L \times L$ matrix for readability, all statistical tests are **geometry-blind**: the grid is evaluated as an unordered 1D multiset of $L^2$ tokens.

---

## 4. The Intuition Degree ($GI$)

To quantify how easily a human observer can spot the winning token at a glance, we define the **Intuition Degree ($GI$)** as the $L^\gamma$-dispersion of the empirical token frequencies from the discrete uniform distribution $1/m$.

> **NOTE:** Why is the Intuition Degree called GI?
> I gave this number an Italian name (Grado di Intuizione) and the acronym came from that name: GI.
 
Let $n_i$ be the occurrence count of the $i$-th candidate token ($i = 1, \dots, m$) in a grid of size $L^2$, and let $x_i = \frac{n_i}{L^2}$ denote its relative frequency. For a sensitivity exponent $\gamma > 0$:

$$GI = \left( \frac{1}{m} \sum_{i=1}^{m} \left\lvert x_i - \frac{1}{m} \right\rvert^\gamma \right)^{\frac{1}{\gamma}}$$

### Normalization in $[0, 1]$
The theoretical minimum $GI = 0$ occurs when all $m$ candidates appear with identical frequency $x_i = 1/m$ (maximum camouflage, though invalid as a grid since no unique mode exists).

Conversely, the theoretical maximum $GI_{\max}$ occurs when a single token saturates the entire grid ($x_1 = 1$, and $x_i = 0$ for all $i > 1$):

$$GI_{\max} = \left[ \frac{1}{m} \left( \left(1 - \frac{1}{m}\right)^\gamma + (m - 1)\left(\frac{1}{m}\right)^\gamma \right) \right]^{\frac{1}{\gamma}}$$

Dividing by $GI_{\max}$ yields the **Normalized Intuition Degree**:

$$\widetilde{GI} = \frac{GI}{GI_{\max}} \in [0, 1]$$

### Hyperparameters & Design Constraints
* **Exponent $\gamma$ (`gamma = 3`):** Acts as a peak penalty. Higher values of $\gamma$ disproportionately amplify large deviations $`\lvert x_i - 1/m \rvert`$, aggressively rejecting grids where the target token spikes above the background noise.
* **Threshold $`\widetilde{GI}_{\text{cap}}`$ (`GI_cap = 0.3`):** Sets the maximum allowed intuitiveness. Grids are generated via rejection sampling until both the unique-mode condition and $`\widetilde{GI} \leq \widetilde{GI}_{\text{cap}}`$ hold (bounded by `max_attempts = 100000` to prevent non-termination under overly restrictive parameters).
* **Minimum Grid Size ($L \ge 3$):** Cases $L = 1$ and $L = 2$ are excluded by design. For $L = 1$, a single cell forces $`\widetilde{GI} = 1.0`$; for $L = 2$ ($4$ cells), discrete frequency steps are too coarse to produce a unique mode without exceeding low $`\widetilde{GI}_{\text{cap}}`$ thresholds.

---

## 5. Quickstart

### Project Structure
* `engine.py` — Core `Engine` class implementing tokenization, derangement sampling, normalized $GI$ evaluation, and grid generation.
* `main.py` — Minimal demo script showing reproducible execution via `seed`.

### Example Usage

```python
from engine import Engine

participants = ["Marco", "Giulia", "Luca", "Sofia"]
engine = Engine(participants, L=4, seed=42)

grids = engine.run_pipeline()
engine.print_output(grids)
```

### Sample Output (`seed=42`)

```text
Marco
AG AG AS AS
AG AS AG AS
AS AS AS AL
AG AL AS AL

Giulia
AL AS AS AS
OM AS AL OM
OM OM AL AL
AL OM OM AS

Luca
AS AG AG OM
AS AS AG OM
AG AG OM AS
AS AG AG AG

Sofia
AG OM AG AL
AL AG AL AL
AL OM AL AL
AG AL OM OM
```

> **Decoding the modal tokens:** **Marco** $`\rightarrow`$ `AS` (Sofia, 7), **Giulia** $`\rightarrow`$ `OM` (Marco, 6), **Luca** $`\rightarrow`$ `AG` (Giulia, 7), **Sofia** $`\rightarrow`$ `AL` (Luca, 7).

---

## 6. Validation & Error Codes

| Code        | Exception      | Condition                                                                |
| :---------- | :------------- | :----------------------------------------------------------------------- |
| `[ERR 001]` | `ValueError`   | A participant's stripped name has fewer than 2 characters.               |
| `[ERR 002]` | `ValueError`   | Two names produce the same 2-character token.                            |
| `[ERR 003]` | `ValueError`   | Grid side length $L$ is smaller than `min_L` ($3$).                      |
| `[ERR 004]` | `ValueError`   | Number of participants is smaller than `min_prtcp` ($3$).                |
| `[ERR 005]` | `ValueError`   | Input list for derangement has fewer than 2 elements.                    |
| `[ERR 006]` | `ValueError`   | Grid length passed to `print_grid` is not a non-zero perfect square.     |
| `[ERR 007]` | `RuntimeError` | Rejection sampling exceeded `max_attempts` without finding a valid grid. |
