"""Values of resistors and capacitors read from a board's own schematic, for boards whose source data gives none.

Usage: sheet_passives.py [board id ...]   (writes boards/<id>/passives.yaml; default: every board in BOARDS)

A value is taken only when every step is clear (tests/test_sheet_passives.py):
1. The drawn part: a small symbol with one lead at each end of its long middle line (a resistor or a capacitor), or a noise
   filter: a resistor or bead with a capacitor, one symbol and one reference (E232) for two parts of the board (E232R, E232C).
2. Its reference and its value: the word nearest the symbol, when the symbol is also the nearest to that word, with no
   second one about as near. What is settled is set aside and the rest looked at again. A value must be printed within
   VALUE_FAR of the symbol, and no other free value within VALUE_MARGIN of being as near (C239 on A1200 page 5 has 0.01uF
   and 100uF beside it: neither is taken).
   In a tight stack, where the nearest is not clear: the CAD library sets a symbol's texts at fixed places, so the places are
   learned from the parts read by the rule above (LEARN of one shape) and used for the others of that shape; a word that fits
   two symbols is no one's. A reference may also be the one printed on the wire that leads to the symbol, or the only one about
   it that connects at both ends as on the board. A value is also clear when every value in reach is the same.
3. The connections: an end of the drawn part must reach what the part's pad reaches on the board: a net of the same name, the
   same pin of a chip or connector, or the same neighbouring resistor or capacitor. One end is enough where the other cannot
   be read (marked `one end`, and said in the viewer); an end that reaches something else stops it. A filter's two halves are
   one: neither may connect elsewhere.
Checked on boards whose values are known (31 December 2026; numbers in HANDOFF.md): every value that differed was read right,
the sheet and the parts list say different things (R355 to R359 on the A4000: 3.3k drawn, 10K in the list).
4. A part drawn more than once (or two parts with one reference) must come out with one value.
A board whose sheets are of another machine revision (`agrees`) also needs an open remake of the same revision to have
the same value. `list` adds the values of a parts list on another board here, for a part whose pads agree both.
Everything else stays blank. part_values.py reads the file at every build and checks each word is on its sheet."""
import json, math, os, re, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import yaml
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools')
import part_values, pinouts, schematics, schread

BOARDS = {'a1200-r1d1': {}, 'a1200-r2b': {}, 'a600-r2a': {}, 'cd32-r3': {}, 'cd32-r41': {}, 'a4000t-r4': {},
          'a4000-r2': {'list': 'a4000'}, 'a500-r8a': {'agrees': 'a500p'}}
REF = re.compile(r'^(R|ER|C|CE|EC)\d{1,4}[A-Z]?$')
FILTER = re.compile(r'^E\d{1,4}[A-Z]?$')
OHMS = re.compile(r'^(\d+(\.\d+)?|\.\d+)[KM]?$', re.I)
FARADS = re.compile(r'^(\d+(\.\d+)?|\.\d+)(UF|NF|PF)([-/].*)?$', re.I)
REF_FAR, REF_MARGIN, VALUE_FAR, VALUE_MARGIN, TOL = 6, 1.5, 5, 3, 0.3   # points
FILTER_FAR, MAYBE_FAR, FILTER_MAYBE = 10, 12, 20   # a filter's reference stands further off; how far a reference may be to be tried by its connections
SPOT, LEARN = 0.6, 3   # points a text may be off a learned place; symbols that must show it

def capacitor(ref): return ref[0] == 'C' or ref.startswith('EC') or bool(re.match(r'E\d+[A-Z]?C$', ref))
def is_value(text, cap):
    """Is the word a value? A single digit is a pin number as often as ohms: never taken."""
    return bool((FARADS if cap else OHMS).match(text)) and not re.fullmatch(r'\d', text)

amount, same = part_values.amount, part_values.same

