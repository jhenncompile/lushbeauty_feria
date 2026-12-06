import { useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { useConnection } from '../../../shared/connection'
import { MobileScreen, ROUTES, WebScreen } from '../../../shared/layout'
import { formatBs, toCents } from '../../../shared/money'
import { Button, Field, Panel } from '../../../shared/ui'
import * as api from '../api/insight'
import type { Respuesta } from '../api/insight'

const FUENTES = { caja: ROUTES.webCash, nomina: ROUTES.webPayroll, panel: ROUTES.webPanel, guard: ROUTES.webGuard }
const SUGERIDAS = [
  '¿Cuánto se cobró en caja este mes?',
  '¿Cómo se distribuye el cobro por método de pago este mes?',
  '¿Cómo se compone la liquidación del mes pasado?',
  'Compare las comisiones de este mes',
  '¿Hay alertas pendientes de este mes?',
]

export function InsightConectado({ token, mobile }: { token: string; mobile?: boolean }) {
  const { online } = useConnection()
  const [pregunta, setPregunta] = useState('')
  const [charla, setCharla] = useState<Array<{ pregunta: string; respuesta: Respuesta }>>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const pending = useRef(false)

  async function enviar(texto: string) {
    if (pending.current || !online || !texto.trim()) return
    pending.current = true
    setBusy(true)
    setError('')
    try {
      const respuesta = await api.preguntar(token, texto.trim())
      setCharla((actual) => [...actual, { pregunta: texto.trim(), respuesta }])
      setPregunta('')
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'No se pudo responder.')
    } finally {
      pending.current = false
      setBusy(false)
    }
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    void enviar(pregunta)
  }

  const disabled = busy || !online

  const contenido = (
    <>
      <div className="stack" style={{ gap: 'var(--space-2)' }}>
        <p className="eyebrow">Asistente financiero</p>
        {!mobile && <h1 className="display-lg">Lush Insight</h1>}
        <p className="t-body muted measure">
          Responde cinco tipos de consulta con cifras de sus reportes. No modifica registros ni autoriza pagos.
        </p>
      </div>
      <div className="cols cols--21">
        <section className="stack--lg stack">
          <div className="stack" aria-live="polite">
            {charla.map(({ pregunta: hecha, respuesta }, index) => (
              <Panel key={index}>
                <p className="eyebrow">{hecha}</p>
                <p className="t-body">{respuesta.texto}</p>
                {respuesta.cifras.map((c) => (
                  <div className="line" key={c.etiqueta}>
                    <span className="line__label">{c.etiqueta}</span>
                    <span className="line__value--md">{c.tipo === 'dinero' ? formatBs(toCents(c.valor)) : c.valor}</span>
                  </div>
                ))}
                {respuesta.fuente && respuesta.estado === 'respondida' && (
                  <Button variant="link" to={FUENTES[respuesta.fuente]}>Ver reporte fuente</Button>
                )}
              </Panel>
            ))}
          </div>
          {!online && <p role="status">Conéctese a internet para consultar.</p>}
          {busy && <p role="status">Consultando los reportes…</p>}
          {error && <p role="alert">{error}</p>}
          <form className="stack" onSubmit={submit}>
            <Field label="Su pregunta" value={pregunta} maxLength={300}
              hint="Nombre el período: «este mes», «la semana pasada» o «del 01/03/2026 al 15/03/2026»."
              onChange={(event) => setPregunta(event.target.value)} />
            <Button type="submit" disabled={disabled}>Preguntar</Button>
          </form>
        </section>
        <aside className="stack">
          <p className="eyebrow">Preguntas sugeridas</p>
          {SUGERIDAS.map((texto) => (
            <Button key={texto} variant="link" disabled={disabled} onClick={() => void enviar(texto)}>{texto}</Button>
          ))}
        </aside>
      </div>
    </>
  )
  return mobile
    ? <MobileScreen title="Lush Insight" backTo={ROUTES.home}>{contenido}</MobileScreen>
    : <WebScreen>{contenido}</WebScreen>
}
