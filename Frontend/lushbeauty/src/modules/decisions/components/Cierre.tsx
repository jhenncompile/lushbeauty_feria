import { useState } from 'react'
import type { FormEvent } from 'react'
import { Button, Dialog, Field, Panel, Tag } from '../../../shared/ui'
import type { Decision, Matriz, Recomendacion, Registrada } from '../api/decisiones'
import { aImporte, bs, ESTADOS, fecha, hoy } from '../presentacion'

type Accion =
  | { tipo: 'aprobar'; body: { escenario_id: string; motivo: string; fecha_revision: string } }
  | { tipo: 'rechazar'; motivo: string }
  | { tipo: 'seguimiento'; body: { valor_observado: string; comentario: string } }

const TITULOS = { aprobar: '¿Aprobar la decisión?', rechazar: '¿Rechazar la decisión?', seguimiento: '¿Registrar el resultado?' }
const CONFIRMAR = { aprobar: 'Confirmar aprobación', rechazar: 'Confirmar rechazo', seguimiento: 'Confirmar resultado' }

export function Cierre({ decision, matriz, recomendacion, registrada, disabled, onRecommend, onAction }: {
  decision: Decision
  matriz: Matriz
  recomendacion: Recomendacion | null
  registrada: Registrada | undefined
  disabled: boolean
  onRecommend: () => void
  onAction: (accion: Accion) => void
}) {
  const [confirmacion, setConfirmacion] = useState<Accion>()
  const [error, setError] = useState('')
  const excluidas = new Set(matriz.excluidas.map((e) => e.id))
  const abierta = decision.estado === 'EN_ANALISIS'

  function revisar(event: FormEvent<HTMLFormElement>, armar: (datos: (campo: string) => string) => Accion | null) {
    event.preventDefault()
    const values = new FormData(event.currentTarget)
    const accion = armar((campo) => String(values.get(campo) ?? '').trim())
    setError(accion ? '' : 'Complete todos los campos con datos válidos.')
    if (accion) setConfirmacion(accion)
  }

  return (
    <section className="stack--lg stack" aria-labelledby="recomendacion">
      <div className="stack" style={{ gap: 'var(--space-2)' }}>
        <p className="eyebrow">3 · Recomendación y decisión</p>
        <h2 className="t-headline" id="recomendacion">Qué sugiere el sistema</h2>
        <p className="t-caption">Texto armado con reglas fijas sobre los cálculos. La decisión es de la administradora.</p>
      </div>
      {!recomendacion && abierta && (
        <Button disabled={disabled} onClick={onRecommend}>Generar recomendación</Button>
      )}
      {recomendacion && (
        <Panel>
          <div className="row row--between">
            <h3 className="t-title">{recomendacion.alternativa_sugerida.texto}</h3>
            <Tag tone={recomendacion.estado_evidencia === 'COMPLETA' ? 'ok' : 'rouge'}>
              {recomendacion.estado_evidencia === 'COMPLETA' ? 'Evidencia completa' : 'Evidencia insuficiente'}
            </Tag>
          </div>
          <p className="t-caption">{recomendacion.alternativa_sugerida.aviso}</p>
          {recomendacion.faltantes.map((f) => (
            <p className="t-caption rouge" key={`${f.escenario}-${f.dato}`}>
              {`Falta en ${f.escenario}: ${f.dato.replaceAll('_', ' ')}.`}
            </p>
          ))}
          <div className="cols">
            <div className="stack">
              <p className="eyebrow">Procedencia</p>
              <p className="t-body">
                <Tag tone="ok">Observado</Tag> Precio vigente de {recomendacion.procedencia.catalogo.servicio}:{' '}
                {bs(recomendacion.procedencia.catalogo.precio_lista_vigente)}
              </p>
              <p className="t-body"><Tag>Supuesto</Tag> {recomendacion.procedencia.escenarios.detalle}</p>
              <p className="t-body">{recomendacion.supuestos_y_limites.supuestos}</p>
            </div>
            <div className="stack">
              <p className="eyebrow">Límites</p>
              <ul>{recomendacion.supuestos_y_limites.limites.map((l) => <li className="t-body" key={l}>{l}</li>)}</ul>
              <p className="eyebrow">Operaciones</p>
              <ul>{recomendacion.operaciones.map((o) => <li className="t-caption" key={o}>{o}</li>)}</ul>
            </div>
          </div>
        </Panel>
      )}
      {abierta && (
        <div className="cols">
          {recomendacion && (
            <form className="stack" aria-label="Aprobar" onSubmit={(event) => revisar(event, (v) => (
              v('escenario') && v('motivo') && v('fecha') >= hoy()
                ? { tipo: 'aprobar', body: { escenario_id: v('escenario'), motivo: v('motivo'), fecha_revision: v('fecha') } }
                : null))}>
              <label className="lb-field">
                <span className="lb-field__label">Escenario que aprueba</span>
                <select className="sel" name="escenario" defaultValue="">
                  <option value="">Seleccione un escenario</option>
                  {decision.escenarios.filter((e) => !excluidas.has(e.id)).map((e) => <option key={e.id} value={e.id}>{e.nombre}</option>)}
                </select>
              </label>
              <Field label="Motivo de la decisión" name="motivo" maxLength={2000} />
              <Field label="Fecha de revisión" name="fecha" type="date" min={hoy()} />
              <Button type="submit" disabled={disabled}>Aprobar decisión</Button>
            </form>
          )}
          <form className="stack" aria-label="Rechazar" onSubmit={(event) => revisar(event, (v) => (
            v('motivo_rechazo') ? { tipo: 'rechazar', motivo: v('motivo_rechazo') } : null))}>
            <Field label="Motivo del rechazo" name="motivo_rechazo" maxLength={2000} />
            <Button type="submit" variant="secondary" disabled={disabled}>Rechazar decisión</Button>
          </form>
        </div>
      )}
      {registrada && (
        <Panel>
          <div className="row row--between">
            <p className="eyebrow">Decisión final</p>
            <Tag tone={registrada.estado === 'RECHAZADA' ? 'rouge' : 'ok'}>{ESTADOS[registrada.estado]}</Tag>
          </div>
          {registrada.escenario_elegido && <p className="t-body">Escenario aprobado: {registrada.escenario_elegido}</p>}
          <p className="t-body">Motivo: {registrada.motivo}</p>
          {registrada.estado !== 'RECHAZADA' && (
            <p className="t-body">Esperado: {bs(registrada.valor_esperado)} · Revisión: {fecha(registrada.fecha_revision)}</p>
          )}
          {registrada.estado === 'REVISADA' && (
            <p className="t-body">Observado: {bs(registrada.valor_observado)} · {registrada.comentario_revision}</p>
          )}
        </Panel>
      )}
      {decision.estado === 'APROBADA' && (
        <form className="stack" aria-label="Seguimiento" onSubmit={(event) => revisar(event, (v) => {
          const valor = aImporte(v('observado'))
          return valor !== null && v('comentario')
            ? { tipo: 'seguimiento', body: { valor_observado: valor, comentario: v('comentario') } }
            : null
        })}>
          <Field label="Contribución observada (Bs)" name="observado" inputMode="decimal" />
          <Field label="Comentario" name="comentario" maxLength={2000}
            hint="Anote factores externos y si se mantiene o revisa la política." />
          <Button type="submit" disabled={disabled}>Registrar resultado</Button>
        </form>
      )}
      {error && <p role="alert">{error}</p>}
      <Dialog open={Boolean(confirmacion)} title={confirmacion ? TITULOS[confirmacion.tipo] : ''}
        onClose={() => setConfirmacion(undefined)}
        actions={
          <>
            <Button variant="link" onClick={() => setConfirmacion(undefined)}>Cancelar</Button>
            <Button disabled={disabled} onClick={() => {
              if (confirmacion) onAction(confirmacion)
              setConfirmacion(undefined)
            }}>{confirmacion ? CONFIRMAR[confirmacion.tipo] : ''}</Button>
          </>
        }>
        <p>Después no se puede reescribir. Aprobar no cambia precios ni comisiones.</p>
      </Dialog>
    </section>
  )
}
