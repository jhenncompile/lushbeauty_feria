import { toCents } from '../../../shared/money'
import type { PaymentMethod, SaleRow, SaleStatus } from '../types'

/** Forma de `venta_salida` del backend (`apps/sales/api/serializers.py`). Los importes llegan como texto decimal. */
interface VentaApi {
  id: string
  estado: 'PENDIENTE' | 'CONFIRMADA' | 'REQUIERE_REVISION' | 'ANULADA'
  fecha_servicio: string
  lineas: Array<{
    servicio_id: string
    especialista_id: string
    cantidad: number
    precio_lista: string
    descuento: string
    motivo_descuento: string | null
    importe_cobrado: string
    comision: string | null
    propina?: string
    metodo_propina?: string | null
  }>
  pagos: Array<{ metodo: string; monto: string }>
}

export const PAYMENT_LABELS = { EFECTIVO: 'Efectivo', QR: 'QR', TRANSFERENCIA: 'Transferencia', TARJETA: 'Tarjeta' } as const
export type PaymentCode = keyof typeof PAYMENT_LABELS

export interface VentaEntrada {
  uuid_cliente: string
  cliente_id: string | null
  origen?: 'WEB' | 'PWA_OFFLINE'
  fecha_servicio?: string
  lineas: Array<{
    servicio_id: string
    especialista_id: string
    cantidad: number
    precio_lista_esperado?: string
    descuento: string
    motivo_descuento: string | null
    propina?: string
    metodo_propina?: PaymentCode
  }>
  pagos: Array<{ metodo: PaymentCode; monto: string }>
}

export class VentasError extends Error {
  readonly status: number
  readonly code?: string
  constructor(status: number, message: string, readonlyCode?: string) {
    super(message)
    this.status = status
    this.code = readonlyCode
  }
}

const METHOD_BY_CODE: Partial<Record<string, PaymentMethod>> = PAYMENT_LABELS
const STATUS_BY_CODE: Record<VentaApi['estado'], SaleStatus> = {
  PENDIENTE: 'revision',
  CONFIRMADA: 'confirmada',
  REQUIERE_REVISION: 'revision',
  ANULADA: 'anulada',
}

const dayFormat = new Intl.DateTimeFormat('es-BO', { day: 'numeric', month: 'short' })
const fullFormat = new Intl.DateTimeFormat('es-BO', { day: 'numeric', month: 'short', year: 'numeric' })

/**
 * Una venta del API puede traer varias líneas; la tabla muestra una fila por venta con sus totales.
 * Los nombres de servicio y especialista se resuelven con los catálogos (por ID); si no están, se muestra «Servicio».
 */
export function toSaleRow(
  venta: VentaApi,
  names: { service: (id: string) => string | undefined; specialist: (id: string) => string | undefined },
): SaleRow {
  const first = venta.lineas[0]
  const date = new Date(venta.fecha_servicio)
  const extra = venta.lineas.length - 1
  const service = names.service(first.servicio_id) ?? 'Servicio'
  const lines = venta.lineas.map((line) => ({
    serviceName: names.service(line.servicio_id) ?? 'Servicio',
    specialistName: names.specialist(line.especialista_id) ?? 'Especialista',
    quantity: line.cantidad,
    unitCents: toCents(line.precio_lista),
    discountCents: toCents(line.descuento),
    discountReason: line.motivo_descuento,
    chargedCents: toCents(line.importe_cobrado),
    commissionCents: line.comision === null ? null : toCents(line.comision),
    tipCents: line.propina ? toCents(line.propina) : 0,
    tipMethod: line.metodo_propina ? METHOD_BY_CODE[line.metodo_propina] : undefined,
  }))
  return {
    id: venta.id,
    date: dayFormat.format(date).replace('.', ''),
    serviceName: extra > 0 ? `${service} (+${extra})` : service,
    specialistName: names.specialist(first.especialista_id) ?? 'Especialista',
    method: venta.pagos.length === 1 ? (METHOD_BY_CODE[venta.pagos[0].metodo] ?? null) : null,
    listCents: lines.reduce((sum, line) => sum + line.unitCents * line.quantity, 0),
    discountCents: lines.reduce((sum, line) => sum + line.discountCents, 0),
    discountReason: venta.lineas.find((l) => l.motivo_descuento)?.motivo_descuento ?? null,
    status: STATUS_BY_CODE[venta.estado],
    registeredAt: fullFormat.format(date).replace(/\./g, ''),
    detail: {
      lines,
      payments: venta.pagos.map((p) => ({ method: METHOD_BY_CODE[p.metodo] ?? p.metodo, cents: toCents(p.monto) })),
      chargedCents: lines.reduce((sum, line) => sum + line.chargedCents, 0),
      commissionCents: lines.some((line) => line.commissionCents === null)
        ? null
        : lines.reduce((sum, line) => sum + (line.commissionCents ?? 0), 0),
    },
  }
}

async function request<T>(path: string, token: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, {
      ...init,
      cache: 'no-store',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}`, ...init?.headers },
    })
  } catch {
    throw new VentasError(0, 'No hay conexión con el servidor.')
  }
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as { detail?: string; codigo?: string }
    throw new VentasError(response.status, body.detail ?? 'El servidor no pudo atender la solicitud.', body.codigo)
  }
  return (await response.json()) as T
}

export const listVentas = (token: string) => request<VentaApi[]>('/api/v1/ventas/', token)

export const registrarVenta = (token: string, venta: VentaEntrada, signal?: AbortSignal) =>
  request<VentaApi>('/api/v1/ventas/', token, { method: 'POST', body: JSON.stringify(venta), signal })

export const anularVenta = (token: string, id: string, motivo: string) =>
  request<VentaApi>(`/api/v1/ventas/${id}/anular/`, token, { method: 'POST', body: JSON.stringify({ motivo }) })

interface NamedItem { id: string; nombre: string }
export interface ServicioApi extends NamedItem { activo: boolean; precio_lista: string }
export interface EspecialistaApi extends NamedItem { activo: boolean }
export const listServiceNames = (token: string) => request<ServicioApi[]>('/api/v1/servicios/', token)
export const listSpecialistNames = (token: string, own = false) =>
  request<EspecialistaApi[]>(`/api/v1/especialistas/${own ? '?propia=true' : ''}`, token)
export const listClientes = (token: string) => request<NamedItem[]>('/api/v1/clientes/', token)
export type { VentaApi }
