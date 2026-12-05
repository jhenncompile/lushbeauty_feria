import { useEffect, useState } from 'react'
import { Tag } from '../../../shared/ui'

interface Conflicto {
  uuid_cliente: string
  causa: string
  registrado_por: string
  fecha_servicio: string | null
  ocurrida_en: string
  resuelta: boolean
}

const momento = (iso: string) =>
  new Intl.DateTimeFormat('es-BO', { timeZone: 'America/La_Paz', dateStyle: 'short', timeStyle: 'short' }).format(new Date(iso))

/** Ventas registradas sin conexión que el servidor rechazó. Sin rechazos no ocupa lugar. */
export function ConflictosSync({ token }: { token: string }) {
  const [filas, setFilas] = useState<Conflicto[]>([])
  const [error, setError] = useState(false)

  useEffect(() => {
    let active = true
    fetch('/api/v1/ventas/conflictos/', { cache: 'no-store', headers: { Authorization: `Bearer ${token}` } })
      .then(async (response) => {
        if (!response.ok) throw new Error(String(response.status))
        const datos = (await response.json()) as Conflicto[]
        if (active) setFilas(datos)
      })
      .catch(() => { if (active) setError(true) })
    return () => { active = false }
  }, [token])

  if (error) return <p role="alert">No se pudieron consultar los rechazos de ventas sin conexión.</p>
  if (!filas.length) return null
  return (
    <section className="stack" aria-labelledby="conflictos">
      <h2 className="t-headline" id="conflictos">Rechazos de ventas sin conexión</h2>
      <div>
        {filas.map((f) => (
          <div className="line" key={f.uuid_cliente}>
            <div>
              <p className="t-body">{f.causa}</p>
              <p className="t-caption">
                {f.registrado_por} · servicio del {momento(f.fecha_servicio ?? f.ocurrida_en)}
              </p>
            </div>
            <Tag tone={f.resuelta ? 'ok' : 'rouge'}>{f.resuelta ? 'Resuelta' : 'Sin confirmar'}</Tag>
          </div>
        ))}
      </div>
    </section>
  )
}
