import { toCents } from '../../../shared/money'
import type { ExpectedByMethod } from '../domain/reconcile'

export class CajaError extends Error {
  readonly status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

interface ResumenApi { dia: string; por_metodo: Record<string, string> }
export interface CierreApi {
  id: string
  fecha: string
  metodo: string
  esperado: string
  declarado: string
  diferencia: string
  estado: 'CUADRA' | 'FALTA' | 'SOBRA'
  justificacion: string | null
  aprobado: boolean
  aprobado_en: string | null
}

export const LABEL: Record<string, string> = { EFECTIVO: 'Efectivo', QR: 'QR', TRANSFERENCIA: 'Transferencia', TARJETA: 'Tarjeta' }
const CODE: Record<string, string> = Object.fromEntries(Object.entries(LABEL).map(([code, label]) => [label, code]))

async function request<T>(path: string, token: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, { ...init, cache: 'no-store', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` } })
  } catch {
    throw new CajaError(0, 'No hay conexión con el servidor.')
  }
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as { detail?: string }
    throw new CajaError(response.status, body.detail ?? 'El servidor no pudo atender la solicitud.')
  }
  return (await response.json()) as T
}

const calendarioCaja = new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/La_Paz', dateStyle: 'short' })

export const isoDay = (date: Date) => calendarioCaja.format(date)
export const fechaCierre = (day: string) => day.split('-').reverse().join('/')
export const fechaAprobacion = new Intl.DateTimeFormat('es-BO', {
  timeZone: 'America/La_Paz', dateStyle: 'short', timeStyle: 'short',
})

export async function expectedFor(token: string, day: string): Promise<ExpectedByMethod[]> {
  const days = await request<ResumenApi[]>(`/api/v1/caja/resumen/?desde=${day}&hasta=${day}`, token)
  const byMethod = days.find((d) => d.dia === day)?.por_metodo ?? {}
  return Object.keys(LABEL)
    .map((code) => ({ code, cents: toCents(byMethod[code] ?? '0') }))
    .map((item) => ({ method: LABEL[item.code], cents: item.cents }))
}

export const listCierres = (token: string) => request<CierreApi[]>('/api/v1/caja/cierres/', token)

export function postCierre(
  token: string,
  day: string,
  declarations: Array<{ method: string; cents: number; justification?: string }>,
) {
  const money = (cents: number) => `${Math.trunc(cents / 100)}.${String(Math.abs(cents % 100)).padStart(2, '0')}`
  return request<CierreApi[]>('/api/v1/caja/cierres/', token, {
    method: 'POST',
    body: JSON.stringify({
      fecha: day,
      declaraciones: declarations.map((d) => ({
        metodo: CODE[d.method],
        declarado: money(d.cents),
        ...(d.justification ? { justificacion: d.justification } : {}),
      })),
    }),
  })
}

export const aprobarCierre = (token: string, id: string) =>
  request<CierreApi>(`/api/v1/caja/cierres/${encodeURIComponent(id)}/aprobar/`, token, { method: 'POST' })
