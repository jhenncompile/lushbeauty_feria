import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { useConnection } from '../../../shared/connection'
import { ROUTES, WebScreen } from '../../../shared/layout'
import { formatBs, toCents } from '../../../shared/money'
import { Button, Field, Stat } from '../../../shared/ui'
import * as api from '../api/panel'
import type { Filtro, Panel } from '../api/panel'
import { wholePercent } from '../domain/metrics'

const METODOS: Record<string, string> = { EFECTIVO: 'Efectivo', QR: 'QR', TRANSFERENCIA: 'Transferencia', TARJETA: 'Tarjeta' }
const bs = (monto: string) => formatBs(toCents(monto))
const hoy = () => new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/La_Paz', dateStyle: 'short' }).format(new Date())

/** `enlaces`: solo quien puede abrir los reportes fuente (la administradora). */
export function PanelConectado({ token, enlaces }: { token: string; enlaces: boolean }) {
  const { online } = useConnection()
  const [filtro, setFiltro] = useState<Filtro>(() => ({ desde: `${hoy().slice(0, 8)}01`, hasta: hoy() }))
  const [borrador, setBorrador] = useState(filtro)
  const [datos, setDatos] = useState<Panel | null>(null)
  const [personas, setPersonas] = useState<Panel['por_especialista']>([])
  const [error, setError] = useState('')
  const [catalogo, setCatalogo] = useState<Array<{ id: string; nombre: string }>>([])
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true
    // Sin la lista de servicios el panel sigue sirviendo: solo queda sin ese filtro.
    api.servicios(token).then((lista) => { if (active) setCatalogo(lista) }).catch(() => {})
    return () => { active = false }
  }, [token])

  useEffect(() => {
    let active = true
    api.panel(token, filtro)
      .then((respuesta) => {
        if (!active) return
        setDatos(respuesta)
        if (!filtro.especialista_id && !filtro.servicio_id) setPersonas(respuesta.por_especialista)
      })
      .catch((failure: Error) => { if (active) setError(failure.message) })
    return () => { active = false }
  }, [token, filtro, attempt])

  function consultar(nuevo: Filtro) {
    setDatos(null)
    setError('')
    setFiltro(nuevo)
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    consultar({ ...borrador })
  }

  const metodos = Object.entries(datos?.por_metodo ?? {})
  const cobrado = metodos.reduce((total, [, monto]) => total + toCents(monto), 0)

  return (
    <WebScreen>
      <div className="stack" style={{ gap: 'var(--space-2)' }}>
        <p className="eyebrow">Ventas confirmadas</p>
        <h1 className="display-lg">Panel financiero</h1>
        <p className="t-body muted measure">Lo anulado y lo pendiente de revisión no se suma.</p>
      </div>
      <form className="toolbar" onSubmit={submit} aria-label="Filtros">
        <Field label="Desde" type="date" required value={borrador.desde}
          onChange={(event) => setBorrador({ ...borrador, desde: event.target.value })} />
        <Field label="Hasta" type="date" required value={borrador.hasta}
          onChange={(event) => setBorrador({ ...borrador, hasta: event.target.value })} />
        <label className="lb-field">
          <span className="lb-field__label">Especialista</span>
          <select className="sel" value={borrador.especialista_id ?? ''}
            onChange={(event) => setBorrador({ ...borrador, especialista_id: event.target.value || undefined })}>
            <option value="">Todo el salón</option>
            {personas.map((p) => <option key={p.especialista_id} value={p.especialista_id}>{p.nombre ?? 'Especialista'}</option>)}
          </select>
        </label>
        <label className="lb-field">
          <span className="lb-field__label">Servicio</span>
          <select className="sel" value={borrador.servicio_id ?? ''}
            onChange={(event) => setBorrador({ ...borrador, servicio_id: event.target.value || undefined })}>
            <option value="">Todos los servicios</option>
            {catalogo.map((s) => <option key={s.id} value={s.id}>{s.nombre}</option>)}
          </select>
        </label>
        <Button type="submit" variant="secondary" disabled={!online}>Consultar período</Button>
      </form>
      {!online && <p role="status">Conéctese a internet para consultar el panel.</p>}
      {!datos && !error && <p role="status">Cargando panel…</p>}
      {error && (
        <>
          <p role="alert">{error}</p>
          <Button variant="link" onClick={() => { setError(''); setAttempt((n) => n + 1) }}>Reintentar consulta</Button>
        </>
      )}
      {datos && !datos.hay_datos && (
        <p role="status">No hay ventas confirmadas en este período. Cambie las fechas o registre una venta.</p>
      )}
      {datos?.hay_datos && (
        <div className="lista stack stack--lg">
          <section className="stack" aria-label="Resumen">
            <div className="grid grid--stats">
              <Stat label="Ventas brutas" value={bs(datos.bruto)} delta={`${datos.servicios} servicios en ${datos.ventas} ventas`} />
              <Stat label="Cobrado neto" value={bs(datos.cobrado)} />
              <Stat label="Descuentos" value={bs(datos.descuentos)}
                delta={datos.descuento_pct === null ? undefined
                  : `${String(Math.round(Number(datos.descuento_pct) * 1000) / 10).replace('.', ',')} % del bruto`} />
              <Stat label="Comisiones" value={bs(datos.comisiones)} delta="Según la regla vigente de cada venta" />
              <Stat label="Propinas" value={bs(datos.propinas)} />
            </div>
            {enlaces && (
              <div className="row">
                <Button variant="link" to={ROUTES.webSales}>Ver ventas</Button>
                <Button variant="link" to={ROUTES.webPayroll}>Ver nómina</Button>
              </div>
            )}
          </section>
          <div className="cols cols--12">
          {metodos.length > 0 && (
            <section aria-labelledby="sec-metodo">
              <p className="eyebrow" id="sec-metodo">Cobrado por método de pago</p>
              <div style={{ marginTop: 'var(--space-3)', borderTop: '1px solid var(--ink)' }}>
                {metodos.map(([metodo, monto]) => (
                  <div className="bar-row" key={metodo}>
                    <span className="t-body">{METODOS[metodo] ?? metodo}</span>
                    <div className="bar-track" aria-hidden="true">
                      <div className="bar-fill" style={{ width: `${wholePercent(toCents(monto), cobrado)}%` }} />
                    </div>
                    <span className="line__value--md">{bs(monto)}</span>
                  </div>
                ))}
              </div>
              {enlaces && <Button variant="link" to={ROUTES.webCash}>Ver caja</Button>}
            </section>
          )}
          <section aria-labelledby="sec-especialista">
            <p className="eyebrow" id="sec-especialista">Por especialista</p>
            <div className="scroll" style={{ marginTop: 'var(--space-3)' }}>
              <table className="tbl tbl--web">
                <thead>
                  <tr>
                    <th className="l" scope="col">Especialista</th>
                    <th scope="col">Servicios</th>
                    <th scope="col">Bruto</th>
                    <th scope="col">Descuento</th>
                    <th scope="col">Cobrado</th>
                    <th scope="col">Comisión</th>
                    <th scope="col">Propinas</th>
                  </tr>
                </thead>
                <tbody>
                  {datos.por_especialista.map((p) => (
                    <tr key={p.especialista_id}>
                      <td>{p.nombre ?? 'Especialista'}</td>
                      <td>{p.servicios}</td>
                      <td>{bs(p.bruto)}</td>
                      <td>{bs(p.descuentos)}</td>
                      <td>{bs(p.cobrado)}</td>
                      <td>{bs(p.comisiones)}</td>
                      <td>{bs(p.propinas)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
          </div>
        </div>
      )}
    </WebScreen>
  )
}
