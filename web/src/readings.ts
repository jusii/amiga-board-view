/* Meter readings of one board, kept in this browser with the project: what the person measured, never part of the board
   data. And what the board's own data can say about them: which pins to measure in order, and which reading of a bus
   stands apart. Nothing here says that a part is faulty. Pure: no DOM. */
import { pinsTitle, type Model, type PadM, type PartM } from './model'
import { displayName, generated } from './names'
import type { KV } from './notes'
import { natural } from './search'
import { voltsOn, type Volts } from './volts'

/** v: volts, power on. d: diode mode, in volts. r: resistance to ground, in ohms. The last two with the power off. */
export type Kind = 'v' | 'd' | 'r'
export const KINDS: Kind[] = ['v', 'd', 'r']
export const KIND_NAME: Record<Kind, string> = { v: 'Volts', d: 'Diode', r: 'Ohms' }
export const KIND_HOW: Record<Kind, string> = {
  v: 'Power on. Black probe on ground, red on the point.',
  d: 'Power off. Red probe on ground, black on the point.',
  r: 'Power off. One probe on ground, the other on the point.',
}
/** A value, or null for OL (over the meter's range: open). */
export type Value = number | null
export interface Reading { v: Value; t: number }
/** "U5.20|v": [value, when]. 'gone' is a reading taken away, kept so that another tab does not bring it back. */
export type ReadingSet = Record<string, [v: Value | 'gone', t: number]>

const MAX = 20_000, UNSAFE = new Set(['__proto__', 'constructor', 'prototype'])
export const readingsKey = (board: string, scope: string) => 'abv-readings:' + board + (scope ? '@' + scope : '')
const at = (ref: string, pin: string, k: Kind) => `${ref}.${pin}|${k}`

/** What was typed, in volts or ohms: "4.98", "4,98", "330m", "4k7", "1.2M", "512" in diode mode (mV), "OL". undefined: not a reading. */
export function parseReading(text: string, k: Kind): Value | undefined {
  const s = text.trim().replace(',', '.').replace(/\s*(V|ohms?|Ω|R)$/i, '').trim()
  if (/^(O\.?L\.?|open|1\.?---?)$/i.test(s)) return null
  let m = /^(\d+)([kKM])(\d+)$/.exec(s); if (m && k === 'r') return +`${m[1]}.${m[3]}` * (m[2] === 'M' ? 1e6 : 1e3)
  m = /^([+-]?(?:\d+\.?\d*|\.\d+))\s*([mkKM])?$/.exec(s); if (!m) return undefined
  if (m[2] && (k === 'r' ? m[2] === 'm' : m[2] !== 'm')) return undefined   // no kilovolts on a computer board; a stray m on ohms is likelier M
  const v = +m[1] * (m[2] === 'm' ? 1e-3 : m[2] === 'M' ? 1e6 : m[2] ? 1e3 : 1)
  if (k !== 'v' && v < 0) return undefined
  return k === 'd' && !m[2] && v > 10 ? v / 1000 : v
}
const num = (v: number, d: number) => String(+v.toFixed(d))
export function readingText(v: Value, k: Kind): string {
  if (v === null) return 'OL'
  if (k !== 'r') return `${num(v, 3)} V`
  return v >= 1e6 ? `${num(v / 1e6, 2)} MΩ` : v >= 1e3 ? `${num(v / 1e3, 2)} kΩ` : `${num(v, 1)} Ω`
}

/** Readings that are well formed, and no more than MAX of them: from storage or an opened file. */
export function readReadings(v: unknown): ReadingSet {
  const out: ReadingSet = {}; if (!v || typeof v !== 'object' || Array.isArray(v)) return out
  let n = 0
  for (const [k, x] of Object.entries(v)) {
    if (n >= MAX) break
    if (k.length > 100 || UNSAFE.has(k) || !/^.+\..+\|[vdr]$/.test(k) || !Array.isArray(x) || !Number.isFinite(x[1])) continue
    if (x[0] !== null && x[0] !== 'gone' && !Number.isFinite(x[0])) continue
    out[k] = [x[0], x[1]]; n++
  }
  return out
}

