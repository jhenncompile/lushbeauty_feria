import { useEffect, useRef, useState } from 'react'
import { useConnection } from '../../../shared/connection'
import { ADMIN_TABS, MobileScreen, ROUTES, WebScreen } from '../../../shared/layout'
import { Button, Segmentos, Tag } from '../../../shared/ui'
import * as api from '../api/decisiones'
import type { Bitacora, Decision, Demanda, Matriz, Pesos, Recomendacion, Resumen, Servicio } from '../api/decisiones'
import { Cierre } from '../components/Cierre'
import { Escenarios } from '../components/Escenarios'
import { MatrizDecision } from '../components/MatrizDecision'
import { NuevaDecision } from '../components/NuevaDecision'
import { bs, ESTADOS, fecha } from '../presentacion'

interface Detalle { decision: Decision; referencia: string; matriz: Matriz; recomendacion: Recomendacion | null }

async function cargar(token: string, id: string, referencia?: string): Promise<Detalle> {
  const base = await api.comparar(token, id)
  const elegida = base.escenarios.find((e) => e.id === referencia)?.id ?? base.escenarios[0].id
  const [decision, matriz, recomendacion] = await Promise.all([
    api.comparar(token, id, elegida), api.matriz(token, id), api.recomendacion(token, id),
  ])
  return { decision, referencia: elegida, matriz, recomendacion }
}

