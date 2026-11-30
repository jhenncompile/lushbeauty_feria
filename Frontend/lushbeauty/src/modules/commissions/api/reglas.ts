import type { Especialista, NuevaRegla, Regla } from '../types'

const RULES_PATH = '/api/v1/comisiones/reglas/'

async function request<T>(path: string, token: string, body?: NuevaRegla): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, {
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      ...(body && { method: 'POST', body: JSON.stringify(body) }),
    })
  } catch {
    throw new Error('No hubo respuesta del servidor. Consulte el historial antes de volver a publicar.')
  }
  if (!response.ok) {
    const error = await response.json().catch(() => null) as { detail?: string } | null
    throw new Error(error?.detail ?? 'No se pudo completar la solicitud. Revise los datos e intente de nuevo.')
  }
  return await response.json() as T
}

export const listarReglas = (token: string) => request<Regla[]>(RULES_PATH, token)
export const publicarRegla = (token: string, body: NuevaRegla) => request<Regla>(RULES_PATH, token, body)
export const listarEspecialistas = (token: string) => request<Especialista[]>('/api/v1/especialistas/', token)