def _chain(ss):
    """The connected groups of segments in ss."""
    left, out = list(ss), []
    while left:
        g = [left.pop()]
        for s in g:
            for t in [t for t in left if any(math.dist(p, q) < 0.05 for p in (s[:2], s[2:4]) for q in (t[:2], t[2:4]))]: g.append(t); left.remove(t)
        out.append(g)
    return out

def _shape(ss, at):
    """The drawing itself, apart from where it stands: symbols with one shape carry their texts at the same offsets."""
    return tuple(sorted(tuple(round((v - at[i % 2]) * 2) / 2 for i, v in enumerate(s[:4])) for s in ss))

def _box(ss):
    pts = [p for s in ss for p in ((s[0], s[1]), (s[2], s[3]))]
    return (*(min(p[i] for p in pts) for i in (0, 1)), *(max(p[i] for p in pts) for i in (0, 1)))

def filter_halves(ss):
    """[(kind, box, ends)] * 2 for a noise filter drawn as one symbol, a resistor's zigzag with a capacitor beside it from its
    second lead: the board has them as two parts, E232R and E232C. With a bead (its box, marked FB, is a path of its own)
    in the resistor's place the first is 'F'. None for anything else."""
    groups = _chain(ss); zig = [g for g in groups if len(g) == 5]
    for a in (0, 1):   # along the leads
        b = 1 - a; level = lambda s: abs(s[b] - s[b + 2]) < 0.05
        for lead in zig if len(ss) == 9 else [[p, q] for i, p in enumerate(ss) for q in ss[i + 1:] if level(p) and level(q) and abs(p[b] - q[b]) < 0.05]:
            rest = [s for s in ss if not any(s is t for t in lead)]
            flat, leads, plates = [s for s in lead if level(s)], [s for s in rest if level(s)], [s for s in rest if abs(s[a] - s[a + 2]) < 0.05]
            if len(flat) != 2 or len(leads) != 2 or len(plates) != 2: continue
            if any(abs(l[0][b] - l[1][b]) > 0.05 for l in (flat, leads)) or abs(flat[0][b] - leads[0][b]) < 1: continue
            if abs(leads[0][b] - (plates[0][b] + plates[0][b + 2]) / 2) > 0.3: continue   # a capacitor's leads meet its plates half way
            rb, cb = _box(lead), _box(rest); pt = lambda v, w: (v, w) if a == 0 else (w, v)
            r, c = [tuple(pt(q[i], l[0][b]) for i in (a, a + 2)) for q, l in ((rb, flat), (cb, leads))]
            for i in (0, 1):   # the lead the two have in common
                if abs(r[i][a] - c[i][a]) < 0.05: return [('R' if len(ss) == 9 else 'F', rb, r), ('C', cb, (c[1 - i], r[i]))]
    return None

def symbols(segs):
    """[(box, (end, end), shape, half)]: symbols with one lead at each end of their long middle line, half None; and the
    resistor ('R') or bead ('F') and the capacitor ('C') of a filter, one after the other."""
    paths, out = defaultdict(list), []
    for s in segs:
        if (s[4], s[5]) in schread.STYLE['body']: paths[s[6][0]].append(s)
    for ss in paths.values():
        two = filter_halves(ss) if len(ss) in (6, 9) else None
        if two: out += [(box, ends, (kind, *_shape(ss, box[:2])), kind) for kind, box, ends in two]; continue
        box = _box(ss); lo, hi = box[:2], box[2:]; pts = [p for s in ss for p in ((s[0], s[1]), (s[2], s[3]))]
        size = [hi[i] - lo[i] for i in (0, 1)]; a = 0 if size[0] > size[1] else 1
        if len(ss) < 4 or not 10 <= size[a] <= 34 or not 3 <= size[1 - a] <= 0.8 * size[a]: continue
        ends = [{(round(p[0], 1), round(p[1], 1)) for p in pts if abs(p[a] - e[a]) < 0.2} for e in (lo, hi)]
        if any(len(e) != 1 for e in ends): continue
        p, q = (next(iter(e)) for e in ends)
        if abs(p[1 - a] - q[1 - a]) <= 0.5: out.append((box, (p, q), _shape(ss, lo), None))
    return out

