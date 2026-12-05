import { useState } from 'react'
import type { FormEvent } from 'react'
import { toCents } from '../../../shared/money'
import { Button } from '../../../shared/ui'
import type { Decision, EscenarioEntrada } from '../api/decisiones'
import { bs, porcentaje } from '../presentacion'
import { aEntrada, borradorDe, MENSAJE_ESCENARIO, vacio } from './borrador'
import type { Borrador } from './borrador'
import { EscenarioForm } from './EscenarioForm'

export function Escenarios({ decision, referencia, disabled, onReference, onSave }: {
  decision: Decision
  referencia: string
  disabled: boolean
  onReference: (id: string) => void
  onSave: (body: EscenarioEntrada, id?: string) => void
}) {
  const [edicion, setEdicion] = useState<{ id?: string; borrador: Borrador } | null>(null)
  const [error, setError] = useState('')
  const filas = decision.escenarios
  const mayor = Math.max(0, ...filas.map((e) => toCents(e.resultados.contribucion_total ?? '0')))

  function guardar(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!edicion) return
    const entrada = aEntrada(edicion.borrador)
    if (!entrada) return setError(MENSAJE_ESCENARIO)
    setError('')
    onSave(entrada, edicion.id)
  }

  const fila = (titulo: string, valor: (e: Decision['escenarios'][number]) => string, total = false) => (
    <tr className={total ? 'is-total' : undefined}>
      <td>{titulo}</td>
      {filas.map((e) => <td key={e.id}>{valor(e)}</td>)}
    </tr>
  )

  return (
    <section className="stack--lg stack" aria-labelledby="escenarios">
      <div className="stack" style={{ gap: 'var(--space-2)' }}>
        <p className="eyebrow">1 · Simulación What-If</p>
        <h2 className="t-headline" id="escenarios">Escenarios</h2>
        <p className="t-caption">Simulación: no modifica ventas, nóminas ni políticas. Las cantidades son supuestos.</p>
      </div>
      <label className="lb-field">
        <span className="lb-field__label">Comparar contra</span>
        <select className="sel" value={referencia} disabled={disabled} onChange={(event) => onReference(event.target.value)}>
          {filas.map((e) => <option key={e.id} value={e.id}>{e.nombre}</option>)}
        </select>
      </label>
      <div className="scroll">
        <table className="tbl tbl--web" aria-label="Resultado por escenario">
          <thead>
            <tr>
              <th className="l" scope="col">Por servicio</th>
              {filas.map((e) => <th key={e.id} scope="col">{e.nombre}</th>)}
            </tr>
          </thead>
          <tbody>
            {fila('Precio de lista · supuesto', (e) => bs(e.precio_lista))}
            {fila('Descuento · supuesto', (e) => porcentaje(e.tasa_descuento))}
            {fila('Cobrado', (e) => bs(e.resultados.precio_cobrado))}
            {fila('Comisión', (e) => bs(e.resultados.comision))}
            {fila('Materiales · supuesto', (e) => bs(e.resultados.materiales))}
            {fila('Contribución', (e) => bs(e.resultados.contribucion_unitaria), true)}
            {fila('Cantidad · supuesto', (e) => String(e.cantidad_supuesta))}
            {fila('Contribución total', (e) => bs(e.resultados.contribucion_total), true)}
            {fila('Servicios para igualar', (e) => String(e.volumen_minimo?.cantidad_minima ?? '—'))}
          </tbody>
        </table>
        <p className="t-caption" style={{ marginTop: 'var(--space-3)' }}>
          La contribución no es utilidad neta. {filas[0]?.volumen_minimo?.advertencia}
        </p>
      </div>
      <div role="group" aria-label="Contribución total por escenario">
        <p className="eyebrow">Contribución total con las cantidades supuestas</p>
        {filas.map((e) => (
          <div className="bar-row" key={e.id}>
            <span className="t-body">{e.nombre}</span>
            <div className="bar-track" aria-hidden="true">
              <div className="bar-fill" style={{
                width: `${mayor ? Math.max(0, Math.round((toCents(e.resultados.contribucion_total ?? '0') * 100) / mayor)) : 0}%`,
              }} />
            </div>
            <span className="t-body">{bs(e.resultados.contribucion_total)}</span>
          </div>
        ))}
      </div>
      {decision.estado === 'EN_ANALISIS' && (
        <>
          <div className="row">
            {filas.map((e) => (
              <Button key={e.id} variant="link" disabled={disabled}
                onClick={() => { setError(''); setEdicion({ id: e.id, borrador: borradorDe(e) }) }}>Editar {e.nombre}</Button>
            ))}
            <Button variant="link" disabled={disabled}
              onClick={() => { setError(''); setEdicion({ borrador: vacio() }) }}>Añadir escenario</Button>
          </div>
          {edicion && (
            <form className="stack" onSubmit={guardar}>
              <EscenarioForm legend={edicion.id ? 'Editar escenario' : 'Nuevo escenario'} value={edicion.borrador}
                disabled={disabled} onChange={(borrador) => setEdicion({ ...edicion, borrador })} />
              {error && <p role="alert">{error}</p>}
              <p className="t-caption">Al guardar se anula la recomendación vigente.</p>
              <div className="row">
                <Button type="submit" disabled={disabled}>Guardar escenario</Button>
                <Button variant="link" onClick={() => setEdicion(null)}>Cancelar</Button>
              </div>
            </form>
          )}
        </>
      )}
    </section>
  )
}
