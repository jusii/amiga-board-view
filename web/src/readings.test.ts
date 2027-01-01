import { describe, expect, it } from 'vitest'
import { existsSync, readFileSync } from 'node:fs'
import { buildModel, type Model, type PadM } from './model'
import { Steady, addMeter, meters } from './meters'
import { Readings, against, busName, busPins, nextPin, oddOnes, parseReading, partRound, readReadings, readingText, supplyRound, busRound, type Kind } from './readings'

const mem = () => { const m = new Map<string, string>(); return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v) } }
const pad = (n: string, net: number, x = 0): any => [n, x, 0, 50, 50, 0, 0, 0, net]
const nets = ['GND', '+5V', 'D0', 'D1', 'D2', 'D10', 'Net-(U1-Pad9)', '_RST']
const m: Model = buildModel({ id: 'fx', nets, power: [0, 1], vias: [], outline: [], tracks: [], parts: [
  ['U1', '', 0, [pad('1', 2), pad('2', 3), pad('3', 5), pad('4', 4), pad('5', 0), pad('6', 1), pad('7', 7), pad('8', -1), pad('9', 6), pad('10', 2)], []],
  ['C1', '100nF', 0, [pad('1', 1), pad('2', 0)], []], ['U2', '', 0, [pad('1', 2), pad('2', 3), pad('3', 1), pad('4', 0)], []],
] } as any)
const P = (ref: string, n: string): PadM => m.parts.find(p => p.ref === ref)!.pads.find(d => d.n === n)!