def gap(a, b): return math.hypot(max(0, a[0] - b[2], b[0] - a[2]), max(0, a[1] - b[3], b[1] - a[3]))

def settle(boxes, words, fits, far, margin):   # far: a number, or a function of the box's index
    """{box index: word index}: each other's nearest with no second within `margin`, repeated on what is left."""
    got, left, free = {}, set(range(len(boxes))), set(range(len(words)))
    d = {(i, j): gap(boxes[i], words[j][1:5]) for i in left for j in free if fits(i, j)}
    def nearest(c): c = sorted(c)[:2]; return c[0] if c and (len(c) < 2 or c[1][0] - c[0][0] >= margin) else None
    while True:
        new = []
        for i in left:
            w = nearest((d[i, j], j) for j in free if (i, j) in d)
            if w and w[0] <= (far(i) if callable(far) else far):
                b = nearest((d[u, w[1]], u) for u in left if (u, w[1]) in d)
                if b and b[1] == i: new.append((i, w[1]))
        if not new: return got
        for i, j in new: got[i] = j; left.discard(i); free.discard(j)

def _spots(box, w):
    """Where a word stands from a symbol, by its left and by its right end: a library symbol sets one of them."""
    at = lambda *p: tuple(round(v - box[i], 2) for i, v in enumerate(p))
    if w[4] - w[2] > w[3] - w[1] and len(w[0]) > 1: x = (w[1] + w[3]) / 2; return ('top', *at(x, w[2])), ('foot', *at(x, w[4]))
    y = (w[2] + w[4]) / 2; return ('left', *at(w[1], y)), ('right', *at(w[3], y))

def learn(seen):
    """{shape: [spot]}: the places a shape's text stands at, from [(shape, box, word)] read by the strict rule alone.
    A place counts when LEARN symbols of that shape have it."""
    n = defaultdict(list)
    for shape, box, w in seen:
        for k, x, y in _spots(box, w):
            l = n[shape, k]; near = next((c for c in l if abs(c[0] - x) <= SPOT and abs(c[1] - y) <= SPOT), None)
            if near: near[2] += 1
            else: l.append([x, y, 1])
    out = defaultdict(list)
    for (shape, k), l in n.items(): out[shape] += [(k, x, y) for x, y, c in l if c >= LEARN]
    return dict(out)

def place(syms, words, fits, spots):
    """{symbol index: word index}: the one word that stands at a known place of the symbol, and is at no other symbol's."""
    hit = defaultdict(set); back = defaultdict(set)
    for i, s in enumerate(syms):
        for j, w in enumerate(words):
            if abs(w[1] - s[0][0]) > 90 or abs(w[2] - s[0][1]) > 90 or not fits(i, j): continue
            if any(k == l and abs(x - u) <= SPOT and abs(y - v) <= SPOT for k, x, y in _spots(s[0], w) for l, u, v in spots.get(s[2], ())): hit[i].add(j); back[j].add(i)
    return {i: next(iter(js)) for i, js in hit.items() if len(js) == 1 and len(back[next(iter(js))]) == 1}

def join(a, b):
    """Both readings together; where they differ, neither."""
    used = defaultdict(set)
    for d in (a, b):
        for i, j in d.items(): used[j].add(i)
    return {i: j for d in (a, b) for i, j in d.items() if a.get(i, j) == b.get(i, j) and len(used[j]) == 1}

def _half(kind): return 'R' if kind == 'F' else kind or ''   # what the board adds to a filter's reference
def _is(kind, text): return bool((FILTER if kind else REF).match(text))
def _cap(kind, ref): return kind == 'C' if kind else capacitor(ref)

