/* The meter block at the foot of the side panel (docs/superpowers/specs/2027-01-01-meter-block-design.md): one pin, one
   reading, what the board says it should be, and the next pin. Typed from any meter, or sent by a plugin (meters.ts).
   It is made once and then only filled in, so a reading being typed is never lost when the panel is drawn again. */
import { Steady, meters, type Connected, type Sample } from './meters'
import { pinLabel, pinsTitle, type Model, type PadM, type PartM } from './model'
import { netText } from './names'
import { el } from './panel'
import { KINDS, KIND_HOW, KIND_NAME, Readings, against, busName, busPins, busRound, nextPin, oddOnes, parseReading, partRound, readingText, supplyRound, type Kind, type Round, type Value } from './readings'
import { VOLT_NOTE, voltShort, voltWhy, voltsOn } from './volts'

export interface MeterHost {
  model(): Model | null; part(): PartM | null; pin(): PadM | null; side(): 0 | 1
  /** Open a pin: its part, its signal, in view. */
  go(d: PadM): void
  /** A reading changed: draw the lists again. */
  changed(): void
  say(t: string): void; store(): Storage | null
}
const OPEN = 'abv-meter'
export class MeterUI {
  readings: Readings | null = null
  private kind: Kind = 'v'; private round: Round | null = null; private shown = ''; private done = ''; private last: { d: PadM; k: Kind } | null = null   // last: what was just saved, still told when a round has gone on
  private live: { c: Connected; s: Sample | null; steady: boolean } | null = null; private steady = new Steady()
  private bar = el('button', 'mtbar'); private body = el('div', 'mtb'); private where = el('div', 'mtw'); private inp = el('input', 'input mtin'); private exp = el('div', 'mtx'); private got = el('div', 'mtx')
  private odd = el('div', 'mtx'); private how = el('div', 'm mth'); private err = el('div', 'mtx warn'); private rounds = el('select', 'select select-xs'); private step = el('button', 'btn btn-xs', 'Next')
  private clr = el('button', 'btn btn-xs', 'Clear'); private save = el('button', 'btn btn-xs btn-primary', 'Save'); private kinds = el('div', 'seg'); private link = el('button', 'btn btn-xs', 'Connect a meter')
  constructor(private box: HTMLElement, private h: MeterHost) {
    this.bar.id = 'mtbar'; this.bar.setAttribute('aria-controls', 'mtbody'); this.body.id = 'mtbody'; this.inp.id = 'mtin'; this.rounds.id = 'mtround'; this.where.id = 'mtwhere'
    this.bar.title = 'Type what your meter shows, beside what the board says it should (M)'; this.bar.onclick = () => this.toggle()
    this.inp.autocomplete = 'off'; this.inp.spellcheck = false; this.inp.maxLength = 16; this.inp.setAttribute('aria-label', 'Reading'); this.inp.setAttribute('aria-describedby', 'mtwhere')
    this.inp.onkeydown = e => {
      if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); this.keep() }
      else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); if (this.inp.value) this.inp.value = ''; else this.inp.blur() }
    }
    this.inp.oninput = () => { this.err.textContent = '' }
    for (const k of KINDS) { const b = el('button', 'btn btn-xs', KIND_NAME[k]); b.dataset.k = k; b.title = KIND_HOW[k]; b.onclick = () => { this.kind = k; this.err.textContent = ''; this.done = ''; this.render(); this.inp.focus() }; this.kinds.append(b) }
    this.kinds.setAttribute('role', 'group'); this.kinds.setAttribute('aria-label', 'Kind of reading')
    this.rounds.setAttribute('aria-label', 'What to measure'); this.rounds.onchange = () => this.pick(this.rounds.value)
    this.save.onclick = () => this.keep(); this.step.onclick = () => this.next(); this.step.title = 'The next one without a reading'
    this.clr.onclick = () => { const d = h.pin(); if (d && this.readings) { this.readings.clear(d.part.ref, d.n, this.kind); h.changed(); h.say('Reading cleared.'); this.inp.focus() } }
    this.link.onclick = () => void this.connect(); this.err.setAttribute('role', 'alert')
    const r1 = el('div', 'mtr'), r2 = el('div', 'mtr'), r3 = el('div', 'mtr'); r1.append(this.kinds, this.rounds); r2.append(this.inp, this.save); r3.append(this.step, this.clr, this.link)
    this.body.append(r1, this.where, this.exp, r2, this.err, this.got, this.odd, r3, this.how); box.append(this.bar, this.body)
  }
  get open() { try { return this.h.store()?.getItem(OPEN) === '1' } catch { return this.opened } }
  private opened = false
  private setOpen(on: boolean) { this.opened = on; try { this.h.store()?.setItem(OPEN, on ? '1' : '0') } catch { /* this visit only */ } }
  toggle(on = !this.open) { this.setOpen(on); this.render(); if (on) this.inp.focus() }
  /** The project that is open: its readings. */
  use(board: string, scope: string) { this.readings = new Readings(board, this.h.store(), scope); this.round = null; this.done = ''; this.shown = ''; this.last = null; this.inp.value = '' }
  /** What a pin's row shows. */
  short(ref: string, pin: string) { return this.readings?.short(ref, pin) ?? '' }

  private pick(id: string) {
    const m = this.h.model(), p = this.h.part(), d = this.h.pin(); this.done = ''
    this.round = !m ? null : id === 'supply' ? supplyRound(m, this.h.side()) : id === 'part' && p ? partRound(m, p) : id === 'bus' && d ? busRound(m, d) : null
    if (this.round && !(d && this.round.pins.includes(d) && !this.readings!.get(d.part.ref, d.n, this.kind))) this.next(null)
    else this.render()
    this.inp.focus()
  }
  private next(from: PadM | null = this.h.pin()) {
    const m = this.h.model(), p = this.h.part(); if (!m || !this.readings) return
    const r = this.round ?? (p ? partRound(m, p) : supplyRound(m, this.h.side())), d = nextPin(r, from, this.readings, this.kind)
    this.done = d ? '' : `${r.title}: all ${r.pins.length} measured.`
    if (d && d !== this.h.pin()) this.h.go(d); else this.render()
    if (this.done) this.h.say(this.done)
    this.inp.focus()
  }
  private keep() {
    const d = this.h.pin(), rs = this.readings; if (!rs) return
    if (!d) { this.err.textContent = 'Click what you are measuring first.'; return }
    const s = this.live?.s, v: Value | undefined = this.inp.value.trim() ? parseReading(this.inp.value, this.kind) : s?.kind ? s.v : undefined
    if (v === undefined) { this.err.textContent = this.kind === 'r' ? 'Type a reading, such as 330, 4.7k or OL.' : 'Type a reading, such as 4.98 or OL.'; this.inp.select(); return }
    rs.set(d.part.ref, d.n, this.kind, v); this.inp.value = ''; this.err.textContent = ''; this.steady.reset(); this.last = { d, k: this.kind }
    this.h.say(`Saved ${readingText(v, this.kind)} on ${d.part.ref} ${d.n}.`); this.h.changed()
    if (this.round) this.next(d)
  }
  private async connect() {
    if (this.live) { this.live.c.stop(); this.live = null; this.render(); return }
    const p = meters().find(x => x.available()); if (!p) return
    try {
      const c = await p.connect(s => {
        if (!this.live) return
        this.live.s = s; const was = this.live.steady; this.live.steady = this.steady.feed(s, performance.now())
        if (s.kind && s.kind !== this.kind) { this.kind = s.kind; this.render() } else this.drawLive()
        if (this.live.steady && !was) this.h.say('Steady.')
      }, () => { this.live = null; this.err.textContent = 'The meter is no longer connected.'; this.render() })
      this.live = { c, s: null, steady: false }; this.render()
    } catch { this.err.textContent = `Could not connect. ${p.how}` }
  }
  private drawLive() {
    const s = this.live?.s; this.inp.placeholder = s?.kind ? readingText(s.v, s.kind) : '– – –'
    this.inp.classList.toggle('steady', !!this.live?.steady)
  }
  render() {
    const m = this.h.model(), on = this.open, d = this.h.pin(), rs = this.readings; this.body.hidden = !on; this.bar.setAttribute('aria-expanded', String(on))
    const n = rs?.count ?? 0; this.bar.replaceChildren(el('span', '', 'Meter'), el('span', 'sd', n ? `${n} reading${n === 1 ? '' : 's'}` : on ? '' : 'type a reading'), el('span', 'mta', on ? '▾' : '▴'))
    if (!on || !m || !rs) return
    const k = this.kind; for (const b of this.kinds.querySelectorAll('button')) b.setAttribute('aria-pressed', String(b.dataset.k === k))
    const at = d ? `${d.part.ref}.${d.n}|${k}` : ''; if (at !== this.shown) { this.shown = at; this.err.textContent = ''; this.inp.value = '' }
    // which pins: the round being walked stays in the list when the open part changes
    const p = this.h.part(), bus = d ? busPins(m, d) : [], o: [string, string][] = [['', `The ${m.pin} I click`], ['supply', 'Supplies']]
    if (this.round?.id === 'part') o.push(['part', this.round.title]); else if (p) o.push(['part', `${pinsTitle(m)} of ${p.ref}`])
    if (this.round?.id === 'bus') o.push(['bus', this.round.title]); else if (bus.length) o.push(['bus', `${busName(m, bus)} on ${d!.part.ref}`])
    this.rounds.replaceChildren(...o.map(([v, t]) => new Option(t, v))); this.rounds.value = this.round?.id ?? ''
    // where, and what it should be
    const left = this.round ? this.round.pins.filter(q => !rs.get(q.part.ref, q.n, k)).length : 0
    this.where.replaceChildren(...d ? [el('b', '', `${d.part.ref} ${pinLabel(m, d.n).toLowerCase()}`), ' ', d.net < 0 ? 'no known connection' : netText(m.data, d.net)] : [el('span', 'sd', `Click a ${m.pin} to measure it.`)])
    if (this.round) this.where.append(el('span', 'sd mtl', this.done || `${left} of ${this.round.pins.length} left`))
    const x = d && d.net >= 0 ? voltsOn(m, d.net) : undefined
    this.exp.textContent = !d ? '' : k !== 'v' ? '' : x ? `Expected ${voltShort(x)}` : 'This board\'s data does not tell what to expect here.'; this.exp.title = x && k === 'v' ? `${voltWhy(x)}. ${VOLT_NOTE}` : ''
    const r = d ? rs.get(d.part.ref, d.n, k) : undefined, l = !r && this.round && this.last?.k === k ? this.last.d : null, lr = l ? rs.get(l.part.ref, l.n, k) : undefined
    const t = r ?? lr, c = t && k === 'v' ? against(r ? x : l!.net >= 0 ? voltsOn(m, l!.net) : undefined, t.v) : null
    this.got.replaceChildren(); this.got.classList.toggle('warn', !!c && !c.near)
    if (t) this.got.append(r ? 'Measured ' : `${l!.part.ref}.${l!.n}${l!.net >= 0 ? ' ' + netText(m.data, l!.net) : ''}: `, el('b', '', readingText(t.v, k)), c ? `, ${c.text}` : '')
    // the reading of this bus that stands apart
    const like = bus.flatMap(q => { const y = rs.get(q.part.ref, q.n, k); return y ? [{ at: q, v: y.v }] : [] }), odd = oddOnes(like, k)
    this.odd.replaceChildren()
    if (odd.length) {
      this.odd.append(`Stands apart from the rest of ${busName(m, bus)}: `)
      odd.forEach((y, i) => { const b = el('button', 'lnk', `${netText(m.data, y.at.net)} ${readingText(y.v, k)}`); b.onclick = () => this.h.go(y.at); this.odd.append(i ? ', ' : '', b) })
      this.odd.append(`. Most read about ${readingText(odd[0].usual, k)}.`)
    } else if (bus.length && like.length >= 4) this.odd.append(`${like.length} of ${bus.length} measured on ${busName(m, bus)}: none stands apart.`)
    this.clr.disabled = !r; this.save.disabled = !d; this.inp.disabled = !d; this.how.textContent = KIND_HOW[k] + (rs.saved ? '' : ' This browser does not keep readings: save the project to a file.')
    this.link.hidden = !meters().some(q => q.available()); this.link.textContent = this.live ? `Disconnect ${this.live.c.name}` : 'Connect a meter'
    this.drawLive()
  }
}
