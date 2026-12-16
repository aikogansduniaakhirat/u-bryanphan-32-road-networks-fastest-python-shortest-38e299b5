"""Shortest paths across many weighted directed road networks.

One multi-source Dijkstra per map, over flat CSR arrays, with heap entries
packed into a single integer (distance << 13 | node) so the heap compares
ints instead of tuples.  Input is read whole; the tokens are sliced with
C-level strides rather than parsed in a Python loop.

Reads /input/<id>.in, writes /output/<id>.out.
"""

import os
import sys
from heapq import heapify, heappop, heappush
from itertools import accumulate

SHIFT = 13          # node ids are < 5000 < 8192
MASK = 8191
INF = 1 << 62

INDIR = os.environ.get("MF_IN", "/input")
OUTDIR = os.environ.get("MF_OUT", "/output")


def solve(buf):
    ints = list(map(int, buf.split()))
    p = 0
    t = ints[p]
    p += 1
    lines = []

    for _ in range(t):
        n = ints[p]
        m = ints[p + 1]
        s = ints[p + 2]
        p += 3
        hubs = ints[p:p + s]
        p += s

        seg = ints[p:p + 3 * m]
        p += 3 * m
        src = seg[0::3]
        dst = seg[1::3]
        wgt = seg[2::3]

        dist = [INF] * n
        if m:
            # CSR: bucket the roads by their source node.
            deg = [0] * n
            for u in src:
                deg[u] += 1
            start = list(accumulate(deg, initial=0))
            pos = start[:]
            to = [0] * m
            wt = [0] * m
            for u, v, w in zip(src, dst, wgt):
                j = pos[u]
                pos[u] = j + 1
                to[j] = v
                wt[j] = w

            heap = []
            for h in hubs:
                dist[h] = 0
            # All hubs start at distance 0, so their ids sorted ascending are
            # already a valid min-heap; skip a push apiece.
            heap = sorted(hubs)
            heapify(heap)

            push = heappush
            pop = heappop
            while heap:
                e = pop(heap)
                u = e & MASK
                d = e >> SHIFT
                if d > dist[u]:
                    continue          # an older, longer path to u
                for i in range(start[u], start[u + 1]):
                    v = to[i]
                    nd = d + wt[i]
                    if nd < dist[v]:
                        dist[v] = nd
                        push(heap, (nd << SHIFT) | v)
        else:
            for h in hubs:
                dist[h] = 0

        if INF in dist:
            cnt = 0
            tot = 0
            for x in dist:
                if x != INF:
                    cnt += 1
                    tot += x
        else:
            cnt = n
            tot = sum(dist)
        lines.append("%d %d" % (cnt, tot))

    return "\n".join(lines) + "\n"


def main():
    names = sorted(f for f in os.listdir(INDIR) if f.endswith(".in"))
    for name in names:                    # a test holds exactly one .in file
        with open(os.path.join(INDIR, name), "rb") as fh:
            buf = fh.read()
        out = solve(buf)
        with open(os.path.join(OUTDIR, name[:-3] + ".out"), "wb") as fh:
            fh.write(out.encode("utf-8"))


if __name__ == "__main__":
    main()