def pair(syms, words, spots=None):
    """({symbol: reference word}, {symbol: value word}) on one page: by the nearest word, and with `spots` also by place."""
    # a filter's two halves share one reference, printed over both: read for the resistor half, the capacitor follows it
    own = [i for i, s in enumerate(syms) if s[3] != 'C']
    one = [syms[i] for i in own]
    refs = [w for w in words if REF.match(w[0]) or FILTER.match(w[0])]
    vals = [w for w in words if is_value(w[0], True) or is_value(w[0], False)]
    fits = lambda i, j: _is(one[i][3], refs[j][0])
    named = settle([s[0] for s in one], refs, fits, lambda i: FILTER_FAR if one[i][3] else REF_FAR, REF_MARGIN)
    if spots: named = join(named, place(one, refs, fits, spots[0]))
    ref = {own[i]: refs[j] for i, j in named.items()}
    for i, s in enumerate(syms):
        if s[3] == 'C' and i - 1 in ref: ref[i] = ref[i - 1]
    idx = sorted(ref); some = [syms[i] for i in idx]
    fits = lambda i, j: is_value(vals[j][0], _cap(some[i][3], ref[idx[i]][0]))
    valued = settle([s[0] for s in some], vals, fits, VALUE_FAR, VALUE_MARGIN)
    if spots: valued = join(valued, place(some, vals, fits, spots[1]))
    return ref, {idx[i]: vals[j] for i, j in valued.items()}

def alike(box, vals, cap):
    """The value when every one printed in reach of the symbol is the same: then it does not matter whose is whose."""
    near = sorted((gap(box, w[1:5]), w[0]) for w in vals if is_value(w[0], cap))
    near = [n for n in near if n[0] <= VALUE_FAR + VALUE_MARGIN]
    return near[0][1] if near and near[0][0] <= VALUE_FAR and all(same(near[0][1], v) for _, v in near) else None

def spots_of(pages):
    """(places of references, places of values) learned from every page of one schematic."""
    r, v = [], []
    for segs, dots, words in pages:
        syms = symbols(segs); ref, val = pair(syms, words)
        r += [(syms[i][2], syms[i][0], w) for i, w in ref.items() if syms[i][3] != 'C']; v += [(syms[i][2], syms[i][0], w) for i, w in val.items()]
    return learn(r), learn(v)

def read_page(segs, dots, words, page, spots=None):
    """[{ref, value, page, ends: [{names, pins, parts}] * 2}] for the resistors and capacitors drawn on one page."""
    syms = symbols(segs); named, valued = pair(syms, words, spots)
    vals = [w for w in words if is_value(w[0], True) or is_value(w[0], False)]; tied = {id(w) for w in named.values()}
    maybe = {}   # the references about each symbol, for match() to check against the wires and the connections
    for i, s in enumerate(syms):
        if s[3] == 'C': continue
        maybe[i] = [w[0] for w in words if _is(s[3], w[0]) and gap(s[0], w[1:5]) <= (FILTER_MAYBE if s[3] else MAYBE_FAR) and (i in named or id(w) not in tied)]
        if i in named and named[i][0] not in maybe[i]: maybe[i].append(named[i][0])
        if s[3]: maybe[i + 1] = maybe[i]
    idx = sorted({*named, *(i for i, l in maybe.items() if l)}); ref = [named[i][0] + _half(syms[i][3]) if i in named else None for i in idx]
    nets = schread.wire_nets(segs, dots, words)
    parts, _, _ = schread._page_parts(segs, dots, words, page, nets)
    pins = defaultdict(set)
    for r, ps in parts.items():
        for n, p in ps.items():
            if p['net'] is not None: pins[p['net']].add((r, n))
    term = schread._terminal_names(segs, nets, words)
    names = [{part_values.key(words[w][0]) for w in n['words'] if re.search('[A-Za-z]', words[w][0])} | {part_values.key(t[0]) for t in term.get(k, ())}
             for k, n in enumerate(nets)]
    def at(p): return {k for k, n in enumerate(nets) for i in n['segs'] if schread._pt_seg(*p, segs[i]) <= TOL}
    on = [[at(p) for p in syms[i][1]] for i in idx]
    near = defaultdict(set)
    for r, ends in zip(ref, on):
        for e in ends if r else ():
            if len(e) == 1: near[next(iter(e))].add(r)
    out = []
    for x, r in enumerate(ref):
        ends = []
        for e in on[x]:
            k = next(iter(e)) if len(e) == 1 else None
            ends.append({'names': names[k], 'pins': pins[k], 'parts': near[k] - {r}} if k is not None else {'names': set(), 'pins': set(), 'parts': set()})
        i = idx[x]; names_ = [m + _half(syms[i][3]) for m in dict.fromkeys(maybe[i])]; caps = {capacitor(n) for n in names_}
        v = None if syms[i][3] == 'F' else valued[i][0] if i in valued else alike(syms[i][0], vals, *caps) if len(caps) == 1 else None
        out.append({'ref': r, 'maybe': names_, 'value': v, 'page': page + 1, 'ends': ends, 'filter': None if not syms[i][3] else (page, i - (syms[i][3] == 'C'))})
    return out

