import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { useConnection } from '../../../shared/connection'
import { ADMIN_TABS, MobileScreen, ROUTES, WebScreen } from '../../../shared/layout'
import { formatBs, parseAmountToCents, toCents } from '../../../shared/money'
import { Button, Dialog, Field, Panel, Segmentos } from '../../../shared/ui'
import { aprobarCierre, CajaError, expectedFor, fechaCierre, isoDay, LABEL, listCierres, postCierre } from '../api/caja'
import type { CierreApi } from '../api/caja'
import { HistorialCierres } from '../components/HistorialCierres'
import type { ExpectedByMethod } from '../domain/reconcile'
import { DiffText } from './DiffText'

const MAX_CENTS = 999_999_999_999
interface Input { amount: string; reason: string }
type Confirmation = { kind: 'register' } | { kind: 'approve'; row: CierreApi }

function merge(current: CierreApi[], update: CierreApi[]) {
  const byId = new Map(current.map((row) => [row.id, row]))
  for (const row of update) byId.set(row.id, row)
  return Array.from(byId.values())
}

export function CajaConectada({ token, mobile }: { token: string; mobile?: boolean }) {
  const { online } = useConnection()
  const [day] = useState(() => isoDay(new Date()))
  const [expected, setExpected] = useState<ExpectedByMethod[] | null>(null)
  const [history, setHistory] = useState<CierreApi[] | null>(null)
  const [draft, setDraft] = useState<Record<string, Input>>({})
  const [attempted, setAttempted] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [loadError, setLoadError] = useState(false)
  const [historyError, setHistoryError] = useState(false)
  const [actionError, setActionError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const [confirmation, setConfirmation] = useState<Confirmation>()
  const pending = useRef(false)

  useEffect(() => {
    let active = true
    expectedFor(token, day)
      .then((rows) => { if (active) setExpected(rows) })
      .catch(() => { if (active) setLoadError(true) })
    listCierres(token)
      .then((rows) => { if (active) setHistory(rows) })
      .catch(() => { if (active) setHistoryError(true) })
    return () => { active = false }
  }, [token, day, attempt])

  const today = (history ?? []).filter((row) => row.fecha === day)
  const methods = (expected ?? []).map(({ method, cents }) => {
    const saved = today.find((row) => LABEL[row.metodo] === method)
    const stored = { amount: saved?.declarado ?? '', reason: saved?.justificacion ?? '' }
    const input = saved?.aprobado ? stored : draft[method] ?? stored
    const counted = parseAmountToCents(input.amount)
    const currentExpected = saved?.aprobado ? toCents(saved.esperado) : cents
    const difference = counted === null ? null : counted - currentExpected
    const optional = method === 'Tarjeta' && cents === 0 && !saved && !input.amount.trim()
    return { method, input, counted, currentExpected, difference, optional, approved: saved?.aprobado === true }
  })
  const toRegister = methods.filter((row) => !row.approved && !row.optional)
  const invalid = toRegister.some(({ counted, difference, input }) =>
    counted === null || counted > MAX_CENTS || (difference !== 0 && !input.reason.trim()))
  const blocked = busy || !online
  const ready = expected !== null && history !== null

  function change(method: string, value: Input) {
    setDraft((current) => ({ ...current, [method]: value }))
  }

  function requestSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setAttempted(true)
    if (!blocked && ready && toRegister.length && !invalid) setConfirmation({ kind: 'register' })
  }

  async function confirm() {
    if (!confirmation || !online || pending.current) return
    const operation = confirmation
    setConfirmation(undefined)
    pending.current = true
    setBusy(true)
    setNotice('')
    setActionError('')
    try {
      if (operation.kind === 'register') {
        const saved = await postCierre(token, day, toRegister.map((row) => ({
          method: row.method,
          cents: row.counted ?? 0,
          justification: row.input.reason.trim(),
        })))
        setHistory((current) => merge(current ?? [], saved))
        setDraft({})
        setAttempted(false)
        setNotice('Conteo registrado. Puede aprobar los métodos desde el historial.')
      } else {
        let approved: CierreApi
        try {
          approved = await aprobarCierre(token, operation.row.id)
        } catch (failure) {
          // La escritura puede haber llegado aunque la respuesta se pierda o el API rechace un segundo envío.
          const refreshed = await listCierres(token).catch(() => null)
          const stored = refreshed?.find((row) => row.id === operation.row.id && row.aprobado)
          if (refreshed) setHistory(refreshed)
          if (!stored) throw failure
          approved = stored
        }
        setHistory((current) => merge(current ?? [], [approved]))
        setDraft((current) => {
          const next = { ...current }
          delete next[LABEL[approved.metodo]]
          return next
        })
        setNotice(`Cierre de ${LABEL[approved.metodo]} aprobado.`)
      }
    } catch (error) {
      if (operation.kind === 'register' && error instanceof CajaError && error.status === 409) {
        const refreshed = await listCierres(token).catch(() => null)
        if (refreshed) setHistory(refreshed)
      }
      setActionError(error instanceof Error ? error.message : 'No se pudo completar la operación.')
    } finally {
      pending.current = false
      setBusy(false)
    }
  }

  function retry() {
    setExpected(null)
    setHistory(null)
    setLoadError(false)
    setHistoryError(false)
    setAttempt((count) => count + 1)
  }

  const content = (
    <>
      <div className="stack">
        <p className="eyebrow">{fechaCierre(day)}</p>
        <h1 className={mobile ? 't-headline' : 'display-lg'}>Cierre de caja</h1>
      </div>
      {!online && <p role="status">Conéctese a internet para registrar o aprobar un cierre.</p>}
      {((!expected && !loadError) || (!history && !historyError)) && <p role="status">Cargando caja…</p>}
      {busy && <p role="status">Guardando en caja…</p>}
      {notice && <p role="status">{notice}</p>}
      {actionError && <p role="alert">{actionError}</p>}
      {loadError && <p role="alert">No se pudo consultar el esperado del día.</p>}
      {historyError && <p role="alert">No se pudo consultar el historial de cierres.</p>}
      {(loadError || historyError) && <Button variant="link" disabled={blocked} onClick={retry}>Reintentar consulta</Button>}
      {(() => {
        const conteo = (
          <>
        {ready && (
          <form className="stack" onSubmit={requestSave} aria-labelledby="conteo-caja">
            <h2 className="t-headline" id="conteo-caja">Conteo del día</h2>
            <div className="grid grid--conteo">
            {methods.map((row) => (
              <Panel key={row.method}>
                <div>
                  <strong>{row.method}</strong>
                  <p className="t-caption">Esperado {formatBs(row.currentExpected)}</p>
                </div>
                <Field label={`${row.method} declarad${row.method === 'Transferencia' || row.method === 'Tarjeta' ? 'a' : 'o'} (Bs)`}
                  inputMode="decimal" disabled={row.approved || blocked} value={row.input.amount}
                  hint={row.optional ? 'Opcional si no hubo cobros con tarjeta.' : undefined}
                  error={attempted && !row.optional && !row.approved && (row.counted === null || row.counted > MAX_CENTS)
                    ? 'Ingrese un importe válido, incluido cero.' : undefined}
                  onChange={(event) => change(row.method, { ...row.input, amount: event.target.value })} />
                {row.difference !== null && (
                  <DiffText cents={row.difference} status={row.difference === 0 ? 'conciliado' : row.difference < 0 ? 'falta' : 'sobra'} />
                )}
                {row.difference !== null && row.difference !== 0 && (
                  <Field label={`Justificación de ${row.method}`} value={row.input.reason} disabled={row.approved || blocked}
                    error={attempted && !row.input.reason.trim() ? 'Explique la diferencia.' : undefined}
                    onChange={(event) => change(row.method, { ...row.input, reason: event.target.value })} />
                )}
              </Panel>
            ))}
            </div>
            {toRegister.length > 0 && (
              <div className="registro-pie"><Button type="submit" disabled={blocked}>Guardar conteo</Button></div>
            )}
          </form>
        )}
          </>
        )
        const cierres = (
          <>
        {history && <HistorialCierres rows={history} day={day} disabled={blocked}
          onApprove={(row) => setConfirmation({ kind: 'approve', row })} />}
          </>
        )
        return mobile
          ? <Segmentos label="Secciones de caja" items={[
              { id: 'conteo', label: 'Conteo', content: conteo },
              { id: 'historial', label: 'Historial', content: cierres },
            ]} />
          : <div className="cols"><div className="lista">{conteo}</div>{cierres}</div>
      })()}
      <Dialog open={Boolean(confirmation)} onClose={() => setConfirmation(undefined)}
        title={confirmation?.kind === 'approve' ? `¿Aprobar el cierre de ${LABEL[confirmation.row.metodo]}?` : '¿Guardar el conteo?'}
        actions={
          <>
            <Button variant="link" onClick={() => setConfirmation(undefined)}>Cancelar</Button>
            <Button disabled={blocked} onClick={() => void confirm()}>
              {confirmation?.kind === 'approve' ? 'Confirmar aprobación' : 'Confirmar conteo'}
            </Button>
          </>
        }>
        {confirmation?.kind === 'approve' ? (
          <p>
            {fechaCierre(confirmation.row.fecha)} · Esperado {formatBs(toCents(confirmation.row.esperado))} ·{' '}
            Declarado {formatBs(toCents(confirmation.row.declarado))}.
            La aprobación deja este método de solo lectura.
          </p>
        ) : <p>El conteo quedará pendiente de aprobación por método.</p>}
      </Dialog>
    </>
  )
  return mobile
    ? <MobileScreen title="Caja" backTo={ROUTES.home} tabs={ADMIN_TABS}>{content}</MobileScreen>
    : <WebScreen>{content}</WebScreen>
}
