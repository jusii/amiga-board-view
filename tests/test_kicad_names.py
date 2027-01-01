"""The designer's names on a Sprint-Layout board: taken only where pads and copper agree (tools/kicad_names.py)."""
import os, re, sys, pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kicad_names as K
from schematics import plain_refs

def board(parts):
    """parts: {ref: (value, [(pin, x mm, y mm, net)])} as a converted board; every pad on top, 1 x 1 mm."""
    nets = sorted({a[3] for _, ps in parts.values() for a in ps if a[3]})
    return {'name': 'Later', 'nets': nets, 'parts': [[r, v, 0, [[n, round(x * 100), round(y * 100), 100, 100, 0, 0, 0, nets.index(t) if t else -1]
                                                               for n, x, y, t in ps], [], []] for r, (v, ps) in parts.items()]}
def pads(*ps, dx=0, dy=0): return [(x + dx, y + dy, 0, c, (1, 1)) for c, x, y in ps]

CHIP = [('1', 0, 0, 'A'), ('2', 2, 0, 'B'), ('3', 4, 0, 'GND'), ('4', 4, 3, 'C')]
KICAD = board({'U1': ('74F32', CHIP), 'R455A0': ('1K', [('1', 9, 9, 'A'), ('2', 12, 9, 'B')]), 'TP1': ('~', [('1', 20, 2, 'C')])})
OURS = [(7, 0, 0), (7, 2, 0), (7, 4, 0), (7, 4, 3), (8, 12, 9), (8, 9, 9), (None, 20, 2)]

def test_the_added_0_goes_and_a_real_0_stays():
    assert [K.plain(r) for r in ('R455A0', 'U20', 'C100', 'P9A0', 'CN10', 'U13A', 'U102SMD0')] == ['R455A', 'U20', 'C100', 'P9A', 'CN10', 'U13A', 'U102SMD']

def test_pads_are_named_by_place_wherever_the_two_files_put_their_corner():
    found, values, absent = K.match(KICAD, pads(*OURS, dx=31.4, dy=-7.25))
    assert [found[i][:2] for i in range(7)] == [('U1', '1'), ('U1', '2'), ('U1', '3'), ('U1', '4'), ('R455A', '2'), ('R455A', '1'), ('TP1', '1')]
    assert found[2][2] == 'GND' and values['U1'] == '74F32' and values['TP1'] == '' and absent == []

def test_a_part_that_is_not_on_this_board_is_listed():
    assert K.match(KICAD, pads(*OURS[:6]))[2] == ['TP1']

@pytest.mark.parametrize('ours, why', [
    (OURS + [(9, 30, 30)], 'not on the KiCad board'),                                     # a pad of a part with nothing there
    (OURS[:4] + [(8, 12, 9.2), (8, 9, 9)], 'not on the KiCad board'),                     # 0.2 mm off is another pad
    (OURS[:3] + OURS[4:], 'only some of the pads'),                                       # U1 without its pin 4
    (OURS[:2] + [(6, 4, 0), (6, 4, 3)] + OURS[4:], 'differently')])                       # one chip, two parts here
def test_anything_that_does_not_fit_stops_the_build(ours, why):
    with pytest.raises(K.NamesError, match=why): K.match(KICAD, pads(*ours))

def test_the_copper_decides_and_gaps_are_reported():
    names, gaps = K.net_names({0: [('U1', '1', 'A'), ('R1', '1', 'A')], 1: [('C7', '1', 'A')], 2: [('U1', '2', None)]})
    assert names == {0: 'A', 1: 'Net-(C7-Pad1)', 2: 'Net-(U1-Pad2)'} and gaps == [('A', ['C7.1'])]
    names, gaps = K.net_names({0: [('U1', '1', 'A')], 1: [('C7', '1', 'A')]})   # which half is A? neither says
    assert names == {0: 'Net-(U1-Pad1)', 1: 'Net-(C7-Pad1)'} and gaps == [('A', ['U1.1', 'C7.1'])]
    with pytest.raises(K.NamesError, match='keeps apart'): K.net_names({0: [('U1', '1', 'A'), ('U1', '2', 'B')]})