describe('what was typed', () => {
  it.each<[string, Kind, number | null | undefined]>([
    ['4.98', 'v', 4.98], ['4,98 V', 'v', 4.98], ['-12.1', 'v', -12.1], ['330m', 'v', 0.33], ['5k', 'v', undefined], ['', 'v', undefined], ['five', 'v', undefined],
    ['0.512', 'd', 0.512], ['512', 'd', 0.512], ['OL', 'd', null], ['-1', 'd', undefined], ['.5', 'd', 0.5],
    ['330', 'r', 330], ['4k7', 'r', 4700], ['4.7k', 'r', 4700], ['1.2M', 'r', 1.2e6], ['68 ohm', 'r', 68], ['ol', 'r', null], ['5m', 'r', undefined], ['1e5', 'r', undefined],
  ])('%s as %s', (t, k, v) => { const r = parseReading(t, k); if (typeof v === 'number') expect(r).toBeCloseTo(v, 6); else expect(r).toBe(v) })
  it('is shown back in the same units', () => {
    expect([readingText(4.98, 'v'), readingText(null, 'r'), readingText(4700, 'r'), readingText(1.2e6, 'r'), readingText(0.4, 'r')]).toEqual(['4.98 V', 'OL', '4.7 kΩ', '1.2 MΩ', '0.4 Ω'])
  })
})
describe('kept readings', () => {
  it('are per pin and kind, survive a reload, and a cleared one does not come back from another tab', () => {
    const kv = mem(); let t = 1; const a = new Readings('fx', kv, '', () => t++), b = new Readings('fx', kv, '', () => t++)
    a.set('U1', '1', 'v', 4.98); a.set('U1', '1', 'r', null); b.reload()
    expect(b.get('U1', '1', 'v')?.v).toBe(4.98); expect(b.get('U1', '1', 'd')).toBeUndefined(); expect(b.short('U1', '1')).toBe('4.98 V, OL'); expect(b.count).toBe(2)
    b.clear('U1', '1', 'v'); a.set('U1', '2', 'v', 0); expect(a.get('U1', '1', 'v')).toBeUndefined(); expect(new Readings('fx', kv).count).toBe(2)
  })
  it('projects do not share them, and a full or missing store still works', () => {
    const kv = mem(); new Readings('fx', kv, 'p1').set('U1', '1', 'v', 5); expect(new Readings('fx', kv).count).toBe(0)
    const r = new Readings('fx', { getItem: () => null, setItem: () => { throw new Error('full') } }); r.set('U1', '1', 'v', 5); expect([r.saved, r.count]).toEqual([false, 1])
    expect(new Readings('fx', null).saved).toBe(false)
  })
  it('an opened file is checked field by field', () => {
    expect(readReadings({ 'U1.1|v': [5, 1], 'U1.1|x': [5, 1], 'U1|v': [5, 1], 'U1.2|v': ['5', 1], 'U1.3|r': [null, 2], 'U1.4|d': ['gone', 3], 'U1.5|v': [5] })).toEqual({ 'U1.1|v': [5, 1], 'U1.3|r': [null, 2], 'U1.4|d': ['gone', 3] })
    expect(readReadings(JSON.parse('{"__proto__":[1,1],"a":1}'))).toEqual({}); expect(readReadings([1])).toEqual({})
  })
})
describe('beside what the board tells', () => {
  const v = (x: number, kind: 'supply' | 'idle' = 'supply') => ({ v: x, kind, why: '', others: [] })
  it('says how far off, never that a part is bad', () => {
    expect(against(v(5), 4.9)).toEqual({ near: true, text: 'as expected' }); expect(against(v(5), 3.2)).toEqual({ near: false, text: '1.8 V below what is expected' })
    expect(against(v(-12), -10)).toMatchObject({ near: false, text: '2 V above what is expected' }); expect(against(v(0), 0.02)?.near).toBe(true)
  })
  it('says nothing where others may drive the signal, or nothing is known', () => { expect(against(v(5, 'idle'), 0)).toBeNull(); expect(against(undefined, 5)).toBeNull(); expect(against(v(5), null)).toBeNull() })
})
describe('a bus', () => {
  it('is the numbered signals of one part, in order, each once', () => {
    expect(busPins(m, P('U1', '1')).map(d => d.n)).toEqual(['1', '2', '4', '3']); expect(busName(m, busPins(m, P('U1', '1')))).toBe('D0 to D10')
    for (const n of ['6', '7', '8', '9']) expect(busPins(m, P('U1', n)), n).toEqual([])
    expect(busPins(m, P('U2', '1'))).toEqual([])   // only two of them there
  })
  const x = (...v: (number | null)[]) => v.map((v, i) => ({ at: i, v }))
  it('marks the one that stands apart, and none where the rest do not agree', () => {
    expect(oddOnes(x(0.5, 0.51, 0.49, 0.02), 'd')).toEqual([{ at: 3, v: 0.02, usual: 0.49 }]); expect(oddOnes(x(0.5, 0.51, null, 0.5), 'd').map(o => o.at)).toEqual([2])
    expect(oddOnes(x(0.5, 0.5, 0.02), 'd')).toEqual([]); expect(oddOnes(x(0.1, 0.1, 0.5, 0.5), 'd')).toEqual([]); expect(oddOnes(x(0.5, 0.52, 0.47, 0.55), 'd')).toEqual([])
    expect(oddOnes(x(null, null, null, 300), 'r')).toEqual([{ at: 3, v: 300, usual: null }])
  })
})
describe('rounds', () => {
  it('supplies without ground, at a capacitor', () => { expect(supplyRound(m, 0).pins.map(d => d.part.ref + '.' + d.n)).toEqual(['C1.1']) })
  it("a part's pins: no ground, each signal once, unknown pins kept", () => { expect(partRound(m, P('U1', '1').part).pins.map(d => d.n)).toEqual(['1', '2', '3', '4', '6', '7', '8', '9']) })
  it('goes on to the next pin without a reading, round to the start, and ends', () => {
    const r = busRound(m, P('U1', '1'))!, rs = new Readings('fx', null); rs.set('U1', '2', 'd', 0.5)
    expect(nextPin(r, P('U1', '1'), rs, 'd')!.n).toBe('4'); expect(nextPin(r, P('U1', '3'), rs, 'd')!.n).toBe('1'); expect(nextPin(r, null, rs, 'd')!.n).toBe('1')
    for (const d of r.pins) rs.set('U1', d.n, 'd', 0.5); expect(nextPin(r, P('U1', '1'), rs, 'd')).toBeNull()
  })
  const dir = new URL('../../dist/data/', import.meta.url)
  it.runIf(existsSync(dir))('every real board has supplies to measure, none of them ground', () => {
    for (const b of JSON.parse(readFileSync(new URL('index.json', dir), 'utf8'))) {
      const M = buildModel(JSON.parse(readFileSync(new URL(b.id + '.json', dir), 'utf8'))), r = supplyRound(M, 0)
      for (const d of r.pins) expect(M.data.nets[d.net], b.id).not.toMatch(/^_?A?GND|GROUND/)
      if (!M.data.copper_only) expect(r.pins.length, b.id).toBeGreaterThan(0)
    }
  })
})
describe('the plugin slot', () => {
  it('takes a meter once by its id', () => {
    const p = { id: 'x', name: 'X', how: '', available: () => true, connect: async () => ({ name: 'X', stop() {} }) }
    addMeter(p); addMeter({ ...p, name: 'Y' }); expect(meters().map(x => x.name)).toEqual(['Y'])
  })
  it('knows when a reading has settled', () => {
    const s = new Steady(), v = (v: number | null, t: number, kind: Kind | null = 'v') => s.feed({ kind, v }, t)
    expect([v(1, 0), v(4.9, 200), v(4.91, 400), v(4.9, 600)]).toEqual([false, false, false, false]); expect(v(4.9, 700)).toBe(true)
    expect(v(2, 800)).toBe(false); expect([v(null, 900), v(null, 1200), v(null, 1500)]).toEqual([false, false, true]); expect(v(null, 1600, 'r')).toBe(false)
    s.reset(); expect([v(1, 0, null), v(1, 400, null), v(1, 900, null)]).toEqual([false, false, false])
  })
})
