/* The slot for meters that can send their reading to the page. A plugin knows its meter and nothing of boards: it sends
   samples, the meter block (meterui.ts) shows them, and the person saves one. None ships yet; typing always works. */
import type { Kind, Value } from './readings'

/** One sample. kind: null when the meter is set to something the block has no use for (current, temperature). v in volts or ohms; null is OL. */
export interface Sample { kind: Kind | null; v: Value; hold?: boolean }
export interface Connected { /** What the meter calls itself. */ name: string; stop(): void }
export interface MeterPlugin {
  id: string; name: string
  /** How to get the meter ready, in one line. */
  how: string
  /** Whether this browser can reach it (Web Bluetooth, Web Serial or WebHID). */
  available(): boolean
  /** Called from a click, as browsers ask for one. on: each sample. gone: the link was lost. */
  connect(on: (s: Sample) => void, gone: () => void): Promise<Connected>
}
const list: MeterPlugin[] = []
export function addMeter(p: MeterPlugin) { const i = list.findIndex(x => x.id === p.id); if (i < 0) list.push(p); else list[i] = p }
export const meters = (): readonly MeterPlugin[] => list

/** Tells when samples have settled: three or more over half a second that stay within 1 % or 5 mV (half an ohm). */
export class Steady {
  private run: { v: Value; t: number }[] = []; private kind: Kind | null = null
  feed(s: Sample, t: number): boolean {
    const tol = (v: number) => Math.max(0.01 * Math.abs(v), s.kind === 'r' ? 0.5 : 0.005), a = this.run[0]
    const same = a && s.kind === this.kind && (a.v === null || s.v === null ? a.v === s.v : Math.abs(a.v - s.v) <= tol(a.v))
    if (!same) this.run = []
    this.kind = s.kind; this.run.push({ v: s.v, t })
    return s.kind !== null && this.run.length >= 3 && t - this.run[0].t >= 500
  }
  reset() { this.run = [] }
}
