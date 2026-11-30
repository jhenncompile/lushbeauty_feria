import { formatBs } from '../../../shared/money'
import type { SaleDetail } from '../types'

export function DetalleVenta({ detail }: { detail: SaleDetail }) {
  return (
    <div className="stack">
      {detail.lines.map((line, index) => (
        <section className="line" key={index}>
          <div>
            <p className="t-body">{line.serviceName} · {line.specialistName}</p>
            <p className="t-caption">Lista {line.quantity} × {formatBs(line.unitCents)}</p>
            {line.discountCents > 0 && (
              <p className="t-caption">Descuento {formatBs(line.discountCents)} · {line.discountReason}</p>
            )}
            <p className="t-caption">
              Comisión {line.commissionCents === null ? 'sin registro' : <span>{formatBs(line.commissionCents)}</span>}
            </p>
            {line.tipCents > 0 && <p className="t-caption">Propina {formatBs(line.tipCents)} · {line.tipMethod}</p>}
          </div>
          <span className="line__value--md">{formatBs(line.chargedCents)}</span>
        </section>
      ))}
      <section aria-label="Pagos">
        {detail.payments.map((payment, index) => (
          <div className="line" key={index}>
            <span className="line__label">{payment.method}</span>
            <span className="line__value--md">{formatBs(payment.cents)}</span>
          </div>
        ))}
      </section>
      <div className="line">
        <strong>Total cobrado</strong>
        <strong>{formatBs(detail.chargedCents)}</strong>
      </div>
    </div>
  )
}
