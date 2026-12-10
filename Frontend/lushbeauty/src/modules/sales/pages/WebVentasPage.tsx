import { useState } from 'react'
import { formatBs } from '../../../shared/money'
import { ROUTES, WebScreen } from '../../../shared/layout'
import { Button, Dialog, Field, Tag } from '../../../shared/ui'
import { getPolicy } from '../../catalog'
import { useSession } from '../../identity'
import { ConflictosSync } from '../components/ConflictosSync'
import { DetalleVenta } from '../components/DetalleVenta'
import { calculateSale, formatPercent } from '../domain/sale'
import { useWebSales } from '../useWebSales'
import type { SaleStatus } from '../types'

const STATUS_LABEL: Record<SaleStatus, { text: string; tone?: 'ok' | 'rouge' }> = {
  confirmada: { text: 'Confirmada', tone: 'ok' },
  revision: { text: 'Requiere revisión', tone: 'rouge' },
  alerta: { text: 'Con alerta', tone: 'rouge' },
  anulada: { text: 'Anulada' },
}

type StatusFilter = 'todos' | SaleStatus

export function WebVentasPage() {
  const policy = getPolicy()
  const token = useSession().session?.token
  const real = Boolean(token)
  const { rows, load, cancel } = useWebSales()
  const [filter, setFilter] = useState<StatusFilter>('todos')
  const [selectedId, setSelectedId] = useState<string>()
  const [cancelling, setCancelling] = useState(false)
  const [reason, setReason] = useState('')
  const [reasonError, setReasonError] = useState<string>()

  const visible = rows.filter((row) => filter === 'todos' || row.status === filter)
  const selected = rows.find((row) => row.id === selectedId) ?? rows[0]

  function select(id: string) {
    setSelectedId(id)
    setCancelling(false)
    setReason('')
    setReasonError(undefined)
  }

  function closeCancel() {
    setCancelling(false)
    setReasonError(undefined)
  }

  async function confirmCancel() {
    if (!reason.trim()) {
      setReasonError('Escriba el motivo de la anulación.')
      return
    }
    // Nada se borra: la fila se conserva con estado «Anulada» y genera un ajuste (F01-T3).
    const failure = await cancel(selected.id, reason.trim())
    if (failure) {
      setReasonError(failure)
      return
    }
    setCancelling(false)
    setReason('')
  }

  if (load !== 'ready' || !selected) {
    return (
      <WebScreen>
        <div className="row row--between">
          <h1 className="display-lg">Ventas</h1>
          <Button to={ROUTES.register}>Registrar servicio</Button>
        </div>
        <p role={load === 'error' ? 'alert' : 'status'}>
          {load === 'loading'
            ? 'Cargando ventas…'
            : load === 'error'
              ? 'No se pudieron cargar las ventas. Intente de nuevo.'
              : 'Aún no hay ventas registradas.'}
        </p>
        {token && load === 'ready' && <ConflictosSync token={token} />}
      </WebScreen>
    )
  }

  const demoCalc = selected.detail ? null : calculateSale(selected, policy)
  const chargedCents = selected.detail?.chargedCents ?? demoCalc?.chargedCents ?? 0

  return (
    <WebScreen>
      <div className="row row--between">
        <div className="stack" style={{ gap: 'var(--space-2)' }}>
          <p className="eyebrow">Registro de servicios</p>
          <h1 className="display-lg">Ventas</h1>
        </div>
        <Button to={ROUTES.register}>Registrar servicio</Button>
      </div>
      <div className="toolbar">
        {!real && <div>
          <label className="eyebrow" htmlFor="per">
            Período
          </label>
          <select className="sel" id="per" defaultValue="s17">
            <option value="s17">Semana 17 – 23 nov 2026</option>
          </select>
        </div>}
        <div>
          <label className="eyebrow" htmlFor="est">
            Estado
          </label>
          <select className="sel" id="est" value={filter} onChange={(event) => setFilter(event.target.value as StatusFilter)}>
            <option value="todos">Todos</option>
            <option value="revision">Requiere revisión</option>
            <option value="alerta">Con alerta</option>
            <option value="anulada">Anulada</option>
          </select>
        </div>
      </div>
      <div className="cols cols--pila cols--ventas">
        <div className="scroll">
          <table className="tbl tbl--web">
            <thead>
              <tr>
                <th className="l" scope="col">Fecha</th>
                <th className="l" scope="col">Servicio</th>
                <th className="l" scope="col">Especialista</th>
                <th className="l" scope="col">Método</th>
                <th className="col-extra" scope="col">Lista</th>
                <th className="col-extra" scope="col">Descuento</th>
                <th scope="col">Cobrado</th>
                <th className="col-extra" scope="col">Comisión</th>
                <th className="l" scope="col">Estado</th>
              </tr>
            </thead>
            <tbody>
              {visible.map((row) => {
                const result = row.detail ?? calculateSale(row, policy)
                const method = row.detail && row.detail.payments.length > 1 ? 'Dividido' : row.method
                const status = STATUS_LABEL[row.status]
                return (
                  <tr key={row.id}>
                    <td>{row.date}</td>
                    <td className="l">
                      <button
                        type="button"
                        className="row-select"
                        aria-pressed={row.id === selected.id}
                        onClick={() => select(row.id)}
                      >
                        {row.serviceName}
                      </button>
                    </td>
                    <td className="l">{row.specialistName}</td>
                    <td className={method ? 'l' : 'l rouge'}>{method ?? 'Sin confirmar'}</td>
                    <td className="col-extra">{formatBs(row.listCents, { decimals: 0 })}</td>
                    <td className="col-extra">{formatBs(row.discountCents, { decimals: 0 })}</td>
                    <td>{formatBs(result.chargedCents, { decimals: 0 })}</td>
                    <td className="col-extra">{result.commissionCents === null ? 'Sin registro' : formatBs(result.commissionCents)}</td>
                    <td className="l">
                      <Tag tone={status.tone}>{status.text}</Tag>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
          <p className="t-caption" style={{ marginTop: 'var(--space-3)' }}>
            {!real && 'Cifras ilustrativas. '}Las ventas anuladas conservan su fila y generan un ajuste.
          </p>
        </div>
        <aside className="panel" aria-label="Venta seleccionada">
          <p className="eyebrow">Venta seleccionada</p>
          <h2 className="t-headline">
            {selected.serviceName} · {selected.specialistName}
          </h2>
          {selected.detail && <DetalleVenta detail={selected.detail} />}
          {demoCalc && <div>
            <div className="line" style={{ paddingTop: 0 }}>
              <span className="line__label">Precio de lista</span>
              <span className="line__value--md">{formatBs(demoCalc.listCents)}</span>
            </div>
            {demoCalc.discountCents > 0 ? (
              <div className="line" style={{ paddingTop: 0 }}>
                <span className="line__label">Descuento · {selected.discountReason}</span>
                <span className="line__value--md rouge">{formatBs(-demoCalc.discountCents)}</span>
              </div>
            ) : null}
            <div className="line" style={{ paddingTop: 0 }}>
              <span className="line__label">Cobrado · {selected.method ?? 'Sin confirmar'}</span>
              <span className="line__value--md">{formatBs(chargedCents)}</span>
            </div>
            <div className="line" style={{ paddingTop: 0, borderBottom: 0 }}>
              <span className="line__label">Comisión {formatPercent(policy.commissionBps)} sobre lista</span>
              <span className="line__value--md">{formatBs(demoCalc.commissionCents)}</span>
            </div>
          </div>}
          <p className="t-caption">
            Copia inmutable de la venta: un cambio posterior del catálogo o de la comisión no la recalcula. Registrada
            el {selected.registeredAt}.
          </p>
          {selected.status === 'anulada' ? (
            <Tag>Anulada · ajuste registrado</Tag>
          ) : (
            <>
              <Button variant="danger" onClick={() => setCancelling(true)}>
                Anular servicio de {formatBs(chargedCents, { decimals: chargedCents % 100 ? 2 : 0 })}
              </Button>
              <Dialog
                open={cancelling}
                eyebrow="Confirmar"
                title={`¿Anular ${selected.serviceName} de ${selected.specialistName}?`}
                onClose={closeCancel}
                actions={
                  <>
                    <Button variant="link" onClick={closeCancel}>
                      No anular
                    </Button>
                    <Button variant="danger" onClick={confirmCancel}>
                      Confirmar anulación
                    </Button>
                  </>
                }
              >
                <p>
                  La venta no se borra: queda como <strong>Anulada</strong> y se registra un ajuste por{' '}
                  {formatBs(chargedCents)}.
                </p>
                <Field
                  label="Motivo de la anulación"
                  value={reason}
                  onChange={(event) => setReason(event.target.value)}
                  error={reasonError}
                />
              </Dialog>
            </>
          )}
        </aside>
      </div>
      {token && <ConflictosSync token={token} />}
    </WebScreen>
  )
}
