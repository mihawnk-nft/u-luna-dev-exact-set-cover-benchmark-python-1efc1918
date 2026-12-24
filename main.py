"""Exact minimum set cover, fastest-first entry.

Method, per instance:
  * elements are renumbered by increasing frequency, so the lowest set bit
    of the uncovered mask is a rarest uncovered element (branch on it);
  * duplicate and dominated subsets are dropped (a dominated subset can
    always be swapped for its dominator), then elements are renumbered
    again by their frequency among the surviving subsets;
  * a dual-feasible weighting of the elements (every subset's weights sum
    to at most 1) is built by coordinate ascent from the uniform weighting,
    then improved by repeated shrink-and-reascend rounds in fixed permuted
    orders.  The weight sum is a lower bound on any cover, and the weight
    still uncovered bounds every search node;
  * iterative-deepening DFS from that lower bound: branch on the subsets
    covering the rarest uncovered element, prune by the uncovered weight,
    by the sum of the largest remaining subset sizes, and by a memo of
    failed uncovered masks.  Depths 1 and 2 are specialised.

Reads the single file in MAKEFUN_INPUT_DIR (default /input) and writes the
answers to the matching .out file in MAKEFUN_OUTPUT_DIR (default /output).
Pure standard library.
"""

import os

# Fixed element orders for the shrink-and-reascend rounds (deterministic).
PERMS = (
    (7, 25, 31, 33, 17, 1, 20, 10, 0, 35, 27, 37, 6, 2, 39, 23, 22, 9, 24, 16, 29, 30, 38, 4, 13, 5, 26, 32, 15, 18, 21, 8, 28, 34, 11, 36, 12, 3, 14, 19),
    (24, 4, 13, 7, 12, 5, 27, 2, 11, 30, 16, 20, 21, 18, 22, 10, 15, 26, 37, 28, 32, 34, 8, 36, 23, 31, 3, 6, 25, 19, 0, 35, 38, 9, 39, 33, 29, 1, 14, 17),
    (17, 20, 8, 1, 18, 33, 4, 23, 12, 6, 9, 10, 3, 2, 5, 24, 22, 39, 15, 32, 0, 30, 26, 21, 37, 36, 11, 35, 13, 38, 25, 19, 34, 27, 28, 7, 31, 29, 14, 16),
    (20, 36, 24, 13, 7, 29, 18, 30, 27, 14, 16, 22, 26, 25, 15, 10, 28, 5, 4, 2, 12, 6, 38, 39, 3, 11, 23, 34, 31, 21, 33, 32, 1, 8, 9, 0, 35, 17, 37, 19),
    (39, 22, 5, 12, 6, 31, 15, 1, 26, 9, 0, 2, 11, 35, 34, 17, 14, 38, 27, 21, 3, 30, 25, 10, 4, 24, 33, 36, 28, 8, 7, 23, 20, 37, 18, 13, 32, 19, 29, 16),
    (38, 16, 37, 5, 24, 7, 4, 39, 17, 28, 33, 30, 36, 2, 10, 20, 35, 22, 27, 12, 11, 25, 3, 19, 18, 32, 14, 31, 15, 29, 0, 1, 8, 6, 34, 13, 23, 9, 26, 21),
    (7, 9, 13, 16, 18, 8, 30, 38, 4, 22, 36, 10, 32, 15, 1, 29, 2, 5, 33, 35, 14, 20, 6, 24, 0, 31, 37, 39, 34, 28, 26, 27, 12, 17, 19, 11, 21, 25, 23, 3),
    (33, 24, 1, 27, 13, 25, 12, 6, 2, 28, 39, 11, 22, 34, 29, 23, 20, 30, 26, 19, 5, 4, 18, 37, 32, 8, 17, 31, 21, 16, 14, 7, 0, 36, 3, 9, 35, 38, 10, 15),
    (32, 3, 31, 7, 1, 38, 21, 15, 24, 16, 12, 28, 6, 36, 19, 23, 5, 26, 39, 35, 34, 29, 17, 14, 27, 37, 13, 9, 25, 18, 11, 10, 33, 30, 2, 8, 0, 20, 22, 4),
    (35, 13, 30, 9, 7, 32, 19, 14, 25, 38, 26, 20, 1, 18, 34, 11, 29, 36, 10, 5, 33, 12, 23, 28, 24, 3, 31, 17, 6, 21, 37, 39, 27, 0, 15, 16, 22, 2, 4, 8),
    (17, 34, 11, 3, 6, 14, 4, 12, 21, 2, 36, 30, 29, 22, 27, 15, 35, 10, 39, 32, 0, 33, 16, 1, 19, 7, 26, 24, 37, 5, 25, 38, 18, 23, 20, 9, 13, 8, 28, 31),
    (21, 29, 12, 19, 37, 1, 9, 23, 32, 4, 6, 13, 28, 7, 30, 39, 5, 0, 22, 2, 33, 36, 8, 15, 35, 11, 27, 24, 16, 26, 31, 14, 34, 38, 20, 18, 25, 17, 3, 10),
)

ANSWERS = tuple(str(i).encode() for i in range(-1, 65))


