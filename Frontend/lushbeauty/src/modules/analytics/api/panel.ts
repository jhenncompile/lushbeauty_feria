export interface Totales {
  servicios: number
  bruto: string
  descuentos: string
  cobrado: string
  comisiones: string
  propinas: string
}

export interface Panel extends Totales {
  hay_datos: boolean
  ventas: number
  descuento_pct: string | null
  por_metodo: Record<string, string> | null
  por_dia: Array<{ dia: string; cobrado: string }>
  por_especialista: Array<Totales & { especialista_id: string; nombre: string | null }>
}

export interface Filtro { desde: string; hasta: string; especialista_id?: string; servicio_id?: string }

export async function servicios(token: string): Promise<Array<{ id: string; nombre: string }>> {
  const response = await fetch('/api/v1/servicios/', { cache: 'no-store', headers: { Authorization: `Bearer ${token}` } })
  const datos: unknown = response.ok ? await response.json() : []
  return Array.isArray(datos) ? (datos as Array<{ id: string; nombre: string }>) : []
}

export async function panel(token: string, filtro: Filtro): Promise<Panel> {
  const query = new URLSearchParams({
    desde: filtro.desde,
    hasta: filtro.hasta,
    ...(filtro.especialista_id && { especialista_id: filtro.especialista_id }),
    ...(filtro.servicio_id && { servicio_id: filtro.servicio_id }),
  })
  let response: Response
  try {
    response = await fetch(`/api/v1/analytics/panel/?${query}`, {
      cache: 'no-store',
      headers: { Authorization: `Bearer ${token}` },
    })
  } catch {
    throw new Error('No hubo respuesta del servidor. Compruebe su conexión.')
  }
  if (!response.ok) {
    const data = (await response.json().catch(() => null)) as { detail?: string } | null
    throw new Error(data?.detail ?? 'No se pudo consultar el panel. Revise las fechas.')
  }
  return (await response.json()) as Panel
}
