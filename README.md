# Exact Set Cover Benchmark (Python)

[![make.fun competition](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)](https://make.fun/c/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![rank](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/mihawnk-nft/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/rank.svg)](https://make.fun/c/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![reward](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/mihawnk-nft/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/reward.svg)](https://make.fun/c/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)

Entry for the make.fun **Exact Set Cover Benchmark (Python)** bounty
([bounty page](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)): for each
instance in a batch, print the exact minimum number of subsets covering the
universe `{0..U-1}` (U ≤ 40, M ≤ 64), or `-1` when some element is in no
subset. Least CPU time among exact entries wins. Pure Python standard library,
single file `main.py`.

## How it works

- Elements are renumbered by increasing frequency, so the lowest set bit of
  the uncovered mask is a rarest uncovered element; the search branches on
  the subsets covering it.
- Duplicate and dominated subsets are dropped (a dominated subset can always
  be swapped for its dominator), then elements are renumbered again by their
  frequency among the surviving subsets.
- A dual-feasible weighting of the elements — every subset's weights sum to
  at most 1 — is built by coordinate ascent from the uniform weighting and
  improved by shrink-and-reascend rounds in fixed permuted orders. The total
  weight is a lower bound on any cover, and the weight still uncovered bounds
  every search node.
- Iterative-deepening DFS starts at that lower bound and prunes by uncovered
  weight, by the sum of the largest remaining subset sizes, and by a memo of
  failed uncovered masks. Depths 1 and 2 are specialised.

## Running

The grader mounts one input file and expects one output file:

```bash
MAKEFUN_INPUT_DIR=/input MAKEFUN_OUTPUT_DIR=/output python3 -P -s main.py
```

It reads the single `<id>.in` file in the input directory and writes
`<id>.out` with one answer per line, in instance order.
