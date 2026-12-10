import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { useConnection } from '../../../shared/connection'
import { MobileScreen, ROUTES, WebScreen } from '../../../shared/layout'
import { formatBs, toCents } from '../../../shared/money'
import { Button, Field, Tag } from '../../../shared/ui'
import * as api from '../api/alertas'
import type { Alerta } from '../api/alertas'

type Filtro = 'PENDIENTE' | 'REVISADA' | 'TODAS'

const ORIGEN: Record<string, string> = { linea_venta: 'Venta', venta: 'Venta', cierre_caja: 'Cierre de caja' }
const fechaLocal = (momento: Date) =>
  new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/La_Paz', dateStyle: 'short' }).format(momento)

/** Fracciones como porcentaje e importes en bolivianos; lo demás, tal cual. Un identificador no se muestra. */
function dato(tipo: Alerta['tipo'], valor: string) {
  if (tipo === 'DESCUENTO_EXCEDIDO') return `${String(Math.round(Number(valor) * 1000) / 10).replace('.', ',')} %`
  if (tipo === 'PAGO_DESCUADRADO' || tipo === 'DIFERENCIA_CAJA') return formatBs(toCents(valor))
  if (tipo === 'SIN_CATALOGO') return valor === 'en catálogo' ? valor : 'fuera del catálogo'
  if (tipo === 'EDICION_TARDIA') return valor === 'sin cambios' ? valor : 'anulada después de liquidar'
  return valor
}

export function GuardConectado({ token, mobile }: { token: string; mobile?: boolean }) {
  const { online } = useConnection()
  const [alertas, setAlertas] = useState<Alerta[] | null>(null)
  const [filtro, setFiltro] = useState<Filtro>('PENDIENTE')
  const [rango, setRango] = useState(() => ({
    desde: fechaLocal(new Date(Date.now() - 30 * 86_400_000)), hasta: fechaLocal(new Date()),
  }))
  const [attempt, setAttempt] = useState(0)
  const [loadError, setLoadError] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const pending = useRef(false)

  useEffect(() => {
    let active = true
    api.listar(token)
      .then((lista) => { if (active) setAlertas(lista) })
      .catch(() => { if (active) setLoadError(true) })
    return () => { active = false }
  }, [token, attempt])

  async function run(action: () => Promise<void>) {
    if (pending.current || !online) return
    pending.current = true
    setBusy(true)
    setError('')
    setNotice('')
    try {
      await action()
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'No se pudo completar la operación.')
    } finally {
      pending.current = false
      setBusy(false)
    }
  }

  function analizar(event: FormEvent) {
    event.preventDefault()
    void run(async () => {
      const { nuevas } = await api.analizar(token, rango)
      setAlertas(await api.listar(token))
      setNotice(nuevas ? `Análisis terminado: ${nuevas} alertas nuevas.` : 'Análisis terminado: sin alertas nuevas.')
    })
  }

  const disabled = busy || !online
  const cuenta = (estado: Alerta['estado']) => (alertas ?? []).filter((a) => a.estado === estado).length
  const visibles = (alertas ?? []).filter((a) => filtro === 'TODAS' || a.estado === filtro)
  const pestanas: Array<[Filtro, string]> = [
    ['PENDIENTE', `Por revisar · ${cuenta('PENDIENTE')}`],
    ['REVISADA', `Revisadas · ${cuenta('REVISADA')}`],
    ['TODAS', 'Todas'],
  ]

  const contenido = (
    <>
      <div className="stack" style={{ gap: 'var(--space-2)' }}>
        <p className="eyebrow">Alertas y control de calidad</p>
        {!mobile && <h1 className="display-lg">Lush Guard</h1>}
        <p className="t-body muted measure">
          Las alertas siguen reglas fijas. Una alerta pide una revisión y no cambia ventas, cierres ni liquidaciones.
        </p>
      </div>
      <form className="toolbar" onSubmit={analizar} aria-label="Análisis">
        <Field label="Desde" type="date" required value={rango.desde}
          onChange={(event) => setRango({ ...rango, desde: event.target.value })} />
        <Field label="Hasta" type="date" required value={rango.hasta}
          onChange={(event) => setRango({ ...rango, hasta: event.target.value })} />
        <Button type="submit" variant="secondary" disabled={disabled}>Analizar período</Button>
      </form>
      {!online && <p role="status">Conéctese a internet para analizar o revisar alertas.</p>}
      {busy && <p role="status">Consultando alertas…</p>}
      {notice && <p role="status">{notice}</p>}
      {error && <p role="alert">{error}</p>}
      {loadError && (
        <>
          <p role="alert">No se pudieron cargar las alertas.</p>
          <Button variant="link" onClick={() => { setLoadError(false); setAttempt((n) => n + 1) }}>Reintentar consulta</Button>
        </>
      )}
      {alertas === null && !loadError && <p role="status">Cargando alertas…</p>}
      {alertas && (
        <>
          <div className="row" role="group" aria-label="Estado">
            {pestanas.map(([id, label]) => (
              <Button key={id} variant={filtro === id ? 'secondary' : 'link'} aria-pressed={filtro === id}
                onClick={() => setFiltro(id)}>{label}</Button>
            ))}
          </div>
          <div className="scroll">
            <table className="tbl tbl--web tbl--apilada">
              <thead>
                <tr>
                  <th className="l" scope="col">Regla</th>
                  <th scope="col">Dato observado</th>
                  <th scope="col">Umbral</th>
                  <th className="l" scope="col" style={{ paddingLeft: 'var(--space-5)' }}>Origen</th>
                  <th className="l" scope="col">Estado</th>
                  <th className="l" scope="col">Acción</th>
                </tr>
              </thead>
              <tbody>
                {!visibles.length && <tr><td colSpan={6} className="l">No hay alertas en este estado.</td></tr>}
                {visibles.map((a) => (
                  <tr key={a.id}>
                    <td>
                      {a.detalle.regla}
                      <p className="t-caption">{a.detalle.descripcion}</p>
                    </td>
                    <td data-label="Dato observado">{dato(a.tipo, a.detalle.valor)}</td>
                    <td data-label="Umbral">{dato(a.tipo, a.detalle.umbral)}</td>
                    <td className="l" data-label="Origen" style={{ paddingLeft: 'var(--space-5)' }}>
                      {ORIGEN[a.entidad] ?? a.entidad} · {fechaLocal(new Date(a.creada_en)).split('-').reverse().join('/')}
                    </td>
                    <td className="l">
                      <Tag tone={a.estado === 'PENDIENTE' ? 'rouge' : 'ok'}>{a.estado === 'PENDIENTE' ? 'Por revisar' : 'Revisada'}</Tag>
                    </td>
                    <td className="l">
                      {a.estado === 'PENDIENTE' && (
                        <Button variant="secondary" className="btn-compact" disabled={disabled}
                          onClick={() => void run(async () => {
                            await api.revisar(token, a.id)
                            setAlertas(await api.listar(token))
                            setFiltro('TODAS')
                          })}>Marcar revisada</Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  )
  return mobile
    ? <MobileScreen title="Lush Guard" backTo={ROUTES.home}>{contenido}</MobileScreen>
    : <WebScreen>{contenido}</WebScreen>
}
