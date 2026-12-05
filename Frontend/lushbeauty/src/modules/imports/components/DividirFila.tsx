import { useState } from 'react'
import { formatBs, parseAmountToCents, toCents } from '../../../shared/money'
import { Button, Dialog, Field } from '../../../shared/ui'
import type { Fila, Opcion, Parte } from '../api/importar'

const MAXIMO = 6
const VACIA = { servicio_id: '', monto: '' }
const importe = (centavos: number) => `${Math.floor(centavos / 100)}.${String(centavos % 100).padStart(2, '0')}`

/** Divide una fila de combo en servicios e importes. Parte de lo ya dividido o de la división conocida. */
export function DividirFila({ fila, servicios, disabled, onClose, onSave }: {
  fila: Fila & { monto: string }
  servicios: Opcion[]
  disabled: boolean
  onClose: () => void
  onSave: (partes: Parte[]) => void
}) {
  const conocidas = fila.division ?? fila.division_sugerida
  const [partes, setPartes] = useState<Parte[]>(
    conocidas?.map(({ servicio_id, monto }) => ({ servicio_id, monto: monto.replace('.', ',') })) ?? [VACIA, VACIA])
  const centavos = partes.map((p) => parseAmountToCents(p.monto) ?? 0)
  const suma = centavos.reduce((total, n) => total + n, 0)
  const completa = partes.every((p, i) => p.servicio_id && centavos[i] > 0) && suma === toCents(fila.monto)
  const cambiar = (indice: number, cambio: Partial<Parte>) =>
    setPartes(partes.map((p, i) => (i === indice ? { ...p, ...cambio } : p)))

  return (
    <Dialog open title={`Dividir fila ${fila.numero_fila}`} onClose={onClose}
      actions={
        <>
          <Button variant="link" onClick={onClose}>Cancelar</Button>
          <Button disabled={disabled || !completa}
            onClick={() => onSave(partes.map((p, i) => ({ servicio_id: p.servicio_id, monto: importe(centavos[i]) })))}>
            Guardar división
          </Button>
        </>
      }>
      <div className="stack">
        <p className="t-body">«{fila.texto_servicio}» · lo que falte hasta el precio de lista queda como descuento.</p>
        {partes.map((parte, indice) => (
          <div className="grid grid--3" key={indice}>
            <label className="lb-field">
              <span className="lb-field__label">Servicio de la parte {indice + 1}</span>
              <select className="sel" value={parte.servicio_id}
                onChange={(event) => cambiar(indice, { servicio_id: event.target.value })}>
                <option value="">Elija un servicio</option>
                {servicios.filter((s) => s.activo).map((s) => <option key={s.id} value={s.id}>{s.nombre}</option>)}
              </select>
            </label>
            <Field label={`Importe de la parte ${indice + 1} (Bs)`} inputMode="decimal" value={parte.monto}
              onChange={(event) => cambiar(indice, { monto: event.target.value })} />
            {partes.length > 2 && (
              <Button variant="link" onClick={() => setPartes(partes.filter((_, i) => i !== indice))}>
                Quitar parte {indice + 1}
              </Button>
            )}
          </div>
        ))}
        {partes.length < MAXIMO && (
          <Button variant="link" onClick={() => setPartes([...partes, VACIA])}>Agregar servicio</Button>
        )}
        <p className="t-caption" role="status">
          Suma {formatBs(suma)} de {formatBs(toCents(fila.monto))} cobrados.
        </p>
      </div>
    </Dialog>
  )
}