export class Readings {
  private at: ReadingSet = {}
  saved: boolean
  constructor(readonly board: string, private kv: KV | null, readonly scope = '', private now: () => number = Date.now) { this.saved = !!kv; this.reload() }
  get key() { return readingsKey(this.board, this.scope) }
  /** Take in what is stored: another tab may have saved since. The later of two wins. */
  reload() {
    let s: ReadingSet = {}
    try { const t = this.kv?.getItem(this.key); if (t) s = readReadings(JSON.parse(t)?.at) } catch { /* not readable: ours stays */ }
    for (const [k, x] of Object.entries(s)) if (!this.at[k] || x[1] > this.at[k][1]) this.at[k] = x
  }
  private put(k: string, v: Value | 'gone') {
    this.reload(); this.at[k] = [v, Math.max(this.now(), (this.at[k]?.[1] ?? 0) + 1)]
    try { this.kv?.setItem(this.key, JSON.stringify({ format: 1, board: this.board, at: this.at })) } catch { this.saved = false }
  }
  set(ref: string, pin: string, k: Kind, v: Value) { this.put(at(ref, pin, k), v) }
  clear(ref: string, pin: string, k: Kind) { if (this.get(ref, pin, k)) this.put(at(ref, pin, k), 'gone') }
  get(ref: string, pin: string, k: Kind): Reading | undefined { const x = this.at[at(ref, pin, k)]; return x && x[0] !== 'gone' ? { v: x[0], t: x[1] } : undefined }
  /** All of a pin's readings, in a few words: "4.98 V, 320 Ω". */
  short(ref: string, pin: string): string {
    return KINDS.flatMap(k => { const r = this.get(ref, pin, k); return r ? [readingText(r.v, k) + (k === 'd' ? ' diode' : '')] : [] }).join(', ')
  }
  get count() { return Object.values(this.at).filter(x => x[0] !== 'gone').length }
}

/** How a voltage compares with what the board tells. near: within 5 %. null where there is nothing to compare with. */
export function against(x: Volts | undefined, v: Value): { near: boolean; text: string } | null {
  if (!x || v === null || x.kind === 'idle') return null   // idle: other parts may rightly hold it elsewhere
  const off = v - x.v, near = Math.abs(off) <= Math.max(0.05 * Math.abs(x.v), 0.05)
  if (near) return { near, text: 'as expected' }
  const by = readingText(Math.abs(off), 'v')
  return { near, text: `${by} ${off > 0 ? 'above' : 'below'} what is expected` }
}

