"""Fastest shortest paths from dispatch hubs over many road networks.

One multi-source Dijkstra per map.  The roads are bucketed by source node
into flat CSR arrays (degree count, prefix start offsets, scatter), and each
heap entry is a single integer ``distance << 13 | node`` so that the heap
compares plain ints instead of tuples.  Nodes are settled one at a time; the
reachable count and the distance sum are accumulated while settling, so no
second sweep over the distance array is needed.

The whole test file is read at once and split with C-level strides over the
token list.  Reads ``/input/<id>.in`` and writes ``/output/<id>.out``;
``MF_IN`` / ``MF_OUT`` override those directories for local runs.
"""

import os
from heapq import heapify, heappop, heappush
from itertools import accumulate

SHIFT = 13                  # node ids are below 5000, so 13 bits suffice
MASK = (1 << SHIFT) - 1
INF = 1 << 62               # larger than any shortest path for these bounds

INDIR = os.environ.get("MF_IN", "/input")
OUTDIR = os.environ.get("MF_OUT", "/output")


def solve(buf):
    """Answer every map in ``buf``; return the output text."""
    nums = list(map(int, buf.split()))   # one C-level pass over the tokens
    pos = 0
    maps = nums[pos]
    pos += 1
    lines = []

    for _ in range(maps):
        n = nums[pos]
        m = nums[pos + 1]
        s = nums[pos + 2]
        pos += 3
        hubs = nums[pos:pos + s]
        pos += s
        seg = nums[pos:pos + 3 * m]
        pos += 3 * m

        if m == 0:
            # No roads at all: only the (distinct) hubs are reachable, at 0.
            lines.append("%d 0" % s)
            continue

        dist = [INF] * n
        for h in hubs:
            dist[h] = 0

        # ---- CSR: count out-degrees, prefix-sum them, scatter the roads ----
        src = seg[0::3]
        deg = [0] * n
        for u in src:
            deg[u] += 1
        start = list(accumulate(deg, initial=0))
        cursor = start[:-1]              # copy of the write offsets
        to = [0] * m
        wt = [0] * m
        for i in range(m):
            u = src[i]
            j = cursor[u]
            cursor[u] = j + 1
            to[j] = seg[3 * i + 1]
            wt[j] = seg[3 * i + 2]

        # ---- multi-source Dijkstra, packed-int heap ------------------------
        heap = sorted(hubs)              # all at distance 0; already a heap
        left = n
        reached = 0
        total = 0
        push = heappush
        pop = heappop
        while heap:
            entry = pop(heap)
            u = entry & MASK
            d = entry >> SHIFT
            if d > dist[u]:
                continue                 # stale, longer path found earlier
            reached += 1
            total += d
            left -= 1
            if not left:
                break                    # every node settled
            for i in range(start[u], start[u + 1]):
                v = to[i]
                nd = d + wt[i]
                if nd < dist[v]:
                    dist[v] = nd
                    push(heap, (nd << SHIFT) | v)

        lines.append("%d %d" % (reached, total))

    return "\n".join(lines) + "\n"


def main():
    files = sorted(f for f in os.listdir(INDIR) if f.endswith(".in"))
    for name in files:
        with open(os.path.join(INDIR, name), "rb") as fh:
            buf = fh.read()
        text = solve(buf)
        with open(os.path.join(OUTDIR, name[:-3] + ".out"), "wb") as fh:
            fh.write(text.encode("utf-8"))


if __name__ == "__main__":
    main()