# ---- older revisions
LATER = board({'U1': ('74F32', CHIP), 'E267C': ('22pF', [('1', 10, 10, 'A'), ('2', 12, 10, 'GND')]), 'C13A': ('220nF', [('1', 20, 10, 'C'), ('2', 23, 10, 'GND')]),
               'CN10': ('S-Video', [('1', 30, 10, 'B'), ('2', 33, 11, 'GND')]), 'J1': ('', [('1', 40, 10, 'A'), ('2', 42, 10, 'B')])})
def older(ps, refs): f, v = K.match_older(LATER, pads(*ps), refs); return {i: x[:2] for i, x in f.items()}, v, f

def test_the_same_part_in_the_same_place_has_the_later_pins():
    got, v, _ = older([(1, 4, 3), (1, 4, 0), (1, 2, 0), (1, 0, 0)], {1: 'U1'})
    assert got == {0: ('U1', '4'), 1: ('U1', '3'), 2: ('U1', '2'), 3: ('U1', '1')}

def test_a_printed_reference_stays_though_the_later_board_has_another_part_there():
    got, v, f = older([(1, 10, 10), (1, 12, 10)], {1: 'E261R'})
    assert got == {0: ('E261R', '1'), 1: ('E261R', '2')} and v == {} and f[0][2] is None   # nor does it name a signal
    got, v, _ = older([(1, 10, 10), (1, 12, 10)], {1: 'C5'})
    assert got == {0: ('C5', '?1'), 1: ('C5', '?2')}   # a capacitor may have a right way round, which nothing here says

def test_no_name_half_a_name_or_a_repeated_one_takes_the_later_name():
    for own in ('(unnamed 3)', 'CN'):
        assert older([(1, 30, 10), (1, 33, 11)], {1: own})[0] == {0: ('CN10', '1'), 1: ('CN10', '2')}
    got, _, _ = older([(1, 20, 10), (1, 23, 10), (2, 50, 50), (2, 55, 50)], {1: 'C13', 2: 'C13 (2)'})
    assert got == {0: ('C13A', '1'), 1: ('C13A', '2'), 2: ('C13 (2)', '?1'), 3: ('C13 (2)', '?2')}

def test_a_moved_part_keeps_its_pins_only_when_moved_whole():
    assert older([(1, 50, 50), (1, 50, 52), (1, 50, 54), (1, 47, 54)], {1: 'U1'})[0] == {0: ('U1', '1'), 1: ('U1', '2'), 2: ('U1', '3'), 3: ('U1', '4')}   # a quarter turn
    assert older([(1, 50, 50), (1, 50, 52), (1, 50, 54), (1, 53, 54)], {1: 'U1'})[0][0] == ('U1', '?1')   # its mirror image is another footprint
    assert older([(1, 50, 50), (1, 52, 50), (1, 54, 50)], {1: 'U1'})[0][2] == ('U1', '?3')

def test_loose_pads_are_a_part_only_when_all_of_it_is_there_and_its_name_is_free():
    assert older([(None, 40, 10), (None, 42, 10)], {})[0] == {0: ('J1', '1'), 1: ('J1', '2')}
    assert older([(None, 40, 10)], {})[0] == {}
    assert set(older([(None, 40, 10), (None, 42, 10), (5, 70, 70), (5, 73, 70)], {5: 'J1'})[0]) == {2, 3}

def test_a_signal_is_named_only_where_it_is_plainly_the_same():
    n = {k: i for i, k in enumerate(LATER['nets'])}; key = {(p[0], a[0]): (p[0], j) for p in LATER['parts'] for j, a in enumerate(p[3])}
    at = lambda *ps: [(r, p, key.get((r, p))) for r, p in ps]
    names, diff = K.net_names_older(LATER, {0: at(('U1', '1'), ('E267C', '1'), ('J1', '1')), 1: at(('U1', '2')), 2: at(('J1', '2'), ('CN10', '1'), ('X9', '1'))})
    assert names[0] == 'A' and names[1] == 'Net-(U1-Pad2)' and names[2] == 'Net-(J1-Pad2)'   # B is cut: two of three pads are not plainly B
    assert len(diff) == 2 and all(d.startswith('B: without') for d in diff)
    names, _ = K.net_names_older(LATER, {0: at(('U1', '1'), ('J1', '1'), ('U1', '2'), ('J1', '2'))}); assert names[0] == 'Net-(U1-Pad1)'   # A and B joined: neither

