import { useEffect, useRef, useState } from 'react'
import { useConnection } from '../../../shared/connection'
import { Button, Tag } from '../../../shared/ui'
import * as api from '../api/eventos'
import type { Evento } from '../api/eventos'

const TIPOS: Record<string, string> = {
  'cierre_caja.aprobado': 'Cierre de caja aprobado',
  'liquidacion.aprobada': 'Liquidación aprobada',
  'alerta.creada': 'Alerta nueva',
}
const ESTADOS = { PENDIENTE: 'En cola', ENVIADO: 'Enviado', FALLIDO: 'Falló' }
const momento = (iso: string) =>
  new Intl.DateTimeFormat('es-BO', { timeZone: 'America/La_Paz', dateStyle: 'short', timeStyle: 'short' }).format(new Date(iso))

export function AutomationsConectada({ token }: { token: string }) {
  const { online } = useConnection()
  const [eventos, setEventos] = useState<Evento[] | null>(null)
  const [attempt, setAttempt] = useState(0)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const pending = useRef(false)

  useEffect(() => {
    let active = true
    api.listar(token)
      .then((lista) => { if (active) { setEventos(lista); setError('') } })
      .catch((failure: Error) => { if (active) setError(failure.message) })
    return () => { active = false }
  }, [token, attempt])

  async function reintentar(id: string) {
    if (pending.current || !online) return
    pending.current = true
    setBusy(true)
    setError('')
    try {
      await api.reintentar(token, id)
      setEventos(await api.listar(token))
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'No se pudo reintentar.')
    } finally {
      pending.current = false
      setBusy(false)
    }
  }

  return (
    <section className="stack--lg stack" aria-label="Avisos con n8n">
      <div className="stack" style={{ gap: 'var(--space-2)' }}>
        <p className="eyebrow">Automatizaciones</p>
        <h2 className="t-headline">Avisos con n8n</h2>
        <p className="t-body muted measure">
          Los avisos nunca reemplazan el registro contable. Un envío fallido no deshace la operación y puede reintentarse.
        </p>
      </div>
      {error && (
        <>
          <p role="alert">{error}</p>
          <Button variant="link" onClick={() => setAttempt((n) => n + 1)}>Reintentar consulta</Button>
        </>
      )}
      {eventos === null && !error && <p role="status">Cargando avisos…</p>}
      {eventos?.length === 0 && <p className="t-body">Todavía no hay avisos.</p>}
      {eventos && eventos.length > 0 && (
        <div className="lista lista--corta" tabIndex={0}>
          {eventos.map((evento, index) => (
            <div className={index === 0 ? 'line line--top' : 'line'} key={evento.id}>
              <div>
                <p className="t-body">{TIPOS[evento.tipo] ?? evento.tipo}</p>
                <p className="t-caption">
                  {momento(evento.creado_en)} · intentos: {evento.intentos}
                  {evento.ultimo_error && ` · ${evento.ultimo_error}`}
                </p>
              </div>
              <div className="row">
                <Tag tone={evento.estado === 'FALLIDO' ? 'rouge' : 'ok'}>{ESTADOS[evento.estado]}</Tag>
                {evento.estado === 'FALLIDO' && (
                  <Button variant="secondary" className="btn-compact" disabled={busy || !online}
                    onClick={() => void reintentar(evento.id)}>Reintentar</Button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  )
}
