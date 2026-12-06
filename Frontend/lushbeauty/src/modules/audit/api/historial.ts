export interface Entrada {
  id: string
  ocurrido_en: string
  usuario: string
  accion: string
  entidad: string
  entidad_id: string | null
  valor_anterior: Record<string, unknown> | null
  valor_nuevo: Record<string, unknown> | null
}

export async function historial(token: string): Promise<Entrada[]> {
  const response = await fetch('/api/identity/historial?limite=100', {
    cache: 'no-store',
    headers: { Authorization: `Bearer ${token}` },
  }).catch(() => undefined)
  if (!response?.ok) throw new Error('No se pudo consultar el historial.')
  return (await response.json()) as Entrada[]
}
