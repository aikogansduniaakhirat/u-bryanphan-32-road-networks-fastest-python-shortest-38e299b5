"""Multi-source Dijkstra for the "road networks" shortest-path task.

For every map we are given N nodes, M directed roads (u v w) and S dispatch
hubs.  A hub is at distance zero, so one multi-source Dijkstra answers the
whole map: the number of reachable nodes and the sum of their shortest
distances from the hub set.

Storage is flat.  The roads are regrouped into CSR form with three plain
lists -- ``start`` (prefix offsets of length N+1), ``to`` and ``wt`` -- so the
neighbour scan is a tight ``range`` over contiguous memory instead of a dict
or list-of-lists lookup.

Heap entries are packed into a single int, ``distance << 13 | node``: node ids
stay below 5000 so 13 low bits are enough, and comparing ints is much cheaper
than comparing (distance, node) tuples.  Stale entries are detected by
comparing the popped distance against the distance table, and the answer is
accumulated at settle time, which removes the need for a second sweep.

Input files live in $MF_IN (default /input), output goes to $MF_OUT
(default /output) as <id>.out.
"""

import os
from heapq import heappop, heappush
from itertools import accumulate

SHIFT = 13                    # 13 bits hold any node id < 8192
MASK = (1 << SHIFT) - 1
INF = 1 << 62                 # sentinel: bigger than any finite path here


def solve(data):
    """Answer every map in the raw input bytes; return the output text.

    The parsing, the CSR build and the Dijkstra loop all live in this one
    function on purpose: every array becomes a local (LOAD_FAST) and the hot
    helpers are bound to short locals before the map loop starts.
    """
    nums = list(map(int, data.split()))
    at = 0
    maps = nums[at]
    at += 1

    push = heappush
    pop = heappop
    shift = SHIFT
    mask = MASK
    inf = INF
    lines = []

    for _ in range(maps):
        n = nums[at]
        m = nums[at + 1]
        s = nums[at + 2]
        at += 3
        hubs = sorted(set(nums[at:at + s]))
        at += s
        seg = nums[at:at + 3 * m]
        at += 3 * m

        if m == 0:
            # Nothing to walk: only the hub nodes themselves are reachable.
            lines.append("%d 0" % len(hubs))
            continue

        # ---- CSR: out-degree count, prefix offsets, scatter the roads -----
        deg = [0] * n
        for u in seg[0::3]:
            deg[u] += 1
        start = list(accumulate(deg, initial=0))
        cursor = start[:-1]       # next free slot per source node
        to = [0] * m
        wt = [0] * m
        base = 0
        for _road in range(m):
            u = seg[base]
            k = cursor[u]
            cursor[u] = k + 1
            to[k] = seg[base + 1]
            wt[k] = seg[base + 2]
            base += 3

        # ---- multi-source Dijkstra, packed-int heap ----------------------
        dist = [inf] * n
        for h in hubs:
            dist[h] = 0
        heap = hubs[:]            # all at distance 0 -> already a valid heap

        reached = 0
        total = 0
        left = n
        while heap:
            entry = pop(heap)
            u = entry & mask
            d = entry >> shift
            if d > dist[u]:
                continue          # stale entry, a shorter path already won

            reached += 1          # settle-and-accumulate in this same loop
            total += d
            left -= 1
            if not left:
                break             # nothing left to settle

            end = start[u + 1]
            for k in range(start[u], end):
                v = to[k]
                nd = d + wt[k]
                if nd < dist[v]:
                    dist[v] = nd
                    push(heap, (nd << shift) | v)

        lines.append("%d %d" % (reached, total))

    return "\n".join(lines) + "\n"


def main():
    indir = os.environ.get("MF_IN", "/input")
    outdir = os.environ.get("MF_OUT", "/output")
    for name in sorted(f for f in os.listdir(indir) if f.endswith(".in")):
        with open(os.path.join(indir, name), "rb") as fh:
            data = fh.read()
        text = solve(data).encode("utf-8")
        with open(os.path.join(outdir, name[:-3] + ".out"), "wb") as fh:
            fh.write(text)


if __name__ == "__main__":
    main()
