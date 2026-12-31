"""Resistor and capacitor values read from the schematics (tools/sheet_passives.py) and set at the build (part_values.py)."""
import json, os, sys, pytest, yaml
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'tools'))
import part_values as pv, sheet_passives as sp
from part_values import PartValuesError

@pytest.mark.parametrize('text, value', [('4.7K', 4700), ('4K7', 4700), ('47', 47), ('47 ohm', 47), ('Resistor, Chip, 1/8W, 5%, 1.0K Ohm (1206)', 1000), ('1MOhm', 1e6),
    ('.22uF', .22e-6), ('0.1UF', 1e-7), ('330n', 330e-9), ('1000u', 1e-3), ('22uF-NP', 22e-6), ("Capacitor, SM, Elec. Alum. 47uF 16V 'D'", 47e-6), ('XX4256', None), ('', None)])
def test_amounts(text, value):
    got = pv.amount(text); assert got is None if value is None else got == pytest.approx(value)

def test_a_single_digit_is_never_a_value():   # a pin number as often as ohms
    assert not sp.is_value('1', False) and sp.is_value('10', False) and sp.is_value('0.22uF', True) and not sp.is_value('10', True)

BOX = [(0, 0, 8, 20)]
def word(t, x, y=0): return [t, x, y, x + 10, y + 5]
def test_the_nearest_word_is_taken_only_when_no_other_is_about_as_near():
    any_ = lambda i, j: True
    assert sp.settle(BOX, [word('a', 9), word('b', 20)], any_, 5, 3) == {0: 0}
    assert sp.settle(BOX, [word('a', 9), word('b', 11)], any_, 5, 3) == {}      # C239: 0.01uF and 100uF beside it
    assert sp.settle(BOX, [word('a', 14)], any_, 5, 3) == {}                    # too far
    assert sp.settle(BOX + [(20, 0, 28, 20)], [word('a', 9)], any_, 5, 3) == {}  # between two symbols

def pad(n, net): return [n, 0, 0, 10, 10, 0, 0, 0, net]
BOARD = {'nets': ['CLK', 'GND', 'N$1'], 'parts': [['R1', '', 0, [pad('1', 0), pad('2', 2)]], ['U1', 'x', 0, [pad('4', 2), pad('5', 1)]], ['R2', '10K', 0, [pad('1', 0), pad('2', 1)]]]}
def end(names=(), pins=(), parts=()): return {'names': {pv.key(n) for n in names}, 'pins': set(pins), 'parts': set(parts)}
def found(a, b, value='47', ref='R1'): return {'ref': ref, 'value': value, 'page': 3, 'ends': [a, b]}
def test_both_ends_must_connect_as_on_the_board():
    good = found(end(['CLK']), end(pins=[('U1', '4')]))
    assert sp.match([good], BOARD, {})[0] == {'R1': ['47', 3]}
    assert sp.match([found(good['ends'][1], good['ends'][0])], BOARD, {})[0] == {'R1': ['47', 3]}   # drawn the other way round
    assert sp.match([found(end(['CLK']), end())], BOARD, {})[0] == {'R1': ['47', 3, 'one end']}      # one end not known: said so
    assert sp.match([found(end(), end())], BOARD, {})[0] == {}                                       # neither is
    assert sp.match([found(end(['CLK']), end(pins=[('U1', '5')]))], BOARD, {})[0] == {}              # the board has that pin elsewhere
    assert sp.match([found(end(['CLK']), end(['N$1'], pins=[('U1', '5')]))], BOARD, {})[0] == {}
def test_two_drawn_with_different_values_give_none_and_a_value_of_the_source_stays():
    a, b = end(['CLK']), end(pins=[('U1', '4')])
    assert sp.match([found(a, b), found(a, b, '470')], BOARD, {})[0] == {}
    assert sp.match([found(end(['CLK']), end(['GND']), '1K', 'R2')], BOARD, {})[0] == {}

