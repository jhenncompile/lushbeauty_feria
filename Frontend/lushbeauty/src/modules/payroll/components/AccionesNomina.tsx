import { useState } from 'react'
import type { FormEvent } from 'react'
import { parseAmountToCents } from '../../../shared/money'
import { Button, Dialog, Field, Panel } from '../../../shared/ui'
import type { DeduccionEntrada, Detalle, PeriodoEntrada } from '../api/nomina'
import { bs } from '../presentacion'

export function GenerarNomina({ opciones, disabled, onGenerate }: {
  opciones: Array<{ id: string; nombre: string; activo: boolean }>
  disabled: boolean
  onGenerate: (body: PeriodoEntrada) => void
}) {
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values = new FormData(event.currentTarget)
    onGenerate({ especialista_id: String(values.get('especialista')), fecha: String(values.get('fecha')) })
  }
  return (
    <Panel>
      <form className="stack" onSubmit={submit} aria-labelledby="generar-nomina">
        <h2 className="t-headline" id="generar-nomina">Generar liquidación</h2>
        <label className="lb-field">
          <span className="lb-field__label">Especialista</span>
          <select className="sel" name="especialista" required defaultValue="">
            <option value="">Seleccione una especialista</option>
            {opciones.filter((item) => item.activo).map((item) => <option key={item.id} value={item.id}>{item.nombre}</option>)}
          </select>
        </label>
        <Field label="Fecha de la semana" name="fecha" type="date" required />
        <Button type="submit" disabled={disabled}>Generar borrador</Button>
      </form>
    </Panel>
  )
}

export function AccionesNomina({ item, disabled, onDeduct, onApprove, onPay, onDownload }: {
  item: Detalle
  disabled: boolean
  onDeduct: (body: DeduccionEntrada) => Promise<boolean>
  onApprove: () => void
  onPay: () => void
  onDownload: () => void
}) {
  const [confirmation, setConfirmation] = useState<'aprobar' | 'pagar'>()
  const [inputError, setInputError] = useState('')

  async function deduct(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const values = new FormData(form)
    const cents = parseAmountToCents(String(values.get('monto')))
    const motivo = String(values.get('motivo')).trim()
    if (!cents || cents > 999_999_999_999 || !motivo) {
      setInputError('Ingrese un importe válido mayor que cero y un motivo.')
      return
    }
    setInputError('')
    const accepted = await onDeduct({
      especialista_id: item.especialista_id,
      fecha: String(values.get('fecha')),
      tipo: String(values.get('tipo')),
      motivo,
      monto: `-${Math.floor(cents / 100)}.${String(cents % 100).padStart(2, '0')}`,
    })
    if (accepted) form.reset()
  }

  const approve = confirmation === 'aprobar'
  return (
    <>
      {item.estado === 'BORRADOR' ? (
        <>
          <form className="stack" onSubmit={deduct} aria-labelledby="deduccion-nomina">
            <h3 className="t-headline" id="deduccion-nomina">Registrar deducción</h3>
            <label className="lb-field">
              <span className="lb-field__label">Tipo de deducción</span>
              <select className="sel" name="tipo" defaultValue="ADELANTO">
                <option value="ADELANTO">Adelanto</option>
                <option value="FALTA">Falta</option>
                <option value="MATERIAL">Material</option>
              </select>
            </label>
            <Field label="Fecha de deducción" name="fecha" type="date" min={item.periodo_inicio} max={item.periodo_fin}
              defaultValue={item.periodo_inicio} required />
            <Field label="Importe (Bs)" name="monto" inputMode="decimal" required />
            <Field label="Motivo" name="motivo" maxLength={250} required />
            {inputError && <p role="alert">{inputError}</p>}
            <Button variant="secondary" type="submit" disabled={disabled}>Registrar deducción</Button>
          </form>
          <Button disabled={disabled} onClick={() => setConfirmation('aprobar')}>Aprobar liquidación</Button>
        </>
      ) : (
        <div className="row">
          <Button variant="secondary" disabled={disabled} onClick={onDownload}>Descargar PDF</Button>
          {item.estado === 'APROBADA' && (
            <Button variant="secondary" disabled={disabled} onClick={() => setConfirmation('pagar')}>Marcar como pagada</Button>
          )}
        </div>
      )}
      <Dialog open={Boolean(confirmation)} title={approve ? '¿Aprobar liquidación?' : '¿Registrar que ya se pagó?'}
        onClose={() => setConfirmation(undefined)} actions={
          <>
            <Button variant="link" onClick={() => setConfirmation(undefined)}>Cancelar</Button>
            <Button disabled={disabled} onClick={() => {
              setConfirmation(undefined)
              if (approve) onApprove()
              else onPay()
            }}>{approve ? 'Confirmar aprobación' : 'Confirmar pago registrado'}</Button>
          </>
        }>
        <p>{approve
          ? `Neto del borrador ${bs(item.neto)}. El servidor revisará los movimientos y congelará la liquidación al aprobar.`
          : 'Confirme solo si el pago ya se hizo por el medio habitual.'}</p>
      </Dialog>
    </>
  )
}