const nameOf = (m: Model, n: number) => displayName(m.data, n) ?? m.data.nets[n]
/** "DRD_12" -> ["DRD_", 12, ""]. Not a tool-made name, nor one with no letters. */
function numbered(m: Model, n: number): [string, number, string] | null {
  const s = nameOf(m, n); if (n < 0 || generated(s)) return null
  const x = /^(.*?[A-Za-z_(][^0-9]*)(\d+)(\D*)$/.exec(s); return x ? [x[1].toUpperCase(), +x[2], x[3].toUpperCase()] : null
}
const power = (m: Model) => new Set([...m.data.power ?? [], ...m.data.plane_nets ?? []])
/** The pins of this pin's part on the same bus: D0, D1, D2... by their numbered names, in order. Empty under four. */
export function busPins(m: Model, d: PadM): PadM[] {
  const a = numbered(m, d.net), pw = power(m); if (!a || pw.has(d.net)) return []
  const by = new Map<number, [number, PadM]>()
  for (const q of d.part.pads) { const b = numbered(m, q.net); if (b && !pw.has(q.net) && b[0] === a[0] && b[2] === a[2] && !by.has(q.net)) by.set(q.net, [b[1], q]) }
  return by.size < 4 ? [] : [...by.values()].sort((x, y) => x[0] - y[0]).map(x => x[1])
}
/** The bus's name: "D0 to D15". */
export const busName = (m: Model, ps: PadM[]) => ps.length ? `${nameOf(m, ps[0].net)} to ${nameOf(m, ps[ps.length - 1].net)}` : ''

/** Which of some like readings stand apart. Only with four or more, and only where more than half agree with each other. */
export function oddOnes<T>(xs: { at: T; v: Value }[], k: Kind): { at: T; v: Value; usual: Value }[] {
  if (xs.length < 4) return []
  const s = [...xs].sort((a, b) => (a.v ?? Infinity) - (b.v ?? Infinity)), mid = s[(s.length - 1) >> 1].v
  const floor = k === 'r' ? 5 : 0.05
  const like = (v: Value) => mid === null || v === null ? v === mid : Math.abs(v - mid) <= Math.max(0.2 * Math.abs(mid), floor)
  const odd = xs.filter(x => !like(x.v))
  return odd.length * 2 < xs.length ? odd.map(x => ({ ...x, usual: mid })) : []
}

/** Pins to measure one after the other. */
export interface Round { id: 'supply' | 'part' | 'bus'; title: string; pins: PadM[] }
const big = (d: PadM) => d.w * d.h
/** Where to put a probe for a supply: a capacitor's pad on this side first, then the largest pad. */
function spot(ps: PadM[], side: 0 | 1): PadM {
  const reach = (d: PadM) => d.L === 2 || d.L === side ? 0 : 1, c = (d: PadM) => /^C\d/i.test(d.part.ref) ? 0 : 1
  return [...ps].sort((a, b) => reach(a) - reach(b) || c(a) - c(b) || big(b) - big(a) || natural(a.part.ref, b.part.ref) || natural(a.n, b.n))[0]
}
/** Every supply of the board that is not ground, the one on most pins first. */
export function supplyRound(m: Model, side: 0 | 1): Round {
  const ns = [...Array(m.nets.length).keys()].filter(n => { const v = voltsOn(m, n); return m.nets[n].pins.length > 1 && (v ? v.kind === 'supply' && v.v !== 0 : power(m).has(n) && !/GND|GROUND/i.test(nameOf(m, n))) })
  return { id: 'supply', title: 'Supplies', pins: ns.sort((a, b) => m.nets[b].pins.length - m.nets[a].pins.length).map(n => spot(m.nets[n].pins, side)) }
}
/** A part's pins in order, without ground and each signal once. Pins with no known signal stay: measuring is how to learn. */
export function partRound(m: Model, p: PartM): Round {
  const seen = new Set<number>()
  return { id: 'part', title: `${pinsTitle(m)} of ${p.ref}`, pins: [...p.pads].sort((a, b) => natural(a.n, b.n)).filter(d => {
    if (!d.n) return false; if (d.net < 0) return true
    if (seen.has(d.net) || voltsOn(m, d.net)?.v === 0) return false
    seen.add(d.net); return true
  }) }
}
export function busRound(m: Model, d: PadM): Round | null { const ps = busPins(m, d); return ps.length ? { id: 'bus', title: `${busName(m, ps)} on ${d.part.ref}`, pins: ps } : null }
/** The next pin of a round with no reading of this kind, after the one just measured and then from the start; null when all are done. */
export function nextPin(r: Round, from: PadM | null, rs: Readings, k: Kind): PadM | null {
  const i = from ? r.pins.findIndex(d => d === from || (d.part === from.part && d.n === from.n)) : -1, n = r.pins.length
  for (let j = 1; j <= n; j++) { const d = r.pins[(i + j + n) % n]; if (!rs.get(d.part.ref, d.n, k)) return d }
  return null
}
