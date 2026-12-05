export interface Liquidacion {
  id: string
  especialista_id: string
  estado: 'BORRADOR' | 'APROBADA' | 'PAGADA'
  periodo_inicio: string
  periodo_fin: string
  sueldo_fijo: string
  total_comision: string
  total_propina: string
  total_movimientos: string
  neto: string
  excedente: string
}

export interface Detalle extends Liquidacion {
  lineas: Array<{
    linea_id: string
    servicio_id: string
    dia: string
    importe_cobrado: string
    comision: string | null
    propina: string
  }>
  movimientos: Array<{ id: string; fecha: string; tipo: string; monto: string; motivo: string }>
  lineas_sin_comision: number
}

export interface PeriodoEntrada { especialista_id: string; fecha: string }
export interface DeduccionEntrada extends PeriodoEntrada { tipo: string; monto: string; motivo: string }
interface Especialista { id: string; nombre: string; activo: boolean }
interface Servicio { id: string; nombre: string }

const ROOT = '/api/v1/nomina/'
const admin = ROOT + 'liquidaciones/'
const own = ROOT + 'mis-liquidaciones/'
const path = (id: string, propia: boolean) => (propia ? own : admin) + encodeURIComponent(id) + '/'

export class NominaError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request(token: string, url: string, body?: object): Promise<Response> {
  let response: Response
  try {
    response = await fetch(url, {
      cache: 'no-store',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      ...(body && { method: 'POST', body: JSON.stringify(body) }),
    })
  } catch {
    throw new NominaError(0, 'No hubo respuesta del servidor. Compruebe su conexión.')
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null) as { detail?: string } | null
    throw new NominaError(response.status, data?.detail ?? 'No se pudo completar la solicitud. Revise los datos.')
  }
  return response
}

async function json<T>(token: string, url: string, body?: object): Promise<T> {
  return (await request(token, url, body)).json() as Promise<T>
}

export const listar = (token: string, propia = false) => json<Liquidacion[]>(token, propia ? own : admin)
export const detalle = (token: string, id: string, propia = false) => json<Detalle>(token, path(id, propia))
export const generar = (token: string, body: PeriodoEntrada) => json<Detalle>(token, admin + 'generar/', body)
export const deducir = (token: string, body: DeduccionEntrada) => json<Detalle['movimientos'][number]>(token, ROOT + 'deducciones/', body)
export const aprobar = (token: string, id: string) => json<Detalle>(token, path(id, false) + 'aprobar/', {})
export const pagar = (token: string, id: string) => json<Liquidacion>(token, path(id, false) + 'pagar/', {})
export const especialistas = (token: string) => json<Especialista[]>(token, '/api/v1/especialistas/')
export const servicios = (token: string) => json<Servicio[]>(token, '/api/v1/servicios/')

export async function pdf(token: string, id: string, propia: boolean) {
  return (await request(token, path(id, propia) + 'pdf/')).blob()
}

export async function pdfPorEnlace(token: string, enlace: string) {
  return (await request(token, own + 'enlace/' + encodeURIComponent(enlace) + '/pdf/')).blob()
}

export async function xlsx(token: string, periodo?: Liquidacion) {
  const query = periodo ? '?' + new URLSearchParams({ desde: periodo.periodo_inicio, hasta: periodo.periodo_fin }) : ''
  return (await request(token, admin + 'exportar/' + query)).blob()
}

export function descargar(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.append(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
