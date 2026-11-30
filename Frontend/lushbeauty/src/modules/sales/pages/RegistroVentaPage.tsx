import { useEffect, useRef, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { useConnection } from '../../../shared/connection'
import { MobileScreen, ROUTES, SPECIALIST_TABS, WebScreen } from '../../../shared/layout'
import { formatBs, toCents } from '../../../shared/money'
import { Button, Choice, Field } from '../../../shared/ui'
import {
  listClientes, listServiceNames, listSpecialistNames, PAYMENT_LABELS, registrarVenta, toSaleRow, VentasError,
} from '../api/ventas'
import type { EspecialistaApi, PaymentCode, ServicioApi, VentaEntrada } from '../api/ventas'
import { DetalleVenta } from '../components/DetalleVenta'
import { calcularRegistro } from '../domain/registro'
import type { LineaBorrador, PagoBorrador } from '../domain/registro'
import type { SaleRow } from '../types'

const METHODS = Object.keys(PAYMENT_LABELS) as PaymentCode[]
const saleState = {
  confirmada: 'Venta confirmada',
  revision: 'Venta pendiente de revisión',
  anulada: 'Venta anulada',
  alerta: 'Venta con alerta',
}

interface Catalogo {
  services: ServicioApi[]
  specialists: EspecialistaApi[]
  clients: Awaited<ReturnType<typeof listClientes>>
}

function newLine(catalog: Catalogo): LineaBorrador {
  return {
    id: crypto.randomUUID(),
    serviceId: catalog.services[0].id,
    specialistId: catalog.specialists[0].id,
    quantity: '1',
    discount: '',
    reason: '',
    tip: '',
    tipMethod: '',
  }
}

function newPayment(): PagoBorrador {
  return { id: crypto.randomUUID(), method: '', amount: '' }
}

function SaleForm({ catalog, token, own }: { catalog: Catalogo; token: string; own: boolean }) {
  const { online } = useConnection()
  const [lines, setLines] = useState(() => [newLine(catalog)])
  const [payments, setPayments] = useState(() => [newPayment()])
  const [clientId, setClientId] = useState('')
  const [pending, setPending] = useState<VentaEntrada>()
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [receipt, setReceipt] = useState<SaleRow>()
  const submitting = useRef(false)
  const { lineas, pagos, total, paid, validLines, balanced } = calcularRegistro(lines, payments, catalog.services)
  const split = payments.length > 1
  const locked = saving || Boolean(pending)

  function updateLine(id: string, fields: Partial<LineaBorrador>) {
    setLines((current) => current.map((line) => line.id === id ? { ...line, ...fields } : line))
  }

  function updatePayment(id: string, fields: Partial<PagoBorrador>) {
    setPayments((current) => current.map((payment) => payment.id === id ? { ...payment, ...fields } : payment))
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!online || submitting.current || (!pending && (!validLines || !balanced))) return
    const body = pending ?? { uuid_cliente: crypto.randomUUID(), cliente_id: clientId || null, lineas, pagos }

    submitting.current = true
    setSaving(true)
    setError('')
    try {
      const venta = await registrarVenta(token, body)
      setReceipt(toSaleRow(venta, {
        service: (id) => catalog.services.find((item) => item.id === id)?.nombre,
        specialist: (id) => catalog.specialists.find((item) => item.id === id)?.nombre,
      }))
      setPending(undefined)
    } catch (failure) {
      const uncertain = pending || !(failure instanceof VentasError) ||
        failure.status === 0 || failure.status === 408 || failure.status >= 500
      const message = failure instanceof VentasError ? failure.message : 'No se recibió una confirmación del servidor.'
      if (uncertain) setPending(body)
      setError(uncertain ? `${message} Reintente el envío para verificar esta venta.` : message)
    } finally {
      submitting.current = false
      setSaving(false)
    }
  }

  if (receipt?.detail) {
    return (
      <section className="panel stack" aria-label="Comprobante de venta">
        <h2 className="t-headline" role="status">{saleState[receipt.status]}</h2>
        <DetalleVenta detail={receipt.detail} />
        <div className="row">
          <Button onClick={() => {
            setReceipt(undefined)
            setLines([newLine(catalog)])
            setPayments([newPayment()])
            setClientId('')
          }}>Registrar otra venta</Button>
          {!own && <Button variant="secondary" to={ROUTES.webSales}>Ver ventas</Button>}
        </div>
      </section>
    )
  }

  return (
    <form className={own ? 'stack' : 'cols cols--21'} onSubmit={save}>
      <div className="stack">
        {!own && (
          <label className="lb-field">
            <span className="lb-field__label">Clienta (opcional)</span>
            <select className="sel" disabled={locked} value={clientId} onChange={(event) => setClientId(event.target.value)}>
              <option value="">Sin clienta asociada</option>
              {catalog.clients.map((client) => <option key={client.id} value={client.id}>{client.nombre}</option>)}
            </select>
          </label>
        )}
        {lines.map((line, index) => (
          <fieldset key={line.id} disabled={locked} className="panel stack">
            <legend>{own ? 'Servicio' : `Servicio ${index + 1}`}</legend>
            <label className="lb-field">
              <span className="lb-field__label">{own ? 'Elija un servicio' : 'Servicio'}</span>
              <select className="sel" value={line.serviceId} onChange={(event) => updateLine(line.id, { serviceId: event.target.value })}>
                {catalog.services.map((item) => (
                  <option key={item.id} value={item.id}>{item.nombre} · {formatBs(toCents(item.precio_lista))}</option>
                ))}
              </select>
            </label>
            {own ? <p className="t-caption">Especialista · {catalog.specialists[0].nombre}</p> : (
              <>
                <label className="lb-field">
                  <span className="lb-field__label">Especialista</span>
                  <select className="sel" value={line.specialistId} onChange={(event) => updateLine(line.id, { specialistId: event.target.value })}>
                    {catalog.specialists.map((item) => <option key={item.id} value={item.id}>{item.nombre}</option>)}
                  </select>
                </label>
                <Field label="Cantidad" inputMode="numeric" value={line.quantity} onChange={(event) => updateLine(line.id, { quantity: event.target.value })} />
              </>
            )}
            <details open={!own || undefined}>
              <summary>Descuento</summary>
              <div className="stack">
                <Field label="Descuento (Bs)" inputMode="decimal" value={line.discount} onChange={(event) => updateLine(line.id, { discount: event.target.value })} />
                <Field label="Motivo del descuento" maxLength={200} value={line.reason} onChange={(event) => updateLine(line.id, { reason: event.target.value })} />
              </div>
            </details>
            <details>
              <summary>Propina</summary>
              <div className="stack">
                <Field label="Propina (Bs)" inputMode="decimal" value={line.tip}
                  onChange={(event) => updateLine(line.id, { tip: event.target.value })} />
                <label className="lb-field">
                  <span className="lb-field__label">Método de la propina</span>
                  <select className="sel" value={line.tipMethod}
                    onChange={(event) => updateLine(line.id, { tipMethod: event.target.value as LineaBorrador['tipMethod'] })}>
                    <option value="">Seleccione un método</option>
                    {METHODS.map((method) => <option key={method} value={method}>{PAYMENT_LABELS[method]}</option>)}
                  </select>
                </label>
                <p className="t-caption">La propina se registra por separado del pago del servicio.</p>
              </div>
            </details>
            {lines.length > 1 && <Button variant="link" onClick={() => setLines(lines.filter((item) => item.id !== line.id))}>Quitar servicio</Button>}
          </fieldset>
        ))}
        {!own && <Button variant="secondary" disabled={locked} onClick={() => setLines([...lines, newLine(catalog)])}>Agregar servicio</Button>}
      </div>
      <div className="stack">
        <fieldset disabled={locked} className="panel stack">
          <legend>Pagos</legend>
          {own ? (
            <div className="choice-row" aria-label="Método de pago">
              {METHODS.map((method) => (
                <Choice key={method} pressed={payments[0].method === method} onSelect={() => updatePayment(payments[0].id, { method })}>
                  {PAYMENT_LABELS[method]}
                </Choice>
              ))}
            </div>
          ) : (
            <>
              {payments.map((payment, index) => (
                <div key={payment.id} className="stack">
                  <label className="lb-field">
                    <span className="lb-field__label">Método de pago {index + 1}</span>
                    <select className="sel" value={payment.method} onChange={(event) => updatePayment(payment.id, { method: event.target.value as PagoBorrador['method'] })}>
                      <option value="">Seleccione un método</option>
                      {METHODS.map((method) => <option value={method} key={method}>{PAYMENT_LABELS[method]}</option>)}
                    </select>
                  </label>
                  {split && (
                    <>
                      <Field label={`Importe del pago ${index + 1} (Bs)`} inputMode="decimal" value={payment.amount} onChange={(event) => updatePayment(payment.id, { amount: event.target.value })} />
                      <Button variant="link" onClick={() => setPayments(payments.filter((item) => item.id !== payment.id))}>Quitar pago</Button>
                    </>
                  )}
                </div>
              ))}
              <Button variant="secondary" onClick={() => setPayments([...payments, newPayment()])}>{split ? 'Agregar pago' : 'Dividir pago'}</Button>
            </>
          )}
          <div className="line">
            <strong>Total de la venta</strong>
            <strong>{validLines ? formatBs(total) : '—'}</strong>
          </div>
          {split && <p className="t-caption">Pagos ingresados {formatBs(paid)}. La suma debe igualar el total de la venta.</p>}
        </fieldset>
        {!validLines && <p className="t-caption">Revise las cantidades, el motivo del descuento y el método de la propina.</p>}
        {!online && <p role="status">Conéctese a internet para enviar la venta.</p>}
        {error && <p role="alert" className="rouge">{error}</p>}
        <Button type="submit" block={own} disabled={!online || saving || (!pending && (!validLines || !balanced))}>
          {saving ? 'Enviando…' : pending ? 'Reintentar envío' : own ? 'Guardar servicio' : 'Guardar venta'}
        </Button>
      </div>
    </form>
  )
}