export function DecisionesConectada({ token, mobile }: { token: string; mobile?: boolean }) {
  const { online } = useConnection()
  const [lista, setLista] = useState<Resumen[] | null>(null)
  const [registro, setRegistro] = useState<Bitacora | null>(null)
  const [servicios, setServicios] = useState<Servicio[]>([])
  const [detalle, setDetalle] = useState<Detalle | null>(null)
  const [demanda, setDemanda] = useState<Demanda | null>(null)
  const [propuesta, setPropuesta] = useState<Pesos | null>(null)
  const [version, setVersion] = useState(0)
  const [creando, setCreando] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [loadError, setLoadError] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const pending = useRef(false)

  useEffect(() => {
    let active = true
    Promise.all([api.listar(token), api.bitacora(token), api.servicios(token).catch(() => [])])
      .then(([decisiones, bitacora, catalogo]) => {
        if (!active) return
        setLista(decisiones)
        setRegistro(bitacora)
        setServicios(catalogo)
      })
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

  async function mostrar(id: string, referencia?: string) {
    const nuevo = await cargar(token, id, referencia)
    setDetalle(nuevo)
    setDemanda(null)
    setPropuesta(null)
    setVersion((v) => v + 1)
  }

  /** Tras escribir, vuelve a leer del servidor: la recomendación y los puntajes pueden haber cambiado. */
  async function escribir(id: string, action: () => Promise<unknown>, aviso: string) {
    await run(async () => {
      await action()
      setNotice(aviso)
      await mostrar(id, detalle?.referencia)
      const [decisiones, bitacora] = await Promise.all([api.listar(token), api.bitacora(token)])
      setLista(decisiones)
      setRegistro(bitacora)
    })
  }

  const disabled = busy || !online
  const id = detalle?.decision.id ?? ''
  const key = `${id}-${version}`

  const contenido = (
    <>
      <div className="stack" style={{ gap: 'var(--space-2)' }}>
        <p className="eyebrow">Lush Decision Studio</p>
        {!mobile && <h1 className="display-lg">Decisiones</h1>}
        <p className="t-body muted measure">
          Compare alternativas con escenarios hipotéticos. Nada de lo que simule modifica ventas, nóminas ni
          políticas de comisión.
        </p>
      </div>
      {!online && <p role="status">Conéctese a internet para consultar o cambiar las decisiones.</p>}
      {busy && <p role="status">Consultando decisiones…</p>}
      {notice && <p role="status">{notice}</p>}
      {error && <p role="alert">{error}</p>}
      {loadError && (
        <>
          <p role="alert">No se pudieron cargar las decisiones.</p>
          <Button variant="link" disabled={disabled} onClick={() => { setLoadError(false); setAttempt((n) => n + 1) }}>
            Reintentar consulta
          </Button>
        </>
      )}
      {lista === null && !loadError && <p role="status">Cargando decisiones…</p>}
      <div className="stack stack--lg">
      {lista && (
        <section className="stack" aria-labelledby="lista-decisiones">
          <div className="row row--between">
            <h2 className="t-headline" id="lista-decisiones">Decisiones registradas</h2>
            <Button variant="secondary" onClick={() => setCreando((v) => !v)}>
              {creando ? 'Cerrar formulario' : 'Nueva decisión'}
            </Button>
          </div>
          {!lista.length && <p>Aún no hay decisiones. Cree la primera con tres escenarios.</p>}
          <div className="lista">
          {lista.map((fila) => (
            <div className="line" key={fila.id}>
              <Button variant="link" disabled={disabled} onClick={() => void run(() => mostrar(fila.id))}>{fila.titulo}</Button>
              <Tag tone={fila.estado === 'APROBADA' || fila.estado === 'REVISADA' ? 'ok' : undefined}>{ESTADOS[fila.estado]}</Tag>
            </div>
          ))}
          </div>
        </section>
      )}
      {creando && (
        <NuevaDecision servicios={servicios} disabled={disabled} onCreate={(body) => void run(async () => {
          const creada = await api.crear(token, body)
          setCreando(false)
          setNotice('Decisión guardada.')
          await mostrar(creada.id)
          setLista(await api.listar(token))
        })} />
      )}
      {detalle && (
        <>
          <h2 className={mobile ? 't-headline' : 'display-lg'}>{detalle.decision.titulo}</h2>
          <p className="t-body muted">{detalle.decision.supuestos}</p>
          <Segmentos key={id} label="Pasos de la decisión" items={[
            { id: 'escenarios', label: 'Escenarios', content: (
          <Escenarios key={`e-${key}`} decision={detalle.decision} referencia={detalle.referencia} disabled={disabled}
            onReference={(referencia) => void run(() => mostrar(id, referencia))}
            onSave={(body, escenario) => void escribir(id, () => (escenario
              ? api.editarEscenario(token, id, escenario, body)
              : api.agregarEscenario(token, id, body)), 'Escenario guardado.')} />
            ) },
            { id: 'matriz', label: 'Matriz', content: (
          <MatrizDecision key={`m-${key}`} decision={detalle.decision} matriz={detalle.matriz} propuesta={propuesta}
            demanda={demanda} disabled={disabled}
            onWeights={(pesos, normalizar) => void run(async () => {
              try {
                await api.guardarPesos(token, id, pesos, normalizar)
              } catch (failure) {
                if (failure instanceof api.DecisionError && failure.pesosNormalizados) {
                  setPropuesta(failure.pesosNormalizados)
                  return
                }
                throw failure
              }
              setNotice('Pesos guardados.')
              await mostrar(id, detalle.referencia)
            })}
            onDemand={(escenario, desde, hasta) => void run(async () => {
              setDemanda(await api.demanda(token, id, escenario, desde, hasta))
            })} />
            ) },
            { id: 'recomendacion', label: 'Recomendación', content: (
          <Cierre key={`c-${key}`} decision={detalle.decision} matriz={detalle.matriz} recomendacion={detalle.recomendacion}
            registrada={registro?.decisiones.find((d) => d.id === id)} disabled={disabled}
            onRecommend={() => void escribir(id, () => api.recomendar(token, id), 'Recomendación generada.')}
            onAction={(accion) => {
              if (accion.tipo === 'aprobar') void escribir(id, () => api.aprobar(token, id, accion.body), 'Decisión aprobada.')
              else if (accion.tipo === 'rechazar') void escribir(id, () => api.rechazar(token, id, accion.motivo), 'Decisión rechazada.')
              else void escribir(id, () => api.seguimiento(token, id, accion.body), 'Resultado registrado.')
            }} />
            ) },
          ]} />
        </>
      )}
      {!!registro?.decisiones.length && (
        <section className="stack--lg stack" aria-labelledby="bitacora">
          <div className="stack" style={{ gap: 'var(--space-2)' }}>
            <p className="eyebrow">4 · Historial</p>
            <h2 className="t-headline" id="bitacora">Bitácora de decisiones</h2>
          </div>
          <div className="scroll">
            <table className="tbl tbl--web">
              <thead>
                <tr>
                  <th className="l" scope="col">Decisión</th>
                  <th className="l" scope="col">Escenario</th>
                  <th scope="col">Esperado</th>
                  <th scope="col">Observado</th>
                  <th scope="col">Diferencia</th>
                  <th className="l" scope="col" style={{ paddingLeft: 'var(--space-5)' }}>Revisión</th>
                  <th className="l" scope="col">Estado</th>
                </tr>
              </thead>
              <tbody>
                {registro.decisiones.map((d) => (
                  <tr key={d.id}>
                    <td>{d.titulo}</td>
                    <td className="l">{d.escenario_elegido ?? '—'}</td>
                    <td>{d.valor_esperado ? bs(d.valor_esperado) : '—'}</td>
                    <td>{d.valor_observado ? bs(d.valor_observado) : '—'}</td>
                    <td>{d.diferencia ? bs(d.diferencia) : '—'}</td>
                    <td className="l" style={{ paddingLeft: 'var(--space-5)' }}>{fecha(d.fecha_revision)}</td>
                    <td className="l">{ESTADOS[d.estado]}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="t-caption" style={{ marginTop: 'var(--space-3)' }}>{registro.nota}</p>
          </div>
        </section>
      )}
      </div>
    </>
  )
  return mobile
    ? <MobileScreen title="Decisiones" backTo={ROUTES.home} tabs={ADMIN_TABS}>{contenido}</MobileScreen>
    : <WebScreen>{contenido}</WebScreen>
}
