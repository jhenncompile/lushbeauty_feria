import { useEffect, useRef, useState } from 'react'
import { useConnection } from '../../../shared/connection'
import { ADMIN_TABS, MobileScreen, ROUTES, SPECIALIST_TABS, WebScreen } from '../../../shared/layout'
import { Button, Panel, Tag } from '../../../shared/ui'
import * as api from '../api/nomina'
import type { DeduccionEntrada, Detalle, Liquidacion } from '../api/nomina'
import { AccionesNomina, GenerarNomina } from '../components/AccionesNomina'
import { DetalleNomina } from '../components/DetalleNomina'
import { bs, ESTADOS, periodo } from '../presentacion'
import { InstrumentacionNomina } from '../components/InstrumentacionNomina'

function message(error: unknown) {
  return error instanceof Error ? error.message : 'No se pudo completar la operación.'
}

export function NominaConectada({ token, mobile, initialId }: { token: string; mobile?: boolean; initialId?: string }) {
  const { online } = useConnection()
  const [rows, setRows] = useState<Liquidacion[] | null>(null)
  const [item, setItem] = useState<Detalle | null>(null)
  const [people, setPeople] = useState<Awaited<ReturnType<typeof api.especialistas>>>([])
  const [names, setNames] = useState(new Map<string, string>())
  const [attempt, setAttempt] = useState(0)
  const [loadError, setLoadError] = useState(false)
  const [catalogError, setCatalogError] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const pending = useRef(false)

  useEffect(() => {
    let active = true
    Promise.all([
      api.listar(token),
      api.especialistas(token).catch(() => null),
      api.servicios(token).catch(() => []),
      initialId ? api.detalle(token, initialId).catch(() => null) : null,
    ]).then(([data, specialists, services, initial]) => {
      if (!active) return
      setRows(data)
      setPeople(specialists ?? [])
      setCatalogError(!specialists)
      setNames(new Map(services.map((service) => [service.id, service.nombre])))
      if (initial) setItem(initial)
      if (initialId && !initial) setError('No se pudo consultar la liquidación solicitada.')
    }).catch(() => { if (active) setLoadError(true) })
    return () => { active = false }
  }, [token, initialId, attempt])

  const personName = (id: string) => people.find((person) => person.id === id)?.nombre ?? 'Especialista'

  function accept(detail: Detalle) {
    setItem(detail)
    setRows((current) => {
      const others = (current ?? []).filter((row) => row.id !== detail.id)
      return [detail, ...others].sort((a, b) => b.periodo_inicio.localeCompare(a.periodo_inicio))
    })
  }

  async function run(action: () => Promise<void>) {
    if (pending.current || !online) return false
    pending.current = true
    setBusy(true)
    setError('')
    setNotice('')
    try {
      await action()
      return true
    } catch (failure) {
      setError(message(failure))
      return false
    } finally {
      pending.current = false
      setBusy(false)
    }
  }

  async function deduct(body: DeduccionEntrada) {
    if (!item) return false
    return run(async () => {
      try {
        await api.deducir(token, body)
      } catch (failure) {
        if (failure instanceof api.NominaError && (failure.status === 0 || failure.status === 408 || failure.status >= 500)) {
          throw new Error('No se pudo verificar si se registró la deducción. Consulte el detalle antes de volver a ingresarla.', { cause: failure })
        }
        throw failure
      }
      try {
        accept(await api.generar(token, { especialista_id: body.especialista_id, fecha: body.fecha }))
        setNotice('Deducción registrada.')
      } catch {
        setNotice('Deducción registrada. Recalcule el borrador para revisar el nuevo total.')
      }
    })
  }

  function retry() {
    setRows(null)
    setLoadError(false)
    setCatalogError(false)
    setAttempt((value) => value + 1)
  }

  const disabled = busy || !online
  const content = (
    <>
      <div className="row row--between">
        <h1 className={mobile ? 't-headline' : 'display-lg'}>Liquidación semanal</h1>
        <Button variant="secondary" disabled={disabled || !rows?.length} onClick={() => void run(async () => {
          api.descargar(await api.xlsx(token, item ?? undefined), 'liquidaciones.xlsx')
        })}>{item ? 'Exportar semana XLSX' : 'Exportar historial XLSX'}</Button>
      </div>
      {!online && <p role="status">Conéctese a internet para consultar o cambiar la liquidación.</p>}
      {busy && <p role="status">Consultando nómina…</p>}
      {notice && <p role="status">{notice}</p>}
      {error && <p role="alert">{error}</p>}
      {loadError && <p role="alert">No se pudo cargar el historial de liquidaciones.</p>}
      {catalogError && <p role="alert">No se pudo cargar el catálogo de especialistas.</p>}
      {(loadError || catalogError) && <Button variant="link" disabled={disabled} onClick={retry}>Reintentar carga</Button>}
      {rows === null && !loadError && <p role="status">Cargando liquidaciones…</p>}
      {rows !== null && (
        <div className={mobile ? 'stack' : 'cols cols--12'}>
          <div className="stack">
            {!catalogError && (
              <details>
                <summary>Generar un borrador</summary>
                <GenerarNomina opciones={people} disabled={disabled || !people.some((p) => p.activo)}
                  onGenerate={(body) => void run(async () => { accept(await api.generar(token, body)) })} />
              </details>
            )}
            <section className="stack" aria-labelledby="historial-nomina">
              <h2 className="t-headline" id="historial-nomina">Historial</h2>
              {!rows.length && <p>Aún no hay liquidaciones registradas.</p>}
              <div className="lista">
              {rows.map((row) => (
                <div className="line" key={row.id}>
                  <Button variant="link" disabled={disabled} onClick={() => void run(async () => {
                    accept(await api.detalle(token, row.id))
                  })}>{personName(row.especialista_id)} · {periodo(row)}</Button>
                  <Tag>{ESTADOS[row.estado]}</Tag>
                </div>
              ))}
              </div>
            </section>
            <details>
              <summary>Medición del piloto</summary>
              <InstrumentacionNomina seleccion={item} />
            </details>
          </div>
          {item && (
            <Panel className="lista">
              <div className="row row--between">
                <h2 className="t-headline">{personName(item.especialista_id)}</h2>
                <Tag tone={item.estado === 'BORRADOR' ? undefined : 'ok'}>{ESTADOS[item.estado]}</Tag>
              </div>
              <p className="t-caption">{periodo(item)}</p>
              {item.estado === 'BORRADOR' && <Button variant="link" disabled={disabled} onClick={() => void run(async () => {
                accept(await api.generar(token, { especialista_id: item.especialista_id, fecha: item.periodo_inicio }))
              })}>Recalcular borrador</Button>}
              <DetalleNomina item={item} nombres={names} />
              <AccionesNomina key={item.id} item={item} disabled={disabled} onDeduct={deduct}
                onApprove={() => void run(async () => {
                  accept(await api.aprobar(token, item.id))
                  setNotice('Liquidación aprobada.')
                })}
                onPay={() => void run(async () => {
                  accept({ ...item, ...await api.pagar(token, item.id) })
                  setNotice('Pago registrado.')
                })}
                onDownload={() => void run(async () => {
                  api.descargar(await api.pdf(token, item.id, false), `liquidacion-${item.periodo_inicio}.pdf`)
                })} />
            </Panel>
          )}
        </div>
      )}
    </>
  )

  return mobile
    ? <MobileScreen title="Nómina" backTo={ROUTES.home} tabs={ADMIN_TABS}>{content}</MobileScreen>
    : <WebScreen>{content}</WebScreen>
}