def agrees(end, net, name, at, members):
    """True when the drawn end reaches what this board net reaches, False when it reaches something else, None unknown."""
    known = [at[p] for p in end['pins'] if p in at]
    if any(n != net for n in known): return False
    return True if known or name in end['names'] or end['parts'] & members else None

def match(found, board, alias):
    """{ref: [value, page]} for what is read on a schematic, against the board's parts; and why the others are left out."""
    at, members, why = {}, defaultdict(set), defaultdict(int)
    for p in board['parts']:
        for x in p[3]:
            if x[8] >= 0: at[p[0], x[0]] = x[8]; members[x[8]].add(p[0])
    parts, got = {p[0]: p for p in board['parts']}, defaultdict(list)
    def confirmed(f, r):
        """How many ends connect as on the board (0 to 2), or why the drawn part is not this board part."""
        p = parts.get(r)
        if not p: return 'not on the board'
        nets = [x[8] for x in p[3]]
        if len(nets) != 2 or -1 in nets: return 'pads'
        key = [part_values.key(alias.get(board['nets'][n], board['nets'][n])) for n in nets]
        ways = [[agrees(f['ends'][i], nets[j], key[j], at, members[nets[j]] - {r}) for i, j in enumerate(o)] for o in ((0, 1), (1, 0))]
        ways = [w for w in ways if False not in w]
        return max(w.count(True) for w in ways) if ways else 'connects elsewhere'
    units = defaultdict(list)   # a part drawn by itself, or a filter's two halves
    for n, f in enumerate(found): units[('filter', f['filter']) if f.get('filter') is not None else n].append(f)
    for fs in units.values():
        names = [f.get('maybe') or [f['ref']] for f in fs]
        printed = lambda r: re.sub('[RC]$', '', r) if len(fs) == 2 else r
        wire = [k for k in range(len(names[0])) if any(part_values.key(printed(names[0][k])) in e['names'] for f in fs for e in f['ends'])]
        tests = [[confirmed(f, n[k]) for f, n in zip(fs, names)] for k in range(len(names[0]))]
        full = [k for k, t in enumerate(tests) if all(x == 2 for x in t)]
        if fs[0]['ref']:
            k = names[0].index(fs[0]['ref'])
            if len(wire) == 1 and wire != [k] and full != [k]: why['the reference on its wire is another'] += 1; continue
        elif len(wire) == 1: k = wire[0]     # printed on the wire that leads to it
        elif len(full) == 1: k = full[0]     # the one, and only one, that connects as drawn
        else: why['no clear reference'] += 1; continue
        t = tests[k]; bad = next((x for x in t if isinstance(x, str)), None)
        if bad or not sum(t): why[bad or 'no end known'] += 1; continue
        for f, n in zip(fs, names):
            if parts[n[k]][1]: continue
            if not f['value']: why['no clear value'] += 1; continue
            got[n[k]].append((f['value'], f['page'], *([] if t == [2] * len(t) else ['one end'])))
    out = {}
    for r, l in got.items():
        if all(same(l[0][0], v[0]) for v in l): out[r] = list(min(l, key=len))
        else: why['two values'] += 1
    return out, dict(why)

