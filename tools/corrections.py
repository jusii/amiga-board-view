"""Corrections to a board's netlist, from boards/<id>/corrections.yaml (Chris's Amiga PCB Explorer boards).

Each entry takes one wrong netlist name off one pin, and says where the right connection is drawn:

    U103.8: {was: GROUND, src: 'schematic A4000T Rev 4, page 2'}

or puts one part on the other side of the board, where two parts are listed on the same pads and one is really behind:

    C211A: {side: BOT, src: 'schematic A1200 Rev 2, page 5'}

or puts one pin on its pad, where the parts list has it beside it (the place in inches, as parts.json gives it):

    R180F.2: {at: [4.317, 1.8], src: 'schematic A4000T Rev 4, page 4'}

A name's entry: the pin then shows what its copper connects it to, as a pin the netlist names nothing does. A correction never gives a
pin a connection: the copper keeps doing that. tools/amigapcb_board.py applies an entry only where the copper bears it
out (the pin's copper joins no other pin carrying that name, and for a supply no hole on it lies in that supply's plane),
and stops the build otherwise; so does a `was` that is not the name the data has. The board data lists every corrected
pin under 'corrected', and the viewer says so at the pin. A part's entry is applied only where another part stands on
its pads on the listed side and pads of its own wait on the other; it is listed under 'other_side'. A pin's
place is taken only where the pin lies on no pad now and an unused pad like the one under the part's other pin is at that
place; it is listed under 'placed'. See HANDOFF.md, "Corrections"."""
import os, re
import yaml
from net_names import SRC

class CorrectionsError(ValueError):
    pass

PIN = re.compile(r'^(\S+)\.([^.\s]+)$')   # 'U103.8': the part, then the pin after the last dot

def check(doc, where):
    """{(ref, pin): {'was', 'src'} or {'at', 'src'}, (ref, None): {'side', 'src'}} from the file's mapping, or CorrectionsError naming the entry."""
    if doc is None: return {}
    if not isinstance(doc, dict): raise CorrectionsError(f'{where}: a mapping of REF.PIN to {{was, src}} is expected')
    out = {}
    for k, v in doc.items():
        if isinstance(v, dict) and 'side' in v:
            if set(v) != {'side', 'src'} or v['side'] not in ('TOP', 'BOT') or '.' in str(k): raise CorrectionsError(f'{where}: {k} needs a part, a side (TOP or BOT) and src')
            if not str(v['src']).startswith(SRC): raise CorrectionsError(f'{where}: {k}: src must start with one of {", ".join(s.strip() for s in SRC)}')
            out[str(k), None] = {'side': v['side'], 'src': str(v['src']).strip()}; continue
        m = PIN.match(str(k))
        if not m: raise CorrectionsError(f'{where}: "{k}" is not a pin (REF.PIN)')
        if isinstance(v, dict) and 'at' in v:
            at = v['at']
            if set(v) != {'at', 'src'} or not isinstance(at, list) or len(at) != 2 or any(type(q) not in (int, float) for q in at): raise CorrectionsError(f'{where}: {k} needs exactly at ([x, y] in inches) and src')
            if not str(v['src']).startswith(SRC): raise CorrectionsError(f'{where}: {k}: src must start with one of {", ".join(s.strip() for s in SRC)}')
            out[m.group(1), m.group(2)] = {'at': tuple(at), 'src': str(v['src']).strip()}; continue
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