export function MiNominaConectada({ token }: { token: string }) {
  const [rows, setRows] = useState<Liquidacion[] | null>(null)
  const [selectedId, setSelectedId] = useState('')
  const [detail, setDetail] = useState<Detalle | null>(null)
  const [names, setNames] = useState(new Map<string, string>())
  const [loadError, setLoadError] = useState('')
  const [detailError, setDetailError] = useState('')
  const [downloadError, setDownloadError] = useState('')
  const [downloading, setDownloading] = useState(false)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true
    Promise.all([api.listar(token, true), api.servicios(token).catch(() => [])])
      .then(([history, services]) => {
        if (!active) return
        setRows(history)
        setSelectedId(history[0]?.id ?? '')
        setNames(new Map(services.map((service) => [service.id, service.nombre])))
      }).catch((error) => { if (active) setLoadError(message(error)) })
    return () => { active = false }
  }, [token, attempt])

  useEffect(() => {
    if (!selectedId) return
    let active = true
    api.detalle(token, selectedId, true)
      .then((data) => { if (active) setDetail(data) })
      .catch((error) => { if (active) setDetailError(message(error)) })
    return () => { active = false }
  }, [token, selectedId, attempt])

  async function download() {
    if (!detail || downloading) return
    setDownloading(true)
    setDownloadError('')
    try {
      api.descargar(await api.pdf(token, detail.id, true), `liquidacion-${detail.periodo_inicio}.pdf`)
    } catch (error) {
      setDownloadError(message(error))
    } finally {
      setDownloading(false)
    }
  }

  return (
    <MobileScreen tabs={SPECIALIST_TABS}>
      <h1 className="t-headline">Mi liquidación</h1>
      {(loadError || detailError) && (
        <>
          <p role="alert">{loadError || detailError}</p>
          <Button variant="link" onClick={() => {
            setLoadError('')
            setDetailError('')
            setAttempt((value) => value + 1)
          }}>Reintentar consulta</Button>
        </>
      )}
      {rows === null && !loadError && <p role="status">Cargando sus liquidaciones…</p>}
      {rows?.length === 0 && <p>Aún no tiene liquidaciones aprobadas.</p>}
      {!!rows?.length && (
        <label className="lb-field">
          <span className="lb-field__label">Semana</span>
          <select className="sel" value={selectedId} onChange={(event) => {
            setSelectedId(event.target.value)
            setDetail(null)
            setDetailError('')
            setDownloadError('')
          }}>
            {rows.map((row) => <option key={row.id} value={row.id}>{periodo(row)} · {ESTADOS[row.estado]} · {bs(row.neto)}</option>)}
          </select>
        </label>
      )}
      {selectedId && !detail && !detailError && <p role="status">Cargando detalle…</p>}
      {detail && (
        <>
          <DetalleNomina item={detail} nombres={names} />
          <Button block disabled={downloading} onClick={() => void download()}>Descargar PDF</Button>
          {downloadError && <p role="alert">{downloadError}</p>}
        </>
      )}
    </MobileScreen>
  )
}
