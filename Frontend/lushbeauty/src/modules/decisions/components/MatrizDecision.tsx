import { useState } from 'react'
import type { FormEvent } from 'react'
import { Button, Field, Panel, Tag } from '../../../shared/ui'
import type { Decision, Demanda, Matriz, Pesos } from '../api/decisiones'
import { aFraccion, aPorcentaje, CRITERIOS, porcentaje } from '../presentacion'
import { GraficoSensibilidad } from './GraficoSensibilidad'

export function MatrizDecision({ decision, matriz, propuesta, demanda, disabled, onWeights, onDemand }: {
  decision: Decision
  matriz: Matriz
  /** Pesos normalizados que propone el servidor cuando no suman 100 %. */
  propuesta: Pesos | null
  demanda: Demanda | null
  disabled: boolean
  onWeights: (pesos: Pesos, normalizar: boolean) => void
  onDemand: (escenario: string, desde: string, hasta: string) => void
}) {
  const [pesos, setPesos] = useState(() => CRITERIOS.map(([c]) => aPorcentaje(matriz.pesos[c])))
  const [enviados, setEnviados] = useState<Pesos | null>(null)
  const [error, setError] = useState('')
  const [variado, setVariado] = useState(decision.escenarios[0]?.id ?? '')
  const [rango, setRango] = useState({ desde: '90', hasta: '140' })
  const puntaje = new Map(matriz.ranking.map((f) => [f.id, f.puntaje.replace('.', ',')]))

  function guardar(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fracciones = pesos.map(aFraccion)
    if (fracciones.some((f) => f === null)) return setError('Cada peso debe estar entre 0 y 100.')
    setError('')
    const body = Object.fromEntries(CRITERIOS.map(([c], i) => [c, fracciones[i]])) as Pesos
    setEnviados(body)
    onWeights(body, false)
  }

  return (
    <section className="stack--lg stack" aria-labelledby="matriz">
      <div className="stack" style={{ gap: 'var(--space-2)' }}>
        <p className="eyebrow">2 · Comparación multicriterio</p>
        <h2 className="t-headline" id="matriz">Matriz y sensibilidad</h2>
        <p className="t-caption">Los puntajes (1 a 5) son un juicio de la administradora, no mediciones.</p>
      </div>
      <div className="scroll">
        <table className="tbl tbl--web" aria-label="Matriz multicriterio">
          <thead>
            <tr>
              <th className="l" scope="col">Criterio · peso</th>
              {decision.escenarios.map((e) => <th key={e.id} scope="col">{e.nombre}</th>)}
            </tr>
          </thead>
          <tbody>
            {CRITERIOS.map(([criterio, nombre]) => (
              <tr key={criterio}>
                <td>{nombre} · {porcentaje(matriz.pesos[criterio])}</td>
                {decision.escenarios.map((e) => (
                  <td key={e.id}>
                    {Number(e[`puntaje_${criterio}`])}
                    {e.justificaciones?.[criterio] && <p className="t-caption">{e.justificaciones[criterio]}</p>}
                  </td>
                ))}
              </tr>
            ))}
            <tr className="is-total">
              <td>Puntaje</td>
              {decision.escenarios.map((e) => <td key={e.id}>{puntaje.get(e.id) ?? 'Excluido'}</td>)}
            </tr>
          </tbody>
        </table>
      </div>
      <p className="t-body">
        {matriz.preferidas.length ? `Mayor puntaje: ${matriz.preferidas.join(' y ')}.` : 'Ningún escenario es elegible.'}
      </p>
      {matriz.excluidas.map((e) => <p className="t-caption rouge" key={e.id}>{e.nombre}: {e.causa}</p>)}
      <div className="cols">
        <div className="stack">
          <p className="eyebrow">Sensibilidad al peso de contribución</p>
          {matriz.sensibilidad_pesos.no_disponible && <p>{matriz.sensibilidad_pesos.no_disponible}</p>}
          {matriz.sensibilidad_pesos.tramos && (
            <GraficoSensibilidad tramos={matriz.sensibilidad_pesos.tramos} actual={matriz.pesos.contribucion} />
          )}
          {matriz.sensibilidad_pesos.tramos?.map((t) => (
            <div className="line" key={t.desde}>
              <div>
                <p className="t-body">
                  {t.desde === t.hasta ? `Con ${porcentaje(t.desde)}` : `De ${porcentaje(t.desde)} a ${porcentaje(t.hasta)}`}:{' '}
                  {t.preferidas.join(' y ') || 'sin elegibles'}
                </p>
                <p className="t-caption">{t.explicacion}</p>
              </div>
            </div>
          ))}
        </div>
        <div className="stack">
          <p className="eyebrow">Sensibilidad a la demanda</p>
          <label className="lb-field">
            <span className="lb-field__label">Escenario que varía</span>
            <select className="sel" value={variado} onChange={(event) => setVariado(event.target.value)}>
              {decision.escenarios.map((e) => <option key={e.id} value={e.id}>{e.nombre}</option>)}
            </select>
          </label>
          <div className="grid">
            <Field label="Cantidad desde" inputMode="numeric" value={rango.desde}
              onChange={(event) => setRango({ ...rango, desde: event.target.value })} />
            <Field label="Cantidad hasta" inputMode="numeric" value={rango.hasta}
              onChange={(event) => setRango({ ...rango, hasta: event.target.value })} />
          </div>
          <Button variant="secondary" disabled={disabled} onClick={() => onDemand(variado, rango.desde, rango.hasta)}>
            Calcular demanda
          </Button>
          {demanda && (
            <div role="status">
              {demanda.tramos.map((t) => (
                <p className="t-body" key={t.desde}>
                  {demanda.escenario} con {t.desde} a {t.hasta}: aporta más {t.mayor_contribucion.join(' y ')}.
                </p>
              ))}
              <p className="t-caption">{demanda.nota}</p>
            </div>
          )}
        </div>
      </div>
      {decision.estado === 'EN_ANALISIS' && (
        <Panel>
          <form className="stack" onSubmit={guardar} aria-labelledby="pesos">
            <p className="eyebrow" id="pesos">Pesos de los criterios</p>
            <div className="grid">
              {CRITERIOS.map(([criterio, nombre], i) => (
                <Field key={criterio} label={`Peso de ${nombre.toLowerCase()} (%)`} inputMode="decimal" value={pesos[i]}
                  onChange={(event) => setPesos(pesos.map((p, j) => (j === i ? event.target.value : p)))} />
              ))}
            </div>
            {error && <p role="alert">{error}</p>}
            {propuesta && enviados && (
              <div className="row">
                <Tag tone="rouge">Los pesos deben sumar 100 %</Tag>
                <span className="t-caption">
                  Propuesta: {CRITERIOS.map(([c, n]) => `${n} ${porcentaje(propuesta[c])}`).join(' · ')}
                </span>
                <Button variant="link" disabled={disabled} onClick={() => onWeights(enviados, true)}>
                  Usar pesos normalizados
                </Button>
              </div>
            )}
            <Button type="submit" variant="secondary" disabled={disabled}>Guardar pesos</Button>
          </form>
        </Panel>
      )}
    </section>
  )
}