def test_the_schematic_words_find_the_parts():
    page = [{'w': 1, 'h': 1, 'words': [[t, 1, 2, 3, 4] for t in ('R455A0', 'U8B', 'U6A0', 'U5', 'A10', 'CN2_1', 'P9A0', 'U6A0B', 'R100')]}]
    assert [w[0] for w in plain_refs(page)[0]['words']] == ['R455A', 'U8', 'U6A', 'U5', 'A10', 'CN2_1', 'P9A', 'U6A', 'R100'] and page[0]['words'][0][0] == 'R455A0'

# ---- the real boards
DATA = os.path.join(ROOT, 'web', 'public', 'data')
NAMED = ['rea1200-r10', 'rea1200-r11', 'rea1200-r12', 'rea1200-r14', 'rea1200-r141', 'rea1200-r15', 'rea1200-r17', 'a1200-clone']
A3000S = ['rea3000', 'rea3000th', 'rea3000-r10', 'rea3000-r13', 'rea3000-r14', 'rea3000-r14e']
A4000S = ['rea4000cr', 'rea4000cr-r14c']
need = pytest.mark.skipif(not os.path.exists(os.path.join(DATA, 'rea1200-r17.json')), reason='needs tools/export_data.py')
def data(i):
    import json
    with open(os.path.join(DATA, i + '.json'), encoding='utf8') as f: return json.load(f)
def net(d, ref, pin): return next(d['nets'][a[8]] for p in d['parts'] if p[0] == ref for a in p[3] if a[0] == pin)

@need
@pytest.mark.parametrize('bid', NAMED)
def test_a_named_board_has_pins_and_no_repeated_reference(bid):
    d = data(bid); refs = [p[0] for p in d['parts']]
    assert len(set(refs)) == len(refs) and not {'pin_names', 'copper_only', 'plane_nets'} & set(d)
    for ref, pin, name in (('U1', '23', '_AS'), ('U5', '3', 'GND'), ('U2', '15', 'VCC'), ('U28', '7', 'GND')): assert net(d, ref, pin) == name, ref
    for p in d['parts']: assert len({a[0][:1] == '?' for a in p[3]}) == 1, p[0]   # a part's pins are known or not, never half

@need
def test_rev_17_has_every_name_and_exactly_the_gaps_its_author_lists():
    d = data('rea1200-r17'); assert not [p[0] for p in d['parts'] if p[3][0][0].startswith('?') or p[0].startswith('(')]
    joined = lambda *ps: len({net(d, *p) for p in ps}) == 1
    for a, b in ((('C711', '1'), ('U5', '4')), (('XU2', '2'), ('XU3', '5'))): assert not joined(a, b)
    for p in (('R912', '2'), ('R919C', '1'), ('P9A', '20'), ('P9A', '19'), ('C152B', '1'), ('CN16', '2')): assert net(d, *p) not in ('GND', 'VCC')
    for r, n in zip('ABCDEFGH', ('_SEL2', '_SEL1', '_SEL0', 'RED_OUT', 'GREEN_OUT', 'BLUE_OUT', '_HSYNC_OUT', '_VSYNC_OUT')): assert net(d, 'J600' + r, '1') == net(d, 'J600' + r, '2') == n

@need
def test_what_the_notes_say_about_older_boards_is_in_their_copper():
    for b in ('rea1200-r10', 'rea1200-r11', 'rea1200-r12'):
        d = data(b); n = net(d, 'U10', '14'); assert re.match(r'Net-\(U10', n) and sum(d['nets'][a[8]] == n for p in d['parts'] for a in p[3]) == 1
        assert net(d, 'U5', '32') != net(d, 'U2', '25') and net(d, 'U5', '30') != net(d, 'U2', '19')   # R33 and R32 between them
    d = data('a1200-clone'); assert net(d, 'XC3', '14').startswith('Net-(XC3')
    d = data('rea1200-r14'); assert net(d, 'U10', '14') == 'VCC' and net(d, 'U1', '16') == 'GND' and net(d, 'U5', '32') == net(d, 'U2', '25') == '_RAMEN'
    assert net(data('rea1200-r141'), 'U1', '16') == '_AVEC'