def loose(a, b, maybe, value='47'): return {'ref': None, 'maybe': maybe, 'value': value, 'page': 3, 'ends': [a, b]}
def test_with_several_references_about_a_symbol_the_one_printed_on_its_wire_or_the_only_one_that_connects_is_taken():
    clk, u = end(['CLK']), end(pins=[('U1', '4')])
    assert sp.match([loose(clk, u, ['R1', 'R2'])], BOARD, {})[0] == {'R1': ['47', 3]}                       # only R1 connects so
    assert sp.match([loose(clk, end(), ['R1', 'R2'])], BOARD, {})[0] == {}                                  # both could
    assert sp.match([loose(end(['CLK', 'R1']), end(), ['R1', 'R2'])], BOARD, {})[0] == {'R1': ['47', 3, 'one end']}
    assert sp.match([found(end(['CLK', 'R2']), end()) | {'maybe': ['R1', 'R2']}], BOARD, {})[0] == {}       # nearest says R1, the wire R2

FB = {'nets': ['CLK', 'GND', 'OUT'], 'parts': [['E1R', '', 0, [pad('1', 0), pad('2', 2)]], ['E1C', '', 0, [pad('1', 2), pad('2', 1)]], ['E2R', '', 0, [pad('1', 1), pad('2', 0)]], ['E2C', '', 0, [pad('1', 0), pad('2', 2)]]]}
def filt(a, b, g, maybe=('E1',), ref='E1', r='68', c='100pF'):
    return [{'ref': ref and ref + h, 'maybe': [m + h for m in maybe], 'value': v, 'page': 3, 'ends': e, 'filter': 1} for h, v, e in (('R', r, [a, b]), ('C', c, [g, b]))]
def test_a_filter_is_two_parts_and_both_halves_must_fit():
    assert sp.match(filt(end(['CLK']), end(['OUT']), end(['GND'])), FB, {})[0] == {'E1R': ['68', 3], 'E1C': ['100pF', 3]}
    assert sp.match(filt(end(), end(), end(['GND'])), FB, {})[0] == {'E1R': ['68', 3, 'one end'], 'E1C': ['100pF', 3, 'one end']}
    assert sp.match(filt(end(), end(), end()), FB, {})[0] == {}
    assert sp.match(filt(end(pins=[('E2R', '1')]), end(), end(['GND'])), FB, {})[0] == {}      # E258: one half connects elsewhere
    assert sp.match(filt(end(['CLK']), end(['OUT']), end(['GND']), ('E1', 'E2'), None), FB, {})[0] == {'E1R': ['68', 3], 'E1C': ['100pF', 3]}
    assert sp.match(filt(end(['CLK']), end(['OUT']), end(['GND']), r=None), FB, {})[0] == {'E1C': ['100pF', 3]}   # a bead has no ohms

def test_a_filter_named_by_the_nearest_word_gives_way_to_the_word_on_its_wire():
    fs = filt(end(['E2']), end(['OUT']), end(['GND']), ('E1', 'E2'))   # E258 stands nearest to E257's symbol
    assert sp.match(fs, FB, {})[0] == {}

def test_the_nearest_reference_stays_when_only_it_connects_at_both_ends():
    f = found(end(['CLK', 'R2']), end(pins=[('U1', '4')])) | {'maybe': ['R1', 'R2']}
    assert sp.match([f], BOARD, {})[0] == {'R1': ['47', 3]}

def lines(*l): return [(*s, '33.3,6.7,0.0', 1.2, (7, 0)) for s in l]
CAP = [(15.2, 4.8, 19, 4.8), (15.2, 1.9, 15.2, 7.6), (13.4, 1.9, 13.4, 7.6), (9.5, 4.8, 13.4, 4.8)]
def test_a_filters_symbol_is_read_as_a_resistor_or_a_bead_with_its_capacitor(monkeypatch):
    monkeypatch.setitem(sp.schread.STYLE, 'body', {('33.3,6.7,0.0', 1.2)})
    zig = [(0, 0, 1, 0), (1, 0, 2.9, -1.9), (2.9, -1.9, 6.7, 1.9), (6.7, 1.9, 8.6, 0), (8.6, 0, 19, 0)]
    for lead, kind in ((zig, 'R'), ([(0, 0, 1, 0), (8.6, 0, 19, 0)], 'F')):
        a, c = sp.symbols(lines(*CAP, *lead))
        assert (a[3], a[1]) == (kind, ((0, 0), (19, 0))) and (c[3], c[1]) == ('C', ((9.5, 4.8), (19, 0)))

