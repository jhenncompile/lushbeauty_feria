export interface Respuesta {
  estado: 'respondida' | 'insuficiente' | 'fuera_de_alcance'
  intencion: string | null
  texto: string
  periodo: { desde: string; hasta: string } | null
  cifras: Array<{ etiqueta: string; valor: string; tipo: 'dinero' | 'numero' }>
  fuente: 'caja' | 'nomina' | 'panel' | 'guard' | null
  version: string
}

export async function preguntar(token: string, pregunta: string): Promise<Respuesta> {
  let response: Response
  try {
    response = await fetch('/api/v1/insight/preguntas/', {
      method: 'POST',
      cache: 'no-store',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ pregunta }),
    })
  } catch {
    throw new Error('No hubo respuesta del servidor. Compruebe su conexión.')
  }
  if (!response.ok) {
    const data = (await response.json().catch(() => null)) as { detail?: string } | null
    throw new Error(data?.detail ?? 'No se pudo responder. Escriba la pregunta de otra forma.')
  }
  return (await response.json()) as Respuesta
}
