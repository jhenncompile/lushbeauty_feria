import { useEffect, useState } from 'react'
import { formatBs, toCents } from '../../../shared/money'
import { ServiceRow } from '../../../shared/ui'

interface Servicio { id: string; nombre: string; categoria: string; precio_lista: string; activo: boolean }

export function ServiciosReales({ token }: { token: string }) {
  const [servicios, setServicios] = useState<Servicio[]>()
  const [error, setError] = useState(false)

  useEffect(() => {
    let active = true
    fetch('/api/v1/servicios/', { cache: 'no-store', headers: { Authorization: `Bearer ${token}` } })
      .then(async (response) => {
        if (!response.ok) throw new Error()
        const next = (await response.json()) as Servicio[]
        if (active) setServicios(next)
      })
      .catch(() => { if (active) setError(true) })
    return () => { active = false }
  }, [token])

  return (
    <section aria-label="Servicios">
      <h2 className="t-headline">Servicios y precios</h2>
      {error && <p role="alert">No se pudo consultar el catálogo.</p>}
      {!error && !servicios && <p role="status">Cargando servicios…</p>}
      {servicios?.length === 0 && <p>Todavía no hay servicios.</p>}
      {!!servicios?.length && (
        <div className="lista rejilla-servicios" tabIndex={0} style={{ borderTop: '1px solid var(--ink)' }}>
          {servicios.map((service, index) => (
            <ServiceRow
              key={service.id}
              index={String(index + 1).padStart(2, '0')}
              title={service.nombre}
              description={[service.categoria, service.activo ? '' : 'Inactivo'].filter(Boolean).join(' · ')}
              price={formatBs(toCents(service.precio_lista))}
            />
          ))}
        </div>
      )}
      <p className="t-caption" style={{ marginTop: 'var(--space-3)' }}>
        Cambiar un precio no recalcula ventas pasadas. La edición desde la web todavía no está disponible.
      </p>
    </section>
  )
}
