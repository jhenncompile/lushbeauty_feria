import { useState } from 'react'
import { Button, Field, Tag } from '../../../shared/ui'
import type { EstadoFila, Fila, Opcion } from '../api/importar'

type Cambio = { filas: string[]; estado: EstadoFila; servicio_id?: string; motivo?: string }

const PAGINA = 50
const ESTADOS: Record<EstadoFila, string> = { PENDIENTE: 'Pendiente', ACEPTADA: 'Aceptada', RECHAZADA: 'Rechazada' }

export function FilasRevision({ filas, servicios, disabled, onReview }: {
  filas: Fila[]
  servicios: Opcion[]
  disabled: boolean
  onReview: (cambio: Cambio) => void
}) {
  const [elegidos, setElegidos] = useState<Record<string, string>>({})
  const [motivos, setMotivos] = useState<Record<string, string>>({})
  const [visibles, setVisibles] = useState(PAGINA)
  const nombre = (id: string | null) => servicios.find((s) => s.id === id)?.nombre ?? '—'

  return (
    <>
      <div className="scroll">
        <table className="tbl tbl--web" aria-label="Filas de la planilla">
          <thead>
            <tr>
              <th className="l" scope="col">Origen</th>
              <th className="l" scope="col">Texto original</th>
              <th className="l" scope="col">Servicio</th>
              <th className="l" scope="col">Estado</th>
              <th className="l" scope="col">Decisión</th>
            </tr>
          </thead>
          <tbody>
            {filas.slice(0, visibles).map((f) => {
              const elegido = elegidos[f.id] ?? f.sugerencia?.servicio_id ?? ''
              return (
                <tr key={f.id}>
                  <td>{f.hoja} · fila {f.numero_fila}</td>
                  <td className="l">{f.texto_servicio || '—'}</td>
                  <td className="l">
                    {f.estado !== 'PENDIENTE' ? nombre(f.servicio_id) : (
                      <>
                        <select className="sel" aria-label={`Servicio de la fila ${f.numero_fila}`} disabled={disabled}
                          value={elegido} onChange={(event) => setElegidos({ ...elegidos, [f.id]: event.target.value })}>
                          <option value="">Sin servicio</option>
                          {servicios.filter((s) => s.activo).map((s) => <option key={s.id} value={s.id}>{s.nombre}</option>)}
                        </select>
                        {f.sugerencia && <span className="t-caption">Posible: {f.sugerencia.nombre}</span>}
                      </>
                    )}
                  </td>
                  <td className="l">
                    <Tag tone={f.estado === 'ACEPTADA' ? 'ok' : f.estado === 'RECHAZADA' ? 'rouge' : undefined}>
                      {f.venta_id ? 'Importada' : ESTADOS[f.estado]}
                    </Tag>
                    {f.observacion && <p className="t-caption">{f.observacion}</p>}
                  </td>
                  <td className="l">
                    {f.venta_id ? null : f.estado !== 'PENDIENTE' ? (
                      <Button variant="link" disabled={disabled}
                        onClick={() => onReview({ filas: [f.id], estado: 'PENDIENTE' })}>Deshacer fila {f.numero_fila}</Button>
                    ) : (
                      <div className="row">
                        <Button variant="link" disabled={disabled || !elegido}
                          onClick={() => onReview({ filas: [f.id], estado: 'ACEPTADA', servicio_id: elegido })}>
                          Aceptar fila {f.numero_fila}
                        </Button>
                        <Field label={`Motivo de rechazo de la fila ${f.numero_fila}`} value={motivos[f.id] ?? ''}
                          maxLength={250} onChange={(event) => setMotivos({ ...motivos, [f.id]: event.target.value })} />
                        <Button variant="link" disabled={disabled || !motivos[f.id]?.trim()}
                          onClick={() => onReview({ filas: [f.id], estado: 'RECHAZADA', motivo: motivos[f.id].trim() })}>
                          Rechazar fila {f.numero_fila}
                        </Button>
                      </div>
                    )}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      {filas.length > visibles && (
        <Button variant="link" onClick={() => setVisibles(visibles + PAGINA)}>Ver más filas ({filas.length - visibles})</Button>
      )}
    </>
  )
}
