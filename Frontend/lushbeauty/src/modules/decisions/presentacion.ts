import { formatBs, parseAmountToCents, toCents } from '../../shared/money'
import type { Criterio, Estado, Tipo } from './api/decisiones'

export const bs = (monto: string | null) => (monto === null ? 'Evidencia insuficiente' : formatBs(toCents(monto)))

/** «0.4000» → «40 %»; «0.5556» → «55,56 %». */
export const porcentaje = (fraccion: string) => `${aPorcentaje(fraccion).replace('.', ',')} %`

export const aPorcentaje = (fraccion: string) => String(Math.round(Number(fraccion) * 10000) / 100)

/** «75» o «12,5» (por ciento) → «0.7500»; null si no está entre 0 y 100. */
export function aFraccion(texto: string): string | null {
  const puntosBasicos = parseAmountToCents(texto)
  return puntosBasicos === null || puntosBasicos > 10000 ? null : (puntosBasicos / 10000).toFixed(4)
}

/** «20,5» → «20.50»; null si no es un importe. */
export function aImporte(texto: string): string | null {
  const centavos = parseAmountToCents(texto)
  return centavos === null ? null : `${Math.floor(centavos / 100)}.${String(centavos % 100).padStart(2, '0')}`
}

export const ESTADOS: Record<Estado, string> = {
  EN_ANALISIS: 'En análisis',
  APROBADA: 'Aprobada',
  RECHAZADA: 'Rechazada',
  REVISADA: 'Revisada',
}
export const TIPOS: Record<Tipo, string> = { DESCUENTO: 'Descuento', PRECIO: 'Precio', COMISION: 'Comisión' }
export const CRITERIOS: Array<[Criterio, string]> = [
  ['contribucion', 'Contribución'],
  ['liquidez', 'Liquidez'],
  ['riesgo', 'Riesgo'],
  ['facilidad', 'Facilidad'],
]

export const fecha = (dia: string | null) => (dia ? dia.split('-').reverse().join('/') : '—')
export const hoy = () => new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/La_Paz', dateStyle: 'short' }).format(new Date())
