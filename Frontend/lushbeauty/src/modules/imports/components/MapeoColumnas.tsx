import { useState } from 'react'
import { Button, Panel } from '../../../shared/ui'
import type { HojaMapeada, HojaPropuesta } from '../api/importar'

const CAMPOS: Array<[string, string]> = [
  ['fecha', 'Fecha'], ['cliente', 'Clienta'], ['especialista', 'Especialista'], ['servicio', 'Servicio'],
  ['monto', 'Monto cobrado'], ['descuento', 'Descuento'], ['comision', 'Comisión'], ['propina', 'Propina'],
  ['metodo_pago', 'Método de pago'], ['observaciones', 'Observaciones'],
]

export function MapeoColumnas({ hojas, disabled, onConfirm }: {
  hojas: HojaPropuesta[]
  disabled: boolean
  onConfirm: (mapeo: HojaMapeada[]) => void
}) {
  const [elegidos, setElegidos] = useState<Record<string, string>>(() => Object.fromEntries(
    hojas.flatMap((h) => h.columnas.map((c) => [`${h.nombre} ${c.columna}`, c.campo_sugerido ?? ''])),
  ))
  const [error, setError] = useState('')

  function enviar() {
    const mapeo: HojaMapeada[] = []
    for (const hoja of hojas) {
      const pares = hoja.columnas
        .map((c) => [elegidos[`${hoja.nombre} ${c.columna}`], c.columna])
        .filter(([campo]) => campo)
      if (!pares.some(([campo]) => campo === 'servicio')) continue
      if (new Set(pares.map(([campo]) => campo)).size !== pares.length) {
        setError(`En la hoja ${hoja.nombre} hay un campo asignado a dos columnas.`)
        return
      }
      mapeo.push({ hoja: hoja.nombre, fila_encabezado: hoja.fila_encabezado ?? 1, columnas: Object.fromEntries(pares) })
    }
    if (!mapeo.length) return setError('Indique al menos la columna del servicio.')
    setError('')
    onConfirm(mapeo)
  }

  return (
    <Panel>
      <p className="eyebrow">Columnas de la planilla</p>
      {hojas.filter((h) => h.columnas.length).map((hoja) => (
        <fieldset key={hoja.nombre} className="stack" style={{ border: 0, padding: 0, margin: 0, minWidth: 0 }}>
          <legend className="t-title">{hoja.nombre}</legend>
          <div className="grid">
            {hoja.columnas.map((c) => (
              <label className="lb-field" key={c.columna}>
                <span className="lb-field__label">Campo para {c.encabezado}</span>
                <select className="sel" disabled={disabled} value={elegidos[`${hoja.nombre} ${c.columna}`]}
                  onChange={(event) => setElegidos({ ...elegidos, [`${hoja.nombre} ${c.columna}`]: event.target.value })}>
                  <option value="">No importar</option>
                  {CAMPOS.map(([campo, nombre]) => <option key={campo} value={campo}>{nombre}</option>)}
                </select>
              </label>
            ))}
          </div>
        </fieldset>
      ))}
      <p className="t-caption">Las hojas sin columna de servicio se omiten. La comisión se recalcula, no se importa.</p>
      {error && <p role="alert">{error}</p>}
      <Button disabled={disabled} onClick={enviar}>Revisar filas</Button>
    </Panel>
  )
}