def solve_instance(U, subs):
    freq = [0] * U
    for s in subs:
        for e in s:
            freq[e] += 1
    if 0 in freq:
        return -1
    order = sorted(range(U), key=freq.__getitem__)
    bit = [0] * U
    for r, e in enumerate(order):
        bit[e] = 1 << r
    masks = [sum(map(bit.__getitem__, s)) for s in subs if s]
    masks = sorted(set(masks), key=int.bit_count, reverse=True)
    full = (1 << U) - 1
    # Element -> subset ids, subset element lists, sizes (old ranks).
    es = [[] for _ in range(U)]
    sub_elems = []
    sizes = []
    for i, m in enumerate(masks):
        els = []
        mm = m
        while mm:
            lsb = mm & -mm
            e = lsb.bit_length() - 1
            els.append(e)
            es[e].append(i)
            mm ^= lsb
        sub_elems.append(els)
        sizes.append(len(els))
    # Drop dominated subsets: a dominator of m must contain m's rarest
    # element, so only those candidates need checking.
    keep = [True] * len(masks)
    for i, m in enumerate(masks):
        e = (m & -m).bit_length() - 1
        si = sizes[i]
        for j in es[e]:
            if j != i and sizes[j] >= si and m | masks[j] == masks[j]:
                keep[i] = False
                break
    if not all(keep):
        new_id = [-1] * len(masks)
        kept_idx = []
        for i, k in enumerate(keep):
            if k:
                new_id[i] = len(kept_idx)
                kept_idx.append(i)
        masks = [masks[i] for i in kept_idx]
        sub_elems = [sub_elems[i] for i in kept_idx]
        sizes = [sizes[i] for i in kept_idx]
        es = [[new_id[j] for j in es[e] if new_id[j] >= 0] for e in range(U)]
    # Renumber elements by frequency among surviving subsets.
    order2 = sorted(range(U), key=lambda e: len(es[e]))
    bit2 = [0] * U
    rank2 = [0] * U
    for r, e in enumerate(order2):
        bit2[e] = 1 << r
        rank2[e] = r
    masks = [sum(map(bit2.__getitem__, els)) for els in sub_elems]
    sub_elems = [[rank2[e] for e in els] for els in sub_elems]
    es_new = [None] * 40
    for e in range(U):
        es_new[rank2[e]] = es[e]
    es = es_new
    prefix = [0]
    for s in sizes:
        prefix.append(prefix[-1] + s)
    lb = 0
    while prefix[lb] < U:
        lb += 1
    if lb == 1:
        return 1
    # Dual-feasible element weights by coordinate ascent + shrink rounds.
    maxsize = sizes[0]
    w = [1.0 / maxsize] * U + [0.0] * (40 - U)
    slack = [1.0 - s / maxsize for s in sizes]

    def ascend(w, slack, order_e):
        sget = slack.__getitem__
        for e in order_e:
            cand = es[e]
            if not cand:
                continue
            d = min(map(sget, cand))
            if d > 1e-12:
                w[e] += d
                for i in cand:
                    slack[i] -= d
        return w, slack

    w, slack = ascend(w, slack, range(U))
    wsum = sum(w)
    for it in range(10):
        w2 = [x * 0.85 for x in w]
        slack2 = [0.15 + 0.85 * s for s in slack]
        w2, slack2 = ascend(w2, slack2, PERMS[it])
        s2 = sum(w2)
        if s2 > wsum:
            w, slack, wsum = w2, slack2, s2
    dual_lb = int(wsum)
    if wsum - dual_lb > 1e-9:
        dual_lb += 1
    if dual_lb > lb:
        lb = dual_lb
    es_masks = [tuple(masks[i] for i in es[e]) for e in range(U)]
    memo = {}
    wcache = {}

    def dfs(unc, r, ws, prefix=prefix, es_masks=es_masks, memo=memo,
            w=w, wcache=wcache):
        if unc.bit_count() > prefix[r]:
            return False
        if memo.get(unc, -1) >= r:
            return False
        cands = es_masks[(unc & -unc).bit_length() - 1]
        if r == 1:
            for c in cands:
                if c & unc == unc:
                    return True
            return False
        if r == 2:
            for c in cands:
                g = unc & c
                cw = wcache.get(g)
                if cw is None:
                    cw = 0.0
                    mm = g
                    while mm:
                        lsb = mm & -mm
                        cw += w[lsb.bit_length() - 1]
                        mm ^= lsb
                    wcache[g] = cw
                if ws - cw > 1 + 1e-7:
                    continue
                new = unc ^ g
                if not new:
                    return True
                for c2 in es_masks[(new & -new).bit_length() - 1]:
                    if c2 & new == new:
                        return True
            memo[unc] = r
            return False
        for c in cands:
            g = unc & c
            cw = wcache.get(g)
            if cw is None:
                cw = 0.0
                mm = g
                while mm:
                    lsb = mm & -mm
                    cw += w[lsb.bit_length() - 1]
                    mm ^= lsb
                wcache[g] = cw
            nws = ws - cw
            if nws > r - 1 + 1e-7:
                continue
            new = unc ^ g
            if not new:
                return True
            if dfs(new, r - 1, nws):
                return True
        if memo.get(unc, -1) < r:
            memo[unc] = r
        return False

    k = lb
    while not dfs(full, k, wsum):
        k += 1
    return k


def main():
    indir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(indir)[0]
    with open(os.path.join(indir, name), "rb") as f:
        ints = list(map(int, f.read().split()))
    answers = []
    p = 1
    for _ in range(ints[0]):
        U, M = ints[p], ints[p + 1]
        p += 2
        subs = []
        for _ in range(M):
            kk = ints[p]
            subs.append(ints[p + 1:p + 1 + kk])
            p += 1 + kk
        answers.append(ANSWERS[solve_instance(U, subs) + 1])
    out_name = name[:-2] + "out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(outdir, out_name), "wb") as f:
        f.write(b"\n".join(answers) + b"\n")


if __name__ == "__main__":
    main()