export function RegistroVentaPage({ token, own }: { token: string; own: boolean }) {
  const [catalog, setCatalog] = useState<Catalogo>()
  const [error, setError] = useState(false)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true
    Promise.all([listServiceNames(token), listSpecialistNames(token, own), own ? [] : listClientes(token)])
      .then(([services, specialists, clients]) => {
        if (active) setCatalog({
          services: services.filter((item) => item.activo),
          specialists: specialists.filter((item) => item.activo),
          clients,
        })
      })
      .catch(() => { if (active) setError(true) })
    return () => { active = false }
  }, [token, own, attempt])

  let content: ReactNode
  if (error) {
    content = (
      <>
        <p role="alert">No se pudo cargar el catálogo.</p>
        <Button onClick={() => { setError(false); setAttempt(attempt + 1) }}>Reintentar carga</Button>
      </>
    )
  } else if (!catalog) {
    content = <p role="status">Cargando catálogo…</p>
  } else if (!catalog.services.length || !catalog.specialists.length) {
    content = <p role="status">{own && !catalog.specialists.length ? 'Su cuenta necesita una ficha activa de especialista.' : 'Necesita servicios y especialistas activos para registrar una venta.'}</p>
  } else {
    content = <SaleForm catalog={catalog} token={token} own={own} />
  }

  return own ? (
    <MobileScreen title="Registrar servicio" backTo={ROUTES.myPayroll} tabs={SPECIALIST_TABS}>
      {content}
    </MobileScreen>
  ) : (
    <WebScreen>
      <div className="row row--between">
        <h1 className="display-lg">Registrar venta</h1>
        <Button variant="secondary" to={ROUTES.webSales}>Volver a ventas</Button>
      </div>
      {content}
    </WebScreen>
  )
}
