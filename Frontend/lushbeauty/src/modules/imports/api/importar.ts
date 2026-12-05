export interface Columna { columna: string; encabezado: string; campo_sugerido: string | null }
export interface HojaPropuesta { nombre: string; fila_encabezado: number | null; columnas: Columna[] }
export interface HojaMapeada { hoja: string; fila_encabezado: number; columnas: Record<string, string> }
export type EstadoFila = 'PENDIENTE' | 'ACEPTADA' | 'RECHAZADA'

export interface Parte { servicio_id: string; monto: string }

export interface Fila {
  id: string
  hoja: string
  numero_fila: number
  datos_originales: Record<string, string>
  texto_servicio: string
  estado: EstadoFila
  observacion: string | null
  servicio_id: string | null
  venta_id: string | null
  precio_distinto: { planilla: string; catalogo: string } | null
  monto: string | null
  division: Array<Parte & { nombre: string }> | null
  division_sugerida: Array<Parte & { nombre: string }> | null
  sugerencia: { servicio_id: string; nombre: string; origen: 'CATALOGO' | 'ALIAS' | 'APROXIMADA' } | null
}

export interface Revision {
  id: string
  estado: 'EN_REVISION' | 'CONFIRMADA' | 'RECHAZADA'
  nombre_archivo: string
  mapeo: Record<string, Record<string, string>>
  resumen: { total: number } & Record<EstadoFila, number>
  filas: Fila[]
}

export interface Carga { id: string; nombre_archivo: string; estado: Revision['estado']; cargada_en: string }
export interface Opcion { id: string; nombre: string; activo: boolean }

const ROOT = '/api/v1/importaciones/'

/** Un `FormData` lleva su propio Content-Type; un objeto viaja como JSON. */
async function request<T>(token: string, url: string, body?: FormData | object): Promise<T> {
  const archivo = body instanceof FormData
  let response: Response
  try {
    response = await fetch(url, {
      cache: 'no-store',
      headers: { Authorization: `Bearer ${token}`, ...(body && !archivo ? { 'Content-Type': 'application/json' } : {}) },
      ...(body && { method: 'POST', body: archivo ? body : JSON.stringify(body) }),
    })
  } catch {
    throw new Error('No hubo respuesta del servidor. Compruebe su conexión.')
  }
  if (!response.ok) {
    const data = (await response.json().catch(() => null)) as { detail?: string; archivo?: string[] } | null
    throw new Error(data?.detail ?? data?.archivo?.[0] ?? 'No se pudo completar la solicitud. Revise los datos.')
  }
  return (await response.json()) as T
}

const una = (id: string) => `${ROOT}${encodeURIComponent(id)}/`

export const listar = (token: string) => request<Carga[]>(token, ROOT)
export const servicios = (token: string) => request<Opcion[]>(token, '/api/v1/servicios/')
export const especialistas = (token: string) => request<Opcion[]>(token, '/api/v1/especialistas/')
export const obtener = (token: string, id: string) => request<Revision>(token, una(id))

export function proponer(token: string, archivo: File) {
  const datos = new FormData()
  datos.set('archivo', archivo)
  return request<{ hojas: HojaPropuesta[] }>(token, ROOT, datos)
}

export function cargar(token: string, archivo: File, mapeo: HojaMapeada[]) {
  const datos = new FormData()
  datos.set('archivo', archivo)
  datos.set('mapeo', JSON.stringify(mapeo))
  return request<Revision>(token, `${ROOT}revision/`, datos)
}

export const revisar = (
  token: string,
  id: string,
  body: { filas: string[]; estado: EstadoFila; servicio_id?: string; motivo?: string },
) => request<Revision>(token, `${una(id)}filas/`, body)

export const confirmar = (
  token: string,
  id: string,
  body: { metodo_pago?: string; especialistas?: Record<string, string>; especialista_sin_nombre?: string; precio_de_planilla?: string[] },
) => request<Revision & { ventas_creadas: number }>(token, `${una(id)}confirmar/`, body)

export const dividir = (token: string, id: string, fila: string, partes: Parte[]) =>
  request<Revision>(token, `${una(id)}filas/${encodeURIComponent(fila)}/division/`, { partes })
