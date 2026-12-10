import { useEffect, useRef, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { useConnection } from '../../../shared/connection'
import { MobileScreen, ROUTES, SPECIALIST_TABS, WebScreen } from '../../../shared/layout'
import { formatBs, toCents } from '../../../shared/money'
import { readCatalog, useOfflineQueue, writeCatalog } from '../../offline'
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

function SaleForm({ catalog, token, own }: { catalog: Catalogo; token?: string; own: boolean }) {
  const { online } = useConnection()
  const offline = useOfflineQueue()
  const [lines, setLines] = useState(() => [newLine(catalog)])
  const [payments, setPayments] = useState(() => [newPayment()])
  const [clientId, setClientId] = useState('')
  const [pending, setPending] = useState<VentaEntrada>()
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [receipt, setReceipt] = useState<SaleRow>()
  const [queuedId, setQueuedId] = useState<string>()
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
    if ((!offline.durable && !online) || submitting.current || (!pending && (!validLines || !balanced))) return
    const body = pending ?? { uuid_cliente: crypto.randomUUID(), cliente_id: clientId || null, lineas, pagos }

    submitting.current = true
    setSaving(true)
    setError('')
    try {
      if (offline.durable) {
        const label = catalog.services.find((item) => item.id === lines[0].serviceId)?.nombre ?? 'Servicio'
        await offline.persist({ id: body.uuid_cliente, label, amountCents: total }, {
          ...body,
          origen: online && token ? 'WEB' : 'PWA_OFFLINE',
          fecha_servicio: new Date().toISOString(),
          lineas: body.lineas.map((line) => ({
            ...line,
            precio_lista_esperado: catalog.services.find((item) => item.id === line.servicio_id)?.precio_lista,
          })),
        })
        setQueuedId(body.uuid_cliente)
        return
      }
      if (!token) return
      const venta = await registrarVenta(token, body)
      setReceipt(toSaleRow(venta, {
        service: (id) => catalog.services.find((item) => item.id === id)?.nombre,
        specialist: (id) => catalog.specialists.find((item) => item.id === id)?.nombre,
      }))
      setPending(undefined)
    } catch (failure) {
      if (offline.durable) {
        setError('No se pudo guardar la venta en este dispositivo. Revise el almacenamiento y vuelva a intentar.')
        return
      }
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

  function nextSale() {
    setReceipt(undefined)
    setQueuedId(undefined)
    setLines([newLine(catalog)])
    setPayments([newPayment()])
    setClientId('')
  }

  if (queuedId) {
    const item = offline.queue.find((row) => row.id === queuedId)
    const venta = item?.response as Parameters<typeof toSaleRow>[0] | undefined
    const confirmed = item?.status === 'confirmada'
    const detail = confirmed && venta ? toSaleRow(venta, {
      service: (id) => catalog.services.find((service) => service.id === id)?.nombre,
      specialist: (id) => catalog.specialists.find((person) => person.id === id)?.nombre,
    }).detail : undefined
    return (
      <section className="panel stack">
        <h2 className="t-headline" role="status">
          {confirmed ? 'Venta confirmada' : item?.status === 'revision' ? 'Venta pendiente de revisión' : 'Venta guardada en este dispositivo'}
        </h2>
        {!confirmed && <p>Sin confirmación del servidor. Consulte el estado en la cola de envío.</p>}
        {item?.error && <p className="t-caption">{item.error}</p>}
        {detail && <DetalleVenta detail={detail} />}
        <Button onClick={nextSale}>Registrar otra venta</Button>
        <Button variant="secondary" to={ROUTES.sync}>Ver cola de envío</Button>
      </section>
    )
  }

  if (receipt?.detail) {
    return (
      <section className="panel stack" aria-label="Comprobante de venta">
        <h2 className="t-headline" role="status">{saleState[receipt.status]}</h2>
        <DetalleVenta detail={receipt.detail} />
        <div className="row">
          <Button onClick={nextSale}>Registrar otra venta</Button>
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
        <div className="registro-pie stack">
        <p className="t-label num" aria-hidden="true">{validLines ? formatBs(total) : '—'}</p>
        {!validLines && <p className="t-caption">Revise las cantidades, el motivo del descuento y el método de la propina.</p>}
        {!online && <p role="status">{offline.durable ? 'La venta se guardará en este dispositivo.' : 'Conéctese a internet para enviar la venta.'}</p>}
        {error && <p role="alert" className="rouge">{error}</p>}
        <Button type="submit" block={own} disabled={(!offline.durable && !online) || saving || (!pending && (!validLines || !balanced))}>
          {saving ? 'Enviando…' : pending ? 'Reintentar envío' : own ? 'Guardar servicio' : 'Guardar venta'}
        </Button>
        </div>
      </div>
    </form>
  )
}

export function RegistroVentaPage({ token, own, scope }: { token?: string; own: boolean; scope?: string }) {
  const { online } = useConnection()
  const [catalog, setCatalog] = useState<Catalogo>()
  const [error, setError] = useState(false)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true
    async function load() {
      if (scope) {
        const stored = await readCatalog<Catalogo>(scope).catch(() => undefined)
        if (active && stored) setCatalog(stored)
        if (!online || !token) {
          if (active) setError(!stored)
          return
        }
      }
      if (!token) return
      const [services, specialists, clients] = await Promise.all([
        listServiceNames(token), listSpecialistNames(token, own), own ? [] : listClientes(token),
      ])
      const next = { services: services.filter((item) => item.activo), specialists: specialists.filter((item) => item.activo), clients }
      if (scope) await writeCatalog(scope, next).catch(() => undefined)
      if (active) {
        setCatalog(next)
        setError(false)
      }
    }
    void load().catch(() => { if (active) setError(true) })
    return () => { active = false }
  }, [token, own, scope, online, attempt])

  let content: ReactNode
  if (error && !catalog) {
    content = (
      <>
        <p role="alert">{scope ? 'Conéctese e inicie sesión para cargar el catálogo de esta cuenta.' : 'No se pudo cargar el catálogo.'}</p>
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
      {!token && <Button to={ROUTES.login}>Iniciar sesión para sincronizar</Button>}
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
