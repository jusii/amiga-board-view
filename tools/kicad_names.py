"""The designer's own part names, pin numbers and signal names for a Sprint-Layout board, from the KiCad version he made
of the same board (board.yaml, `names`).

The Gerbers still decide what is connected (sprint_board.py). The KiCad board only names what is there: each of its pads
is found on the layout's pad at the same place, and a signal takes its name only where the copper joins the same pads.
Anything else stops the build: a pad of ours that is not on the KiCad board, one part spread over two, or copper that
joins two of the designer's signals. Where he joins pads that the copper leaves apart, the copper stands and the smaller
pieces keep a generated name.
"""
import collections, math, re

NEAR = 0.03   # mm: the same pad in both files

class NamesError(Exception): pass

def plain(ref):
    """KiCad takes no reference ending in a letter, so the designer added a 0 that means nothing: R455A0 is
    R455A, U102SMD0 is U102SMD."""
    return re.sub(r'(?<=\d)([A-Z]+)0$', r'\1', ref)

def match(kicad, pads):
    """kicad: a converted KiCad board. pads: [(x, y, layer, component id or None, (w, h))] in mm, y down, in file order.
    Returns ({pad index: (ref, pin, net name or None)}, {ref: value}, [refs of the KiCad board that are not on this one])."""
    K = [(plain(p[0]), p[1], a[0], a[1] / 100, a[2] / 100, a[7], a[3] / 100, a[4] / 100, kicad['nets'][a[8]] if a[8] >= 0 else None)
         for p in kicad['parts'] for a in p[3]]
    votes = collections.Counter(); own = [p for p in pads if p[3]]
    for x, y, *_ in own[::max(1, len(own) // 300)]:
        for k in K: votes[round(k[3] - x, 1), round(k[4] - y, 1)] += 1
    if not votes: raise NamesError('no pads to line up')
    (dx, dy), _ = votes.most_common(1)[0]
    grid = collections.defaultdict(list)
    for i, p in enumerate(pads): grid[int(p[0] // 1), int(p[1] // 1)].append(i)
    # the vote is to 0.1 mm: take the middle of the pads it brings together
    def near(k, dx, dy, r):
        x, y = k[3] - dx, k[4] - dy; out = []
        for gx in (-1, 0, 1):
            for gy in (-1, 0, 1):
                for i in grid.get((int(x // 1) + gx, int(y // 1) + gy), ()):
                    d = math.hypot(pads[i][0] - x, pads[i][1] - y)
                    if d <= r and pads[i][2] == k[5]:   # of two pads at one place, a part's own, then the one of the same size
                        w, h = pads[i][4]
                        out.append((pads[i][3] is None, round(abs(w * h - k[6] * k[7]), 2), d, i))
        return [i for *_, i in sorted(out)]
    hits = [(k[3] - pads[i[0]][0], k[4] - pads[i[0]][1]) for k in K for i in [near(k, dx, dy, 0.1)] if i]
    if not hits: raise NamesError('the KiCad board does not line up with the layout')
    dx, dy = (sorted(h[j] for h in hits)[len(hits) // 2] for j in (0, 1))
    found, got, lost = {}, collections.defaultdict(list), collections.defaultdict(list)
    for k in K:
        i = next((i for i in near(k, dx, dy, NEAR) if i not in found), None)
        if i is None: lost[k[0]].append(k[2]); continue
        found[i] = (k[0], k[2], k[8]); got[k[0]].append(i)
    left = [i for i, p in enumerate(pads) if p[3] and i not in found]
    if left: raise NamesError(f'{len(left)} pads of parts are not on the KiCad board, the first at ({pads[left[0]][0]:.2f}, {pads[left[0]][1]:.2f})')
    half = [r for r in lost if r in got]
    if half: raise NamesError(f'{", ".join(sorted(half)[:5])}: only some of the pads are on this board')
    parts, comps = collections.defaultdict(set), collections.defaultdict(set)
    for i, (r, _, _) in found.items():
        if pads[i][3]: parts[pads[i][3]].add(r); comps[r].add(pads[i][3])
    bad = [sorted(v) for v in parts.values() if len(v) > 1] + [[r] for r, v in comps.items() if len(v) > 1]
    if bad: raise NamesError(f'the two files divide the pads of {", ".join(bad[0])} differently')
    return found, {plain(p[0]): '' if p[1] == '~' else p[1] for p in kicad['parts']}, sorted(lost)

def net_names(pins):
    """pins: {net index: [(ref, pin, the designer's net name or None)]}. Returns ({net index: name}, [(name, [pins apart])])."""
    where, names, gaps = collections.defaultdict(list), {}, []
    for n, ps in pins.items():
        ks = {k for _, _, k in ps}
        if len(ks) > 1: raise NamesError(f'the copper joins {", ".join(sorted(str(k) for k in ks)[:3])}, which the KiCad board keeps apart')
        k = ks.pop()
        if k is not None: where[k].append((len(ps), n))
        names[n] = f'Net-({ps[0][0]}-Pad{ps[0][1]})'
    for k, ns in where.items():
        ns.sort(key=lambda x: (-x[0], x[1]))
        main = len(ns) == 1 or ns[0][0] > ns[1][0]
        if main: names[ns[0][1]] = k
        if len(ns) > 1: gaps.append((k, [f'{r}.{p}' for _, n in ns[1 if main else 0:] for r, p, _ in pins[n]]))
    return names, gaps

# ---- an older revision of the same board, named from a later one that `match` has named

LOOSE = re.compile(r'(R|FB|L)\d|E\d+R')   # two pads, either way round: which is pin 1 tells nobody anything

def _moved(a, b):
    """Whether pads a are pads b moved and turned as one, in file order (never mirrored), each of the same size."""
    if len(a) != len(b) or any(p[2] != q[2] or max(abs(u - v) for u, v in zip(sorted(p[4]), sorted(q[4]))) > NEAR for p, q in zip(a, b)): return False
    n = len(a); ax, ay, bx, by = (sum(p[j] for p in s) / n for s in (a, b) for j in (0, 1))
    u, v = [(p[0] - ax, p[1] - ay) for p in a], [(p[0] - bx, p[1] - by) for p in b]
    t = math.atan2(sum(p[0] * q[1] - p[1] * q[0] for p, q in zip(u, v)), sum(p[0] * q[0] + p[1] * q[1] for p, q in zip(u, v)))
    c, s = math.cos(t), math.sin(t)
    return all(math.hypot(p[0] * c - p[1] * s - q[0], p[0] * s + p[1] * c - q[1]) <= NEAR for p, q in zip(u, v))

def match_older(later, pads, refs):
    """later: the named board in the boards.json format, its pads in file order. pads: as for `match`. refs: {component id: reference}.
    A part is the later board's part when all its pads lie on all of that part's pads, or when it has the same reference and
    is that part moved or turned whole. Loose pads that make up a whole part are that part. Any other part keeps its own
    reference, and its pads are ?1, ?2 ...: where they are is known, their pin numbers are not.
    A reference that stands once in this board's own file is printed on it and stays, also where the later board has another
    part in that place; the later name is for parts with no name, half a name (CN) or one the file repeats.
    Returns ({pad index: (ref, pin, (ref, pad number in the later board's list) or None)}, {ref: value})."""
    value = {p[0]: p[1] for p in later['parts']}
    P = {p[0]: [(a[1] / 100, a[2] / 100, a[7], a[0], (a[3] / 100, a[4] / 100)) for a in p[3]] for p in later['parts']}
    grid = collections.defaultdict(list)
    for r, ps in P.items():
        for j, a in enumerate(ps): grid[int(a[0] // 1), int(a[1] // 1)].append((r, j, a))
    def on(i):
        x, y, layer = pads[i][:3]
        return [(r, j) for gx in (-1, 0, 1) for gy in (-1, 0, 1) for r, j, a in grid.get((int(x // 1) + gx, int(y // 1) + gy), ())
                if a[2] == layer and math.hypot(a[0] - x, a[1] - y) <= NEAR]
    comps, loose = collections.defaultdict(list), collections.defaultdict(dict)
    for i, p in enumerate(pads):
        if p[3]: comps[p[3]].append(i)
        else:
            for r, j in on(i): loose[r].setdefault(j, i)
    base = {c: re.sub(r' \(\d+\)$', '', r) for c, r in refs.items()}; times = collections.Counter(base[c] for c in comps)
    keep = {c: r for c, r in base.items() if c in comps and re.search(r'\d', r) and not r.startswith('(') and times[r] == 1}
    kind = lambda r: (re.match(r'[A-Z]*', r).group(), r[-1] if r[0] == 'E' else '')
    found, taken, values, names = {}, {}, {}, set(keep.values())
    def take(c, r, idx, js):
        own = keep.get(c); taken[r] = c
        if own == r or (own is None and r not in names):   # the later board's part
            names.add(r); values[r] = value[r]
            for i, j in zip(idx, js): found[i] = (r, P[r][j][3], (r, j))
            return
        r2 = own or refs[c]; names.add(r2); same = len(idx) > 2 or kind(r2) == kind(r)   # its pads, under its own name
        for n, (i, j) in enumerate(zip(idx, js), 1): found[i] = (r2, P[r][j][3] if same else ('' if LOOSE.match(r2) else '?') + str(n), None)
    for c, idx in comps.items():   # in its place (a part may have pads the file gives to no part: U34's second row)
        hits = [dict(on(i)) for i in idx]
        rs = set(hits[0]).intersection(*hits[1:])
        rs = [r for r in rs if r not in taken and len({h[r] for h in hits}) == len(idx)]
        for r in rs:
            rest = [j for j in range(len(P[r])) if j not in {h[r] for h in hits}]
            if all(j in loose[r] for j in rest): take(c, r, idx + [loose[r][j] for j in rest], [h[r] for h in hits] + rest); break
    for c, idx in comps.items():
        r = refs[c]
        if c not in taken.values() and r in P and r not in taken and _moved([pads[i] for i in idx], [(*a[:3], None, a[4]) for a in P[r]]): take(c, r, idx, range(len(idx)))
    for r, at in loose.items():
        if r not in taken and r not in names and len(at) == len(P[r]) and not any(i in found for i in at.values()): take(None, r, [at[j] for j in sorted(at)], sorted(at))
    for c, idx in comps.items():
        if c in taken.values(): continue
        r = refs[c]
        if c not in keep:
            while r in names: r += ' (old)'
        names.add(r); q = '' if len(idx) == 2 and LOOSE.match(r) else '?'
        for n, i in enumerate(idx, 1): found[i] = (r, f'{q}{n}', None)
    return found, values

def net_names_older(later, pins):
    """pins: {net index: [(ref, pin, key)]}, key as `match_older` gives it. A signal takes the later board's name when, of
    the parts both boards have, it holds over three quarters of that signal's pads and they are most of its own: a signal
    that an extra part cuts in two halves names neither. Every other keeps a generated name. Returns ({net index: name}, [what differs, in words])."""
    N = [n for n in later['nets']]; net = {(p[0], j): a[8] for p in later['parts'] for j, a in enumerate(p[3])}
    shared = {k for ps in pins.values() for _, _, k in ps if k}
    want = collections.defaultdict(set)
    for k in shared: want[net[k]].add(k)
    size = collections.Counter(net.values()); names, diff, used = {}, [], {}
    for n, ps in sorted(pins.items()):
        names[n] = f'Net-({ps[0][0]}-Pad{ps[0][1]})'
        have = {k for _, _, k in ps if k}
        if not have: continue
        by = collections.Counter(net[k] for k in have); m, c = by.most_common(1)[0]
        if m < 0: continue
        if (c > 1 or size[m] == 1) and c > len(have) / 2 and c > 0.75 * len(want[m]):
            if m in used: raise NamesError(f'{N[m]} would name two signals')
            used[m] = n; names[n] = N[m]
        if have != want[m]:
            say = lambda s: ', '.join(f'{r}.{later_pin(later, r, j)}' for r, j in sorted(s)[:6]) + (' ...' if len(s) > 6 else '')
            extra, gone = {k for k in have if net[k] != m}, want[m] - have
            diff.append(f'{N[m]}: ' + '; '.join([f'also joins {say(extra)}'] * bool(extra) + [f'without {say(gone)}'] * bool(gone)))
    return names, diff

def later_pin(later, ref, j): return next(p for p in later['parts'] if p[0] == ref)[3][j][0]
