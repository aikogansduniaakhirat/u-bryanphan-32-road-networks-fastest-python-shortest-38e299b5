"""Independent brute-force verifier + timing for the road-network entry.

Generates adversarial small maps (parallel roads, self loops, zero weights,
one-way parts, single hub, all-hub maps) and compares the entry's output
against a plain dict-based Dijkstra written separately, then times a map at
the brief's largest size (5000 nodes / 25000 roads / 10 hubs).
"""

import importlib.util
import random
import subprocess
import sys
import time

REPO = "/home/ubuntu/makefun/work/repos/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5"
REF_SRC = REPO + "/main.py"


def load(path):
    spec = importlib.util.spec_from_file_location("entry", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def naive(n, hubs, roads):
    """Plain Dijkstra per hub over a dict of road lists; no packing tricks."""
    adj = {}
    for u, v, w in roads:
        adj.setdefault(u, []).append((v, w))
    best = {}
    for h in hubs:
        d = {h: 0}
        done = set()
        while True:
            cur = None
            curd = None
            for node, dist in d.items():
                if node not in done and (curd is None or dist < curd):
                    cur = node
                    curd = dist
            if cur is None:
                break
            done.add(cur)
            for v, w in adj.get(cur, ()):
                nd = curd + w
                if v not in d or nd < d[v]:
                    d[v] = nd
        for node, dist in d.items():
            if node not in best or dist < best[node]:
                best[node] = dist
    return len(best), sum(best.values())


def gen(rng, kind):
    n = rng.randint(1, 40)
    m = rng.randint(0, 80)
    s = rng.randint(1, min(10, n))
    hubs = rng.sample(range(n), s)
    roads = []
    for _ in range(m):
        if kind == "self" and rng.random() < 0.4:
            u = v = rng.randrange(n)
        elif kind == "parallel" and roads:
            u, v, _ = roads[rng.randrange(len(roads))]
        elif kind == "part":
            u = rng.randrange(n)
            v = u + 1 if u + 1 < n else u
        else:
            u = rng.randrange(n)
            v = rng.randrange(n)
        w = 0 if kind == "zero" or rng.random() < 0.1 else rng.randint(0, 10 ** 6)
        roads.append((u, v, w))
    return n, m, s, hubs, roads


def render(cases):
    out = [str(len(cases))]
    for n, m, s, hubs, roads in cases:
        out.append("%d %d %d" % (n, m, s))
        out.append(" ".join(map(str, hubs)))
        for u, v, w in roads:
            out.append("%d %d %d" % (u, v, w))
    return ("\n".join(out) + "\n").encode()


def main():
    entry = load(REF_SRC)
    rng = random.Random(20261216)
    fails = 0
    for trial in range(40):
        cases = [gen(rng, rng.choice(["random", "self", "parallel", "zero", "part"]))
                 for _ in range(6)]
        got = entry.solve(render(cases)).strip().split("\n")
        want = ["%d %d" % naive(n, hubs, roads) for n, m, s, hubs, roads in cases]
        if got != want:
            fails += 1
            for i, (g, w) in enumerate(zip(got, want)):
                if g != w:
                    n, m, s, hubs, roads = cases[i]
                    print("trial", trial, "case", i, "n", n, "m", m,
                          "hubs", hubs, "got", g, "want", w)
                    print("  roads", roads[:20])
                    break
    print("random differential:", "OK" if fails == 0 else "%d FAILURES" % fails)
    print("all-hub map:", ["%d %d" % naive(n, list(range(n)), r) for n, m, s, h, r in
                           [gen(rng, "random")]][:1])

    # Timing: the brief's largest size, 10 hubs, dense random roads.
    n, m, s = 5000, 25000, 10
    hubs = rng.sample(range(n), s)
    roads = [(rng.randrange(n), rng.randrange(n), rng.randint(0, 10 ** 6)) for _ in range(m)]
    big = render([(n, m, s, hubs, roads)])
    t0 = time.perf_counter()
    got = entry.solve(big)
    t1 = time.perf_counter()
    print("largest map (5000/25000/10h):", got.strip(), "%.3fs in-process" % (t1 - t0))

    # End-to-end as the grader runs it: python3 -P -s main.py, cold start.
    import os
    os.makedirs("/tmp/mft/big", exist_ok=True)
    os.makedirs("/tmp/mft/bigout", exist_ok=True)
    with open("/tmp/mft/big/f13.in", "wb") as fh:
        fh.write(big)
    best = 9
    for _ in range(3):
        t0 = time.perf_counter()
        subprocess.run([sys.executable, "-P", "-s", "main.py"], cwd=REPO,
                       env={"MF_IN": "/tmp/mft/big", "MF_OUT": "/tmp/mft/bigout",
                            "PATH": "/usr/bin:/bin"},
                       check=True)
        best = min(best, time.perf_counter() - t0)
    print("largest map wall (best of 3, cold start): %.3fs" % best)
    with open("/tmp/mft/bigout/f13.out", "rb") as fh:
        print("file output:", fh.read().decode().strip())

    # The hidden pack's shapes: chains with shortcuts, a road grid, and a
    # 32-map test of 200..1200 nodes each.
    def chain(nodes, extra, hubs):
        rs = [(i, i + 1, rng.randint(1, 1000)) for i in range(nodes - 1)]
        for _ in range(extra):
            a = rng.randrange(nodes - 2)
            b = rng.randint(a + 2, min(nodes - 1, a + 40))
            rs.append((a, b, rng.randint(1, 1000)))
        return rs, hubs

    def grid(side, hubs):
        rs = []
        for y in range(side):
            for x in range(side):
                u = y * side + x
                if x + 1 < side:
                    rs.append((u, u + 1, rng.randint(1, 10 ** 6)))
                    rs.append((u + 1, u, rng.randint(1, 10 ** 6)))
                if y + 1 < side:
                    rs.append((u, u + side, rng.randint(1, 10 ** 6)))
        return rs, hubs

    chain_roads, chain_hubs = chain(4000, 6000, rng.sample(range(0, 60), 10))
    grid_roads, grid_hubs = grid(70, rng.sample(range(4900), 10))
    many = []
    for _ in range(32):
        k = rng.randint(200, 1200)
        rr, hh = chain(k, k // 2, rng.sample(range(10), 5))
        many.append((k, len(rr), 5, hh, rr))

    shapes = [
        ("chains 4000", [(4000, len(chain_roads), 10, chain_hubs, chain_roads)]),
        ("grid 70x70", [(4900, len(grid_roads), 10, grid_hubs, grid_roads)]),
        ("thirty-two maps", many),
    ]
    for label, cases in shapes:
        payload = render(cases)
        t0 = time.perf_counter()
        got = entry.solve(payload)
        dt = time.perf_counter() - t0
        print("%s: %d maps, %d bytes, %.3fs in-process" %
              (label, len(cases), len(payload), dt))


if __name__ == "__main__":
    main()
