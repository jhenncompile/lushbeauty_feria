export interface Resultados {
  precio_cobrado: string
  comision: string
  materiales: string | null
  contribucion_unitaria: string | null
  contribucion_total: string | null
  evidencia: 'COMPLETA' | 'INSUFICIENTE'
}

export interface EscenarioEntrada {
  nombre: string
  precio_lista: string
  tasa_descuento: string
  tasa_comision: string
  base_comision: 'PRECIO_LISTA' | 'PRECIO_COBRADO'
  costo_materiales: string | null
  cantidad_supuesta: number
  puntaje_contribucion: string
  puntaje_liquidez: string
  puntaje_riesgo: string
  puntaje_facilidad: string
  /** Texto opcional por criterio; el criterio sin justificación no aparece. */
  justificaciones?: Partial<Record<Criterio, string>>
}

export interface Escenario extends EscenarioEntrada {
  id: string
  resultados: Resultados
  volumen_minimo?: { cantidad_minima: number | null; advertencia: string }
}

export type Criterio = 'contribucion' | 'liquidez' | 'riesgo' | 'facilidad'
export type Pesos = Record<Criterio, string>
export type Estado = 'EN_ANALISIS' | 'APROBADA' | 'RECHAZADA' | 'REVISADA'
export type Tipo = 'DESCUENTO' | 'PRECIO' | 'COMISION'

export interface Resumen { id: string; titulo: string; estado: Estado }

export interface Decision extends Resumen {
  servicio_id: string
  tipo: Tipo
  supuestos: string
  pesos: Pesos
  escenarios: Escenario[]
}

export interface Matriz {
  pesos: Pesos
  ranking: Array<{ id: string; nombre: string; puntaje: string; posicion: number }>
  preferidas: string[]
  excluidas: Array<{ id: string; nombre: string; causa: string }>
  sensibilidad_pesos: {
    no_disponible?: string
    tramos?: Array<{ desde: string; hasta: string; preferidas: string[]; explicacion: string }>
  }
}

export interface Demanda {
  escenario: string
  tramos: Array<{ desde: number; hasta: number; mayor_contribucion: string[] }>
  nota: string
}

export interface Recomendacion {
  estado_evidencia: 'COMPLETA' | 'INSUFICIENTE'
  faltantes: Array<{ escenario: string; dato: string }>
  alternativa_sugerida: { nombres: string[]; texto: string; aviso: string }
  procedencia: { catalogo: { servicio: string; precio_lista_vigente: string }; escenarios: { detalle: string } }
  operaciones: string[]
  supuestos_y_limites: { supuestos: string; limites: string[] }
}

export interface Registrada {
  id: string
  titulo: string
  estado: Estado
  escenario_elegido: string | null
  motivo: string | null
  valor_esperado: string | null
  valor_observado: string | null
  diferencia: string | null
  fecha_revision: string | null
  comentario_revision: string | null
}

export interface Bitacora { nota: string; decisiones: Registrada[] }
export interface Servicio { id: string; nombre: string; precio_lista: string; costo_materiales: string | null; activo: boolean }

export class DecisionError extends Error {
  readonly status: number
  readonly pesosNormalizados?: Pesos

  constructor(status: number, message: string, pesosNormalizados?: Pesos) {
    super(message)
    this.status = status
    this.pesosNormalizados = pesosNormalizados
  }
}

async function request<T>(token: string, url: string, body?: object, method = 'POST'): Promise<T> {
  let response: Response
  try {
    response = await fetch(url, {
      cache: 'no-store',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      ...(body && { method, body: JSON.stringify(body) }),
    })
  } catch {
    throw new DecisionError(0, 'No hubo respuesta del servidor. Compruebe su conexión.')
  }
  if (!response.ok) {
    const data = (await response.json().catch(() => null)) as { detail?: string; pesos_normalizados?: Pesos } | null
    throw new DecisionError(
      response.status,
      data?.detail ?? 'No se pudo completar la solicitud. Revise los datos.',
      data?.pesos_normalizados,
    )
  }
  return (await response.json()) as T
}

const ROOT = '/api/v1/decisiones/'
const una = (id: string) => `${ROOT}${encodeURIComponent(id)}/`

export const listar = (token: string) => request<Resumen[]>(token, ROOT)
export const bitacora = (token: string) => request<Bitacora>(token, `${ROOT}bitacora/`)
export const servicios = (token: string) => request<Servicio[]>(token, '/api/v1/servicios/')
export const comparar = (token: string, id: string, referencia?: string) =>
  request<Decision>(token, una(id) + (referencia ? `?referencia=${encodeURIComponent(referencia)}` : ''))
export const matriz = (token: string, id: string) => request<Matriz>(token, `${una(id)}matriz/`)
export const crear = (
  token: string,
  body: { servicio_id: string; tipo: Tipo; titulo: string; supuestos: string; escenarios: EscenarioEntrada[] },
) => request<Decision>(token, ROOT, body)
export const agregarEscenario = (token: string, id: string, body: EscenarioEntrada) =>
  request<Decision>(token, `${una(id)}escenarios/`, body)
export const editarEscenario = (token: string, id: string, escenario: string, body: EscenarioEntrada) =>
  request<Decision>(token, `${una(id)}escenarios/${encodeURIComponent(escenario)}/`, body, 'PUT')
export const guardarPesos = (token: string, id: string, pesos: Pesos, normalizar = false) =>
  request<Matriz>(token, `${una(id)}pesos/`, { ...pesos, normalizar }, 'PUT')
export const demanda = (token: string, id: string, escenario: string, desde: string, hasta: string) =>
  request<Demanda>(token, `${una(id)}sensibilidad-demanda/?${new URLSearchParams({ escenario, desde, hasta })}`)

/** `null` = todavía no hay una recomendación vigente. */
export async function recomendacion(token: string, id: string): Promise<Recomendacion | null> {
  try {
    return await request<Recomendacion>(token, `${una(id)}recomendacion/`)
  } catch (error) {
    if (error instanceof DecisionError && error.status === 404) return null
    throw error
  }
}

export const recomendar = (token: string, id: string) => request<Recomendacion>(token, `${una(id)}recomendacion/`, {})
export const aprobar = (token: string, id: string, body: { escenario_id: string; motivo: string; fecha_revision: string }) =>
  request<unknown>(token, `${una(id)}aprobar/`, body)
export const rechazar = (token: string, id: string, motivo: string) =>
  request<unknown>(token, `${una(id)}rechazar/`, { motivo })
export const seguimiento = (token: string, id: string, body: { valor_observado: string; comentario: string }) =>
  request<unknown>(token, `${una(id)}seguimiento/`, body)