def test_places_are_learned_from_three_symbols_and_a_word_at_two_of_them_is_no_ones():
    box = lambda y: (0, y, 20, y + 4); w = lambda t, y: [t, 22, y, 30, y + 5]
    seen = [('S', box(y), w('47', y + 2)) for y in (0, 100, 200)]
    spots = sp.learn(seen); assert sp.learn(seen[:2]).get('S', []) == [] and ('left', 22, 4.5) in spots['S']
    syms = [(box(y), None, 'S', None) for y in (0, 9.5)]; any_ = lambda i, j: True
    assert sp.place(syms, [w('47', 2), w('68', 11.5)], any_, spots) == {0: 0, 1: 1}
    assert sp.place(syms, [w('47', 5)], any_, spots) == {} and sp.place([syms[0]] * 2, [w('47', 2)], any_, spots) == {}
    assert sp.join({0: 0, 1: 1}, {0: 2}) == {1: 1}

def test_when_every_value_in_reach_is_the_same_it_does_not_matter_whose_is_whose():
    assert sp.alike((0, 0, 20, 4), [word('2.7k', 2, 5), word('2.7K', 2, -7)], False) == '2.7k'
    assert sp.alike((0, 0, 20, 4), [word('2.7k', 2, 5), word('10K', 2, -7)], False) is None

MAN = {'id': 'x', 'schematic': {'set': 'S'}}
def put(y, words=({'words': [word('R1', 0), word('47', 0)]},), boards=None): return pv.passives(y, BOARD, MAN, boards or {}, list(words), {'sheet': 'Sheets', 'o': 'Other'})
def test_the_build_checks_every_line():
    assert put({'R1': ['47 ohm', 1]}) == [('R1', '47 ohm', 'Sheets, page 1: R1 drawn as 47 ohm', 'Checked against the schematic: both ends of the part drawn there connect as on this board.')]
    for y, why in (({'R9': ['47 ohm', 1]}, 'not a part'), ({'R2': ['47 ohm', 1]}, 'already has a value'), ({'R1': ['48 ohm', 1]}, 'not both on page'), ({'R1': ['47 ohm', 2]}, 'not both on page'), ({'R1': ['47', 'o']}, 'another value')):
        with pytest.raises(PartValuesError, match=why): put(y)
    assert put({'R1': ['47 ohm', 1, 'one end']})[0][3] == 'Checked against the schematic: one end of the part drawn there connects as on this board; where the other goes could not be read.'
    f = dict(BOARD, parts=[['E1C', '', 0, []]]); on = [{'words': [word('E1', 0), word('10pF', 0)]}]
    assert pv.passives({'E1C': ['10pF', 1]}, f, MAN, {}, on, {'sheet': 'Sheets'})[0][2] == 'Sheets, page 1: E1 drawn as one filter, its capacitor 10pF'
    o = {'o': {'parts': [['R1', '47Ohm']]}}
    assert put({'R1': ['47 ohm', 1, 'o']}, boards=o)[0][3].endswith('Other has the same value.')
    with pytest.raises(PartValuesError, match='another value'): put({'R1': ['47 ohm', 1, 'o']}, boards={'o': {'parts': [['R1', '10']]}})

@pytest.mark.parametrize('bid', ['cd32-r41', 'a500-r8a'])
def test_the_files_are_what_the_tool_reads(bid):
    import manifest
    man = next(m for m in manifest.load_boards(R) if m['id'] == bid)
    if not os.path.exists(f"{R}/sources/schematics/{man['schematic']['set']}.pdf"): pytest.skip('no schematics here')
    boards = {b['id']: b for b in json.load(open(f'{R}/build/boards.json', encoding='utf8'))}
    assert sp.values_for(bid, boards, man)[0] == yaml.safe_load(open(f'{R}/boards/{bid}/passives.yaml', encoding='utf8'))