def shown(text, cap): return text if cap or re.search('[KM]$', text, re.I) else text + ' ohm'

def read_schematic(sid):
    pdf = os.path.join(R, 'sources', 'schematics', sid + '.pdf'); words = part_values.sheet_words(R, sid, pdf)
    pages = [(*schread.page_geometry(svg), words[p]['words']) for p, svg in enumerate(schread.svg_pages(pdf))]
    return read_pages(pages)

def read_pages(pages):
    spots = spots_of(pages)
    return [f for p, page in enumerate(pages) for f in read_page(*page, p, spots)]

def values_for(bid, boards, man):
    """(values, why) for one board: {ref: [value as shown, page or the other board's id]}."""
    opt = BOARDS[bid]; b = boards[bid]
    alias = {k: v['is'] for k, v in ((pinouts.load_board(R, bid) or {}).get('aliases') or {}).items()}
    got, why = match(read_schematic(man['schematic']['set']), b, alias)
    if 'agrees' in opt:
        other = {p[0]: p[1] for p in boards[opt['agrees']]['parts']}
        keep = {r: v for r, v in got.items() if same(v[0], other.get(r, ''))}
        why['the remake differs'] = len(got) - len(keep); got = keep
    out = {r: [shown(v, capacitor(r)), pg, *([opt['agrees']] if 'agrees' in opt else []), *end] for r, (v, pg, *end) in got.items()}
    if 'list' in opt:
        src = boards[opt['list']]; theirs = {p[0]: p[1] for p in src['parts']}; power = set(man.get('power_nets') or []) | {'GND', 'GROUND'}
        out = {r: v for r, v in out.items() if not theirs.get(r) or same(v[0], theirs[r])}   # sheet and list differ: neither; the same: the list says more
        for p in b['parts']:
            r = p[0]
            if p[1] or r in got and r not in out or not REF.match(r) or not theirs.get(r) or len(p[3]) != 2: continue
            res = part_values.compare_board(b, r, src, r, power)
            if res['agree'] == 2 and not res['conflict']: out[r] = [theirs[r], opt['list']]
    return dict(sorted(out.items(), key=lambda x: part_values._natural(x[0]))), why

HEADER = """# Resistor and capacitor values read from this board's schematic. Made by tools/sheet_passives.py: do not edit by hand.
# ref: [value, PDF page of the sheet it is printed on{extra}]
"""
def one(bid):
    import manifest
    boards = {b['id']: b for b in json.load(open(R + '/build/boards.json', encoding='utf8'))}
    man = next(m for m in manifest.load_boards(R) if m['id'] == bid)
    vals, why = values_for(bid, boards, man)
    with open(f'{R}/boards/{bid}/passives.yaml', 'w', encoding='utf8') as f:
        f.write(HEADER.format(extra=', or the board here whose parts list gives it' if 'list' in BOARDS[bid] else ', a board here that has the same value' if 'agrees' in BOARDS[bid] else ''))
        for r, v in vals.items(): f.write(f'{r}: {json.dumps(v, ensure_ascii=False)}\n')
    n = sum(bool(REF.match(p[0]) or re.match(r'E\d+[A-Z]?[RC]$', p[0])) for p in boards[bid]['parts'])
    return f'{bid}: {len(vals)} of {n} resistors and capacitors; left out: {why}'

if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex:
        for line in ex.map(one, sys.argv[1:] or list(BOARDS)): print(line)
