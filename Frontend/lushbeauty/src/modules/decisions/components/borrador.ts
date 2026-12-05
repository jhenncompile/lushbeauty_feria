import type { Criterio, Escenario, EscenarioEntrada } from '../api/decisiones'
import { aFraccion, aImporte, aPorcentaje, CRITERIOS } from '../presentacion'

export interface Borrador {
  nombre: string
  precio: string
  descuento: string
  comision: string
  base: EscenarioEntrada['base_comision']
  materiales: string
  cantidad: string
  contribucion: string
  liquidez: string
  riesgo: string
  facilidad: string
  porQue: Partial<Record<Criterio, string>>
}

export const vacio = (nombre = ''): Borrador => ({
  nombre, precio: '', descuento: '0', comision: '', base: 'PRECIO_LISTA', materiales: '', cantidad: '',
  contribucion: '', liquidez: '', riesgo: '', facilidad: '', porQue: {},
})

export const borradorDe = (e: Escenario): Borrador => ({
  nombre: e.nombre, precio: e.precio_lista, descuento: aPorcentaje(e.tasa_descuento),
  comision: aPorcentaje(e.tasa_comision), base: e.base_comision, materiales: e.costo_materiales ?? '',
  cantidad: String(e.cantidad_supuesta),
  contribucion: String(Number(e.puntaje_contribucion)), liquidez: String(Number(e.puntaje_liquidez)),
  riesgo: String(Number(e.puntaje_riesgo)), facilidad: String(Number(e.puntaje_facilidad)),
  porQue: { ...e.justificaciones },
})

const puntajeValido = (texto: string) => /^[1-5]([.,]\d{1,2})?$/.test(texto) && Number(texto.replace(',', '.')) <= 5

/** null si algún dato no es válido. Materiales vacío = no se conoce. */
export function aEntrada(b: Borrador): EscenarioEntrada | null {
  const precio = aImporte(b.precio)
  const descuento = aFraccion(b.descuento)
  const comision = aFraccion(b.comision)
  const materiales = b.materiales.trim() ? aImporte(b.materiales) : null
  const puntajes = CRITERIOS.map(([criterio]) => b[criterio].trim())
  if (!b.nombre.trim() || precio === null || descuento === null || comision === null) return null
  if ((b.materiales.trim() && materiales === null) || !/^\d{1,6}$/.test(b.cantidad.trim())) return null
  if (!puntajes.every(puntajeValido)) return null
  const [contribucion, liquidez, riesgo, facilidad] = puntajes.map((p) => p.replace(',', '.'))
  const justificaciones = Object.fromEntries(
    CRITERIOS.map(([criterio]) => [criterio, b.porQue[criterio]?.trim() ?? '']).filter(([, texto]) => texto),
  )
  return {
    nombre: b.nombre.trim(), precio_lista: precio, tasa_descuento: descuento, tasa_comision: comision,
    base_comision: b.base, costo_materiales: materiales, cantidad_supuesta: Number(b.cantidad),
    puntaje_contribucion: contribucion, puntaje_liquidez: liquidez, puntaje_riesgo: riesgo,
    puntaje_facilidad: facilidad,
    ...(Object.keys(justificaciones).length && { justificaciones }),
  }
}

export const MENSAJE_ESCENARIO =
  'Revise cada escenario: nombre, precio, porcentajes de 0 a 100, cantidad entera y puntajes de 1 a 5.'
