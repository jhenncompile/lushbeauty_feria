import { useState } from 'react'
import type { FormEvent } from 'react'
import { Button, Field, Panel } from '../../../shared/ui'
import type { EscenarioEntrada, Servicio, Tipo } from '../api/decisiones'
import { TIPOS } from '../presentacion'
import { aEntrada, MENSAJE_ESCENARIO, vacio } from './borrador'
import { EscenarioForm } from './EscenarioForm'

export function NuevaDecision({ servicios, disabled, onCreate }: {
  servicios: Servicio[]
  disabled: boolean
  onCreate: (body: { servicio_id: string; tipo: Tipo; titulo: string; supuestos: string; escenarios: EscenarioEntrada[] }) => void
}) {
  const [servicio, setServicio] = useState('')
  const [tipo, setTipo] = useState<Tipo>('DESCUENTO')
  const [titulo, setTitulo] = useState('')
  const [supuestos, setSupuestos] = useState('')
  const [borradores, setBorradores] = useState(() => ['A', 'B', 'C'].map(vacio))
  const [error, setError] = useState('')

  function elegirServicio(id: string) {
    setServicio(id)
    const elegido = servicios.find((s) => s.id === id)
    if (!elegido) return
    setBorradores((actual) => actual.map((b) => ({
      ...b, precio: elegido.precio_lista, materiales: elegido.costo_materiales ?? '',
    })))
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const escenarios = borradores.map(aEntrada)
    if (!servicio || !titulo.trim() || !supuestos.trim() || escenarios.some((e) => e === null)) {
      setError(`Complete el servicio, el título y los supuestos. ${MENSAJE_ESCENARIO}`)
      return
    }
    setError('')
    onCreate({
      servicio_id: servicio, tipo, titulo: titulo.trim(), supuestos: supuestos.trim(),
      escenarios: escenarios as EscenarioEntrada[],
    })
  }

  return (
    <Panel>
      <form className="stack" onSubmit={submit} aria-labelledby="nueva-decision">
        <h2 className="t-headline" id="nueva-decision">Nueva decisión</h2>
        <div className="grid">
          <label className="lb-field">
            <span className="lb-field__label">Servicio</span>
            <select className="sel" value={servicio} onChange={(event) => elegirServicio(event.target.value)}>
              <option value="">Seleccione un servicio</option>
              {servicios.filter((s) => s.activo).map((s) => <option key={s.id} value={s.id}>{s.nombre}</option>)}
            </select>
          </label>
          <label className="lb-field">
            <span className="lb-field__label">Tipo de decisión</span>
            <select className="sel" value={tipo} onChange={(event) => setTipo(event.target.value as Tipo)}>
              {Object.entries(TIPOS).map(([code, label]) => <option key={code} value={code}>{label}</option>)}
            </select>
          </label>
          <Field label="Título" value={titulo} maxLength={150} onChange={(event) => setTitulo(event.target.value)} />
          <Field label="Supuestos" value={supuestos} maxLength={2000} onChange={(event) => setSupuestos(event.target.value)} />
        </div>
        {borradores.map((borrador, index) => (
          <EscenarioForm key={index} legend={`Escenario ${index + 1}`} value={borrador} disabled={disabled}
            onChange={(value) => setBorradores((actual) => actual.map((b, i) => (i === index ? value : b)))} />
        ))}
        {error && <p role="alert">{error}</p>}
        <Button type="submit" disabled={disabled}>Guardar decisión</Button>
      </form>
    </Panel>
  )
}
