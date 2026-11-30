import { toCents } from '../../../shared/money'
import type { Detalle } from '../api/nomina'

import { bs, fechaBolivia } from '../presentacion'

const TIPOS: Record<string, string> = { ADELANTO: 'Adelanto', FALTA: 'Falta', MATERIAL: 'Material', EXCEDENTE: 'Excedente anterior', AJUSTE: 'Ajuste' }

export function DetalleNomina({ item, nombres }: { item: Detalle; nombres: ReadonlyMap<string, string> }) {
  const amounts = [
    ['Sueldo fijo', item.sueldo_fijo],
    ['Comisiones', item.total_comision],
    ['Propinas', item.total_propina],
    ['Movimientos', item.total_movimientos],
    ...(toCents(item.excedente) > 0 ? [['Excedente', item.excedente]] : []),
    ['Neto a pagar', item.neto],
  ]
  return (
    <div className="stack">
      <dl>
        {amounts.map(([label, amount]) => (
          <div className="line" key={label}>
            <dt className="line__label">{label}</dt>
            <dd className="line__value--md">{bs(amount)}</dd>
          </div>
        ))}
      </dl>
      <h3 className="t-headline">Servicios</h3>
      {item.lineas_sin_comision > 0 && (
        <p className="t-caption">{item.lineas_sin_comision} líneas carecen de comisión guardada. Revise esas ventas.</p>
      )}
      {item.lineas.length === 0 && <p className="t-caption">Sin servicios en el período.</p>}
      {item.lineas.map((line) => (
        <div className="line" key={line.linea_id}>
          <div>
            <p>{nombres.get(line.servicio_id) ?? 'Servicio'} · {fechaBolivia(line.dia)}</p>
            <p className="t-caption">Cobrado {bs(line.importe_cobrado)} · Propina {bs(line.propina)}</p>
          </div>
          <span className="t-caption">Comisión {line.comision === null ? 'sin registro' : bs(line.comision)}</span>
        </div>
      ))}
      <h3 className="t-headline">Movimientos</h3>
      {item.movimientos.length === 0 && <p className="t-caption">Sin movimientos en el período.</p>}
      {item.movimientos.map((movement) => (
        <div className="line" key={movement.id}>
          <div>
            <p>{TIPOS[movement.tipo] ?? movement.tipo} · {fechaBolivia(movement.fecha)}</p>
            <p className="t-caption">{movement.motivo}</p>
          </div>
          <span className="line__value--md">{bs(movement.monto)}</span>
        </div>
      ))}
    </div>
  )
}
