"""convert.check: a track end lying inside a pad must carry the pad's net."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
from convert import between_rows, check, convert

def board(end, shape):
    pad = ['1', 1000, 1000, 400, 400, 0.0, shape, 0, 0]   # 4 mm pad at (10, 10) mm on net 0
    return dict(id='t', nets=['A', 'B'], parts=[['J1', '', 0, [pad], [], []]],
                tracks=[[1, [end[0], end[1], 2000, 2000, 20], [], [], []]])   # a net-B track ending at end

def test_a_track_end_in_the_corner_of_a_round_pad_does_not_touch_it():
    assert check(board((1170, 1170), 1)) == 0   # 2.4 mm diagonal from the centre: outside the 2 mm radius

def test_a_track_end_on_a_round_pad_or_in_a_square_pads_corner_does():
    assert check(board((1100, 1100), 1)) == 1
    assert check(board((1170, 1170), 0)) == 1

LAYERS = {4: 'In1 In2', 6: 'In1 In2 In3 In4'}
def kicad(tmp_path, n, used):
    """A one-net board of n copper layers with a track on each layer in `used`."""
    names = ['F'] + LAYERS[n].split() + ['B']
    f = tmp_path / 'b.kicad_pcb'
    f.write_text('(kicad_pcb (layers ' + ' '.join(f'({i} "{x}.Cu" signal)' for i, x in enumerate(names)) + ') (net 0 "") (net 1 "A") '
                 + ' '.join(f'(segment (start 0 0) (end {i + 1} 0) (width 0.2) (layer "{x}.Cu") (net 1))' for i, x in enumerate(used)) + ')', encoding='utf8')
    return convert(str(f), {'id': 't'})['tracks'][0]

def test_a_six_layer_board_keeps_the_copper_of_every_layer(tmp_path):
    """Layer numbers: 0 top, 1 bottom, then the inner layers top to bottom. None may be dropped: a missing track reads as no connection."""
    t = kicad(tmp_path, 6, ['F', 'B', 'In1', 'In2', 'In3', 'In4'])
    assert len(t) == 7 and [t[1 + L][2] for L in range(6)] == [100, 200, 300, 400, 500, 600]

def test_a_four_layer_board_has_four_lists(tmp_path):
    assert len(kicad(tmp_path, 4, ['F', 'In2'])) == 5

def test_a_narrow_outline_never_makes_an_so_chip_narrower_than_the_space_between_its_rows():
    rows = [(x, y, 1.8, .5, False) for x in (-2.84, 2.84) for y in (-1, 0, 1)]
    assert [round(v, 2) for v in between_rows([-1, -5, 1, 5], rows)] == [-1.94, -5, 1.94, 5]
    assert between_rows([-1.9, -5, 1.9, 5], rows) == [-1.9, -5, 1.9, 5]
