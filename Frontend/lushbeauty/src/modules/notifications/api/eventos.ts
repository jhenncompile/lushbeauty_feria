export interface Evento {
  id: string
  tipo: string
  estado: 'PENDIENTE' | 'ENVIADO' | 'FALLIDO'
  intentos: number
  ultimo_error: string | null
  creado_en: string
  enviado_en: string | null
}

const ROOT = '/api/v1/notificaciones/eventos/'

async function request<T>(token: string, url: string, method = 'GET'): Promise<T> {
  let response: Response
  try {
    response = await fetch(url, { method, cache: 'no-store', headers: { Authorization: `Bearer ${token}` } })
  } catch {
    throw new Error('No hubo respuesta del servidor. Compruebe su conexión.')
  }
  if (!response.ok) {
    const data = (await response.json().catch(() => null)) as { detail?: string } | null
    throw new Error(data?.detail ?? 'No se pudo consultar los avisos.')
  }
  return (await response.json()) as T
}

export const listar = (token: string) => request<Evento[]>(token, ROOT)
export const reintentar = (token: string, id: string) =>
  request<unknown>(token, `${ROOT}${encodeURIComponent(id)}/reintentar/`, 'POST')
