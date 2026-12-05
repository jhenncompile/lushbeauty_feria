import { Field } from '../../../shared/ui'
import { CRITERIOS } from '../presentacion'
import type { Borrador } from './borrador'

export function EscenarioForm({ legend, value, disabled, onChange }: {
  legend: string
  value: Borrador
  disabled: boolean
  onChange: (value: Borrador) => void
}) {
  const campo = (clave: Exclude<keyof Borrador, 'porQue'>, label: string, modo: 'decimal' | 'numeric' | 'text' = 'decimal', hint?: string) => (
    <Field label={label} inputMode={modo} hint={hint} disabled={disabled} value={value[clave]}
      onChange={(event) => onChange({ ...value, [clave]: event.target.value })} />
  )
  return (
    <fieldset className="stack" style={{ border: 0, padding: 0, margin: 0, minWidth: 0 }}>
      <legend className="eyebrow">{legend}</legend>
      <div className="grid">
        {campo('nombre', 'Nombre', 'text')}
        {campo('precio', 'Precio de lista (Bs)')}
        {campo('descuento', 'Descuento (%)')}
        {campo('comision', 'Comisión (%)')}
        <label className="lb-field">
          <span className="lb-field__label">Base de comisión</span>
          <select className="sel" disabled={disabled} value={value.base}
            onChange={(event) => onChange({ ...value, base: event.target.value as Borrador['base'] })}>
            <option value="PRECIO_LISTA">Precio de lista</option>
            <option value="PRECIO_COBRADO">Precio cobrado</option>
          </select>
        </label>
        {campo('materiales', 'Materiales (Bs)', 'decimal', 'Déjelo vacío si no se conoce.')}
        {campo('cantidad', 'Cantidad supuesta', 'numeric')}
        {CRITERIOS.map(([criterio, nombre]) => (
          <div className="stack" key={criterio}>
            {campo(criterio, `Puntaje de ${nombre.toLowerCase()} (1 a 5)`)}
            <Field label={`Justificación de ${nombre.toLowerCase()} (opcional)`} maxLength={300} disabled={disabled}
              value={value.porQue[criterio] ?? ''}
              onChange={(event) => onChange({ ...value, porQue: { ...value.porQue, [criterio]: event.target.value } })} />
          </div>
        ))}
      </div>
    </fieldset>
  )
}
