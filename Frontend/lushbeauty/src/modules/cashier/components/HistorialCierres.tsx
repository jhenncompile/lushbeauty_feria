import { formatBs, toCents } from '../../../shared/money'
import { Button, Tag } from '../../../shared/ui'
import { fechaAprobacion, fechaCierre, LABEL } from '../api/caja'
import type { CierreApi } from '../api/caja'
import { DiffText } from '../pages/DiffText'

function porFecha(rows: CierreApi[]) {
  const dates = new Map<string, CierreApi[]>()
  for (const row of rows) {
    const group = dates.get(row.fecha)
    if (group) group.push(row)
    else dates.set(row.fecha, [row])
  }
  return Array.from(dates).sort(([a], [b]) => b.localeCompare(a))
}

export function HistorialCierres({ rows, day, disabled, onApprove }: {
  rows: CierreApi[]
  day: string
  disabled: boolean
  onApprove: (row: CierreApi) => void
}) {
  return (
    <section className="stack" aria-labelledby="historial-caja">
      <h2 className="t-headline" id="historial-caja">Historial de cierres</h2>
      {rows.length === 0 && <p>Aún no hay cierres registrados.</p>}
      <div className="stack lista">
      {porFecha(rows).map(([date, items]) => {
        const approved = items.filter((item) => item.aprobado).length
        return (
          <details key={date} className="panel" open={date === day || approved < items.length ? true : undefined}>
            <summary>{fechaCierre(date)} · {approved} de {items.length} aprobados</summary>
            <div className="stack">
              {items.map((item) => (
                <section className="line" key={item.id}>
                  <div className="stack">
                    <div className="row">
                      <strong>{LABEL[item.metodo] ?? item.metodo}</strong>
                      <Tag tone={item.aprobado ? 'ok' : undefined}>{item.aprobado ? 'Aprobado' : 'Pendiente de aprobación'}</Tag>
                    </div>
                    <div>
                      <p className="t-caption">Esperado {formatBs(toCents(item.esperado))} · Declarado {formatBs(toCents(item.declarado))}</p>
                      <p className="t-caption"><DiffText cents={toCents(item.diferencia)}
                        status={item.estado === 'CUADRA' ? 'conciliado' : item.estado === 'FALTA' ? 'falta' : 'sobra'} /></p>
                      {item.justificacion && <p className="t-caption">Justificación · {item.justificacion}</p>}
                      {item.aprobado_en && <p className="t-caption">Aprobado el {fechaAprobacion.format(new Date(item.aprobado_en))}</p>}
                    </div>
                    {!item.aprobado && (
                      <div>
                        <Button variant="secondary" disabled={disabled} onClick={() => onApprove(item)}>
                          Aprobar {LABEL[item.metodo] ?? item.metodo}
                        </Button>
                      </div>
                    )}
                  </div>
                </section>
              ))}
            </div>
          </details>
        )
      })}
      </div>
    </section>
  )
}
