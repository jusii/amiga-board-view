"""boards/<id>/corrections.yaml: the file's form (tools/corrections.py). What the reader does with it is in test_amigapcb.py."""
import os, sys, pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import corrections
from corrections import CorrectionsError

OK = {'was': 'GROUND', 'src': 'schematic A4000T Rev 4, page 2'}

def test_an_entry_is_a_pin_with_the_name_taken_off_and_its_source():
    assert corrections.check({'U103.8': OK, 'CN1.A.3': OK}, 'f') == {('U103', '8'): OK, ('CN1.A', '3'): OK}
    assert corrections.check(None, 'f') == {}
    side = {'side': 'BOT', 'src': 'schematic A1200 Rev 2, page 5'}
    assert corrections.check({'C211A': side}, 'f') == {('C211A', None): side}
    for bad in ({'C211A': {**side, 'side': 'left'}}, {'C211A': {'side': 'BOT'}}, {'C211A.1': side}):
        with pytest.raises(CorrectionsError): corrections.check(bad, 'f')

def test_an_entry_can_say_where_a_pins_pad_is():
    at = {'at': [4.317, 1.8], 'src': 'schematic A4000T Rev 4, page 4'}
    assert corrections.check({'R180F.2': at}, 'f') == {('R180F', '2'): {**at, 'at': (4.317, 1.8)}}
    for bad in ({'R180F': at}, {'R180F.2': {'at': [4.317, 1.8]}}, {'R180F.2': {**at, 'at': 4.317}}, {'R180F.2': {**at, 'at': ['a', 1]}}, {'R180F.2': {**at, 'was': 'X'}}):
        with pytest.raises(CorrectionsError): corrections.check(bad, 'f')

@pytest.mark.parametrize('doc, say', [
    ([1], 'a mapping'), ({'U103': OK}, 'not a pin'), ({'U103.8': {'was': 'GROUND'}}, 'exactly was and src'),
    ({'U103.8': {**OK, 'name': '+5V'}}, 'exactly was and src'), ({'U103.8': {**OK, 'was': ''}}, 'no name to take away'),
    ({'U103.8': {**OK, 'src': 'someone said so'}}, 'src must start with')])
def test_a_malformed_entry_is_refused(doc, say):
    with pytest.raises(CorrectionsError, match=say): corrections.check(doc, 'f')

def test_a_board_without_the_file_has_no_corrections(tmp_path):
    assert corrections.load(str(tmp_path), 'none') == {}

def test_every_boards_file_is_well_formed():
    for bid in sorted(os.listdir(os.path.join(ROOT, 'boards'))):
        corrections.load(ROOT, bid)