def alone(d, ref, pin):   # no other pad of any part on its net
    n = net(d, ref, pin); return sum(d['nets'][a[8]] == n for p in d['parts'] for a in p[3] if a[8] >= 0) == 1

@need
@pytest.mark.parametrize('bid', A3000S + A4000S)
def test_the_3000s_and_4000crs_have_their_designers_names(bid):
    d = data(bid); refs = [p[0] for p in d['parts']]
    assert len(set(refs)) == len(refs) and not {'pin_names', 'copper_only', 'plane_nets'} & set(d)
    for p in d['parts']: assert len({a[0][:1] == '?' for a in p[3]}) == 1, p[0]
    whole = not [p[0] for p in d['parts'] if p[3][0][0].startswith('?')]; assert whole == (bid in ('rea3000-r14e', 'rea4000cr-r14c'))
    assert {'GND', '+5V', '+12V', '-12V'} <= {d['nets'][i] for i in d['power']}

@need
def test_the_new_3000_has_exactly_the_gaps_its_author_lists():
    d = data('rea3000-r14e'); gnd = [('CN351', '15'), ('C415', '1'), *(('CN802', str(i)) for i in range(37, 50, 2))]
    for p in gnd + [('CN451', '37')]: assert alone(d, *p), p
    assert {net(d, *p) for p in (('CN451', '74'), ('CN451', '76'), ('C411', '1'), ('C412', '1'))} == {net(d, 'CN451', '74')} != {net(d, 'U400', '34')}
    assert net(d, 'U400', '34') == 'AUDIO' and net(d, 'RP701', '1') == '+5V' and net(d, 'U350', '5') == '_WPROT'

@need
def test_what_the_notes_say_about_the_older_3000s_is_in_their_copper():
    for b in ('rea3000-r14', 'rea3000-r13', 'rea3000-r10', 'rea3000th', 'rea3000'):
        d = data(b)
        for p in (('CN351', '15'), ('CN451', '37'), *(('CN802', str(i)) for i in range(37, 50, 2))): assert alone(d, *p), (b, p)
        assert alone(d, 'RP701', '1') == (b in ('rea3000-r14', 'rea3000-r13'))
        if b in ('rea3000', 'rea3000th'): assert net(d, 'CN451', '74') == net(d, 'U400', '34')   # one signal there: the later boards have the gap
        else: assert alone(d, 'C415', '1') and net(d, 'CN451', '74') == net(d, 'C411', '1') != net(d, 'U400', '34') == 'AUDIO'
        if b != 'rea3000': assert net(d, 'CN421', '5') == 'GND' != net(d, 'CN421', '3')
    assert net(data('rea3000-r14e'), 'CN421', '3') == 'GND'

@need
def test_the_4000crs_gaps_and_differences_are_as_their_notes_say():
    new, old = data('rea4000cr-r14c'), data('rea4000cr')
    assert alone(new, 'CN600', '85') and alone(new, 'J351', '1') and alone(old, 'J351', '1') and net(old, 'CN600', '85') == 'GND'
    five = [('CN651', str(i)) for i in (14, 15, 18, 19, 22, 23, 26, 27, 174, 175, 178, 179, 182, 183, 186, 187)] + [('R1', '1'), ('C458B', '2'), ('R547', '1'), ('R548', '1')]
    for p in five: assert net(new, *p) == '+5V' != net(old, *p), p
    for a, b in ((('U700', '59'), ('CN600', '40')), (('U700', '76'), ('CN600', '42')), (('U700', '69'), ('CN600', '44'))):
        assert net(new, *a) == net(new, *b) and net(old, *a) != net(old, *b)
    assert (net(new, 'C200', '2'), net(old, 'C200', '1')) == ('GND', 'GND')

@need
def test_the_4000crs_diodes_drawn_as_copper_are_parts():
    for b, n in (('rea4000cr', 19), ('rea4000cr-r14c', 20)):
        d = {p[0]: p for p in data(b)['parts']}
        got = [r for r in ('D175', 'D176', 'D195', 'D305', 'D306', 'D307', 'D350', 'D360', 'D361', 'D362', 'D363', 'D500', 'D501', 'D502', 'D503', 'D504', 'D505', 'D815', 'D816', 'D817') if r in d]
        assert len(got) == n and all(len(d[r][3]) == 2 for r in got)
