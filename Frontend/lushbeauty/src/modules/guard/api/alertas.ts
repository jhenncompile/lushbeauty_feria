export interface Alerta {
  id: string
  tipo: 'DESCUENTO_EXCEDIDO' | 'PAGO_DESCUADRADO' | 'DIFERENCIA_CAJA' | 'SIN_CATALOGO' | 'EDICION_TARDIA' | 'CLAVE_REPETIDA'
  entidad: string
  entidad_id: string
  detalle: { regla: string; valor: string; umbral: string; descripcion: string }
  estado: 'PENDIENTE' | 'REVISADA'
  revisada_por: string | null
  creada_en: string
}

const ROOT = '/api/v1/alertas/'

async function request<T>(token: string, url: string, body?: object): Promise<T> {
  let response: Response
  try {
    response = await fetch(url, {
      cache: 'no-store',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      ...(body && { method: 'POST', body: JSON.stringify(body) }),
    })
  } catch {
    throw new Error('No hubo respuesta del servidor. Compruebe su conexión.')
  }
  if (!response.ok) {
    const data = (await response.json().catch(() => null)) as { detail?: string } | null
    throw new Error(data?.detail ?? 'No se pudo completar la solicitud. Revise las fechas.')
  }
  return (await response.json()) as T
}

export const listar = (token: string) => request<Alerta[]>(token, ROOT)
export const analizar = (token: string, rango: { desde: string; hasta: string }) =>
  request<{ nuevas: number }>(token, `${ROOT}analizar/`, rango)
export const revisar = (token: string, id: string) =>
  request<Alerta>(token, `${ROOT}${encodeURIComponent(id)}/revisar/`, {})
