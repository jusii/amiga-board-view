"""Corrections to a board's netlist, from boards/<id>/corrections.yaml (Chris's Amiga PCB Explorer boards).

Each entry takes one wrong netlist name off one pin, and says where the right connection is drawn:

    U103.8: {was: GROUND, src: 'schematic A4000T Rev 4, page 2'}

The pin then shows what its copper connects it to, as a pin the netlist names nothing does. A correction never gives a
pin a connection: the copper keeps doing that. tools/amigapcb_board.py applies an entry only where the copper bears it
out (the pin's copper joins no other pin carrying that name, and for a supply no hole on it lies in that supply's plane),
and stops the build otherwise; so does a `was` that is not the name the data has. The board data lists every corrected
pin under 'corrected', and the viewer says so at the pin. See HANDOFF.md, "Corrections"."""
import os, re
import yaml
from net_names import SRC

class CorrectionsError(ValueError):
    pass

PIN = re.compile(r'^(\S+)\.([^.\s]+)$')   # 'U103.8': the part, then the pin after the last dot

def check(doc, where):
    """{(ref, pin): {'was', 'src'}} from the file's mapping, or CorrectionsError naming the entry."""
    if doc is None: return {}
    if not isinstance(doc, dict): raise CorrectionsError(f'{where}: a mapping of REF.PIN to {{was, src}} is expected')
    out = {}
    for k, v in doc.items():
        m = PIN.match(str(k))
        if not m: raise CorrectionsError(f'{where}: "{k}" is not a pin (REF.PIN)')
        if not isinstance(v, dict) or set(v) != {'was', 'src'}: raise CorrectionsError(f'{where}: {k} needs exactly was and src')
        was, src = str(v['was']).strip(), str(v['src']).strip()
        if not was or was == '0': raise CorrectionsError(f'{where}: {k} has no name to take away (was)')
        if not src.startswith(SRC): raise CorrectionsError(f'{where}: {k}: src must start with one of {", ".join(s.strip() for s in SRC)}')
        out[m.group(1), m.group(2)] = {'was': was, 'src': src}
    return out

def load(root, bid):
    """The board's corrections, {} where it has no file."""
    path = os.path.join(root, 'boards', bid, 'corrections.yaml')
    if not os.path.exists(path): return {}
    with open(path) as f: return check(yaml.safe_load(f), f'boards/{bid}/corrections.yaml')
