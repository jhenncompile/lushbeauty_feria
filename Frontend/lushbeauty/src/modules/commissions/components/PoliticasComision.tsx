import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { parseAmountToCents } from '../../../shared/money'
import { Button, Field, Panel, Tag } from '../../../shared/ui'
import { listarEspecialistas, listarReglas, publicarRegla } from '../api/reglas'
import { BASES } from '../types'
import type { Base, Especialista, Regla } from '../types'

const percent = new Intl.NumberFormat('es-BO', { style: 'percent', maximumFractionDigits: 2 })
const salonDate = new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/La_Paz', dateStyle: 'short' })

function showDate(date: string) {
  return date.split('-').reverse().join('/')
}

function estado(regla: Regla, hoy: string) {
  if (regla.vigente_desde > hoy) return 'Programada'
  if (regla.vigente_hasta && regla.vigente_hasta < hoy) return 'Histórica'
  return 'Vigente'
}

function Historial({ rules, specialists }: { rules: Regla[]; specialists: Especialista[] }) {
  const today = salonDate.format(new Date())
  if (!rules.length) return <p role="status">Aún no hay reglas de comisión publicadas.</p>
  return (
    <div className="scroll">
      <table className="tbl tbl--web">
        <caption className="eyebrow">Historial de versiones</caption>
        <thead>
          <tr>
            {['Ámbito', 'Comisión', 'Base de cálculo', 'Desde', 'Hasta', 'Estado', 'Motivo'].map((label) => (
              <th key={label} scope="col" className="l">{label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rules.map((rule) => {
            const name = rule.especialista_id
              ? specialists.find((item) => item.id === rule.especialista_id)?.nombre ?? 'Especialista'
              : 'General del salón'
            const status = estado(rule, today)
            return (
              <tr key={rule.id}>
                <td className="l">{name}</td>
                <td className="l">{percent.format(Number(rule.porcentaje))}</td>
                <td className="l">{BASES[rule.base]}</td>
                <td className="l">{showDate(rule.vigente_desde)}</td>
                <td className="l">{rule.vigente_hasta ? showDate(rule.vigente_hasta) : 'Sin fecha de fin'}</td>
                <td className="l"><Tag tone={status === 'Vigente' ? 'ok' : undefined}>{status}</Tag></td>
                <td className="l">{rule.motivo}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

export function PoliticasComision({ token }: { token: string }) {
  const [rules, setRules] = useState<Regla[] | null>(null)
  const [specialists, setSpecialists] = useState<Especialista[]>([])
  const [attempt, setAttempt] = useState(0)
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState(false)
  const [publishError, setPublishError] = useState('')
  const [success, setSuccess] = useState(false)
  const [saving, setSaving] = useState(false)
  const submitting = useRef(false)

  useEffect(() => {
    let active = true
    // Si falla el catálogo, el historial sigue disponible con el ámbito de cada versión.
    Promise.all([listarReglas(token), listarEspecialistas(token).catch(() => null)])
      .then(([history, people]) => {
        if (!active) return
        setRules(history)
        if (people) setSpecialists(people)
        setLoadError(people === null)
      })
      .catch(() => { if (active) setLoadError(true) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [token, attempt])

  async function publish(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (submitting.current) return
    const form = event.currentTarget
    const values = new FormData(form)
    const basisPoints = parseAmountToCents(String(values.get('porcentaje')))
    const base = String(values.get('base'))
    const motivo = String(values.get('motivo')).trim()
    setSuccess(false)
    setPublishError('')
    if (basisPoints === null || basisPoints > 10000 || !Object.hasOwn(BASES, base) || !motivo) {
      setPublishError('Ingrese un porcentaje entre 0 y 100 con hasta dos decimales, elija una base y escriba el motivo.')
      return
    }

    submitting.current = true
    setSaving(true)
    try {
      await publicarRegla(token, {
        especialista_id: String(values.get('especialista_id')) || null,
        porcentaje: basisPoints === 10000 ? '1.0000' : `0.${String(basisPoints).padStart(4, '0')}`,
        base: base as Base,
        vigente_desde: String(values.get('vigente_desde')),
        motivo,
      })
      form.reset()
      setSuccess(true)
      // El servidor cierra la versión anterior. Volver a leer evita dejar su fecha vieja en pantalla.
      try {
        setRules(await listarReglas(token))
      } catch {
        setRules(null)
        setLoadError(true)
      }
    } catch (error) {
      setPublishError(error instanceof Error ? error.message : 'No se pudo publicar la versión.')
    } finally {
      submitting.current = false
      setSaving(false)
    }
  }

  return (
    <section className="stack" aria-labelledby="politicas-comision">
      <h2 className="t-headline" id="politicas-comision">Políticas de comisión</h2>
      {loadError && (
        <div className="row">
          <p role="alert">{rules ? 'No se pudieron cargar las especialistas.' : 'No se pudo cargar el historial de comisiones.'}</p>
          <Button variant="link" disabled={loading || saving} onClick={() => {
            setLoading(true)
            setAttempt((count) => count + 1)
          }}>Reintentar carga</Button>
        </div>
      )}
      {success && <p role="status">Versión publicada.</p>}
      {loading && <p role="status">Cargando políticas…</p>}
      {rules && <Historial rules={rules} specialists={specialists} />}
      {rules && (
        <Panel>
          <form className="stack" aria-labelledby="nueva-regla" onSubmit={publish}>
            <h3 className="t-headline" id="nueva-regla">Nueva versión</h3>
            <p className="t-caption">Una regla por especialista tiene prioridad sobre la general. Las ventas registradas conservan su comisión.</p>
            <fieldset className="stack" disabled={loading || saving} style={{ border: 0, margin: 0, padding: 0, minInlineSize: 0 }}>
              <div className="grid grid--conteo">
                <label className="lb-field">
                  <span className="lb-field__label">Ámbito</span>
                  <select name="especialista_id" className="sel" defaultValue="">
                    <option value="">General del salón</option>
                    {specialists.filter((item) => item.activo).map((item) => (
                      <option key={item.id} value={item.id}>{item.nombre}</option>
                    ))}
                  </select>
                </label>
                <Field label="Comisión (%)" name="porcentaje" inputMode="decimal" required />
                <label className="lb-field">
                  <span className="lb-field__label">Base de cálculo</span>
                  <select name="base" className="sel" defaultValue="" required>
                    <option value="">Elija una base</option>
                    {Object.entries(BASES).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                  </select>
                </label>
                <Field label="Vigente desde" name="vigente_desde" type="date" required />
              </div>
              <Field label="Motivo del cambio" name="motivo" maxLength={250} required />
              <div>
                <Button type="submit">{saving ? 'Publicando…' : 'Publicar versión'}</Button>
              </div>
            </fieldset>
            {publishError && <p role="alert" className="rouge">{publishError}</p>}
          </form>
        </Panel>
      )}
    </section>
  )
}
