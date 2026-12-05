import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { useConnection } from '../../../shared/connection'
import { formatBs, toCents } from '../../../shared/money'
import { Button, Field } from '../../../shared/ui'

interface Fila { costo: string; vigente_desde: string; fuente: string }
interface Historial { vigente: Fila | null; costo_base: string | null; historial: Fila[] }

const bs = (valor: string) => formatBs(toCents(valor))
const dia = (iso: string) => iso.split('-').reverse().join('/')

async function request<T>(token: string, url: string, body?: object): Promise<T> {
  const response = await fetch(url, {
    cache: 'no-store',
    headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
    ...(body && { method: 'POST', body: JSON.stringify(body) }),
  }).catch(() => { throw new Error('No hubo respuesta del servidor. Compruebe su conexión.') })
  if (!response.ok) throw new Error('No se pudo completar. Revise el costo, la fecha y la fuente.')
  return (await response.json()) as T
}

/** Costo de materiales por servicio con su vigencia y fuente. Solo se agregan registros; nada se corrige encima. */
export function CostosMateriales({ token }: { token: string }) {
  const { online } = useConnection()
  const [servicios, setServicios] = useState<Array<{ id: string; nombre: string }>>([])
  const [servicio, setServicio] = useState('')
  const [datos, setDatos] = useState<Historial | null>(null)
  const [nuevo, setNuevo] = useState({ costo: '', vigente_desde: '', fuente: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const elegido = useRef('')

  useEffect(() => {
    let active = true
    request<Array<{ id: string; nombre: string }>>(token, '/api/v1/servicios/')
      .then((lista) => { if (active) setServicios(lista) })
      .catch((failure: Error) => { if (active) setError(failure.message) })
    return () => { active = false }
  }, [token])

  const url = (id: string) => `/api/v1/servicios/${encodeURIComponent(id)}/costos/`

  function elegir(id: string) {
    elegido.current = id
    setServicio(id)
    setDatos(null)
    setError('')
    if (!id) return
    // Una respuesta tardía de otro servicio no debe pisar la del elegido.
    request<Historial>(token, url(id))
      .then((historial) => { if (elegido.current === id) setDatos(historial) })
      .catch((failure: Error) => { if (elegido.current === id) setError(failure.message) })
  }

  async function registrar(event: FormEvent) {
    event.preventDefault()
    const costo = nuevo.costo.trim().replace(',', '.')
    if (!/^\d+(\.\d{1,2})?$/.test(costo) || !nuevo.vigente_desde || !nuevo.fuente.trim()) {
      setError('Indique un costo con hasta dos decimales, la fecha y la fuente.')
      return
    }
    setBusy(true)
    setError('')
    try {
      const historial = await request<Historial>(token, url(servicio), {
        costo: Number(costo).toFixed(2), vigente_desde: nuevo.vigente_desde, fuente: nuevo.fuente.trim(),
      })
      setDatos(historial)
      setNuevo({ costo: '', vigente_desde: '', fuente: '' })
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'No se pudo registrar.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="stack" aria-labelledby="costos">
      <h2 className="t-headline" id="costos">Costos de materiales</h2>
      <label className="lb-field">
        <span className="lb-field__label">Servicio</span>
        <select className="sel" value={servicio} disabled={busy} onChange={(event) => elegir(event.target.value)}>
          <option value="">Elija un servicio</option>
          {servicios.map((s) => <option key={s.id} value={s.id}>{s.nombre}</option>)}
        </select>
      </label>
      {error && <p role="alert">{error}</p>}
      {datos && (
        <>
          <p className="t-body">
            {datos.vigente
              ? 'Rige el último registro con fecha hasta hoy.'
              : datos.costo_base === null
                ? 'Sin costo conocido: las decisiones mostrarán evidencia insuficiente.'
                : `Rige el costo inicial, sin fecha ni fuente: ${bs(datos.costo_base)}.`}
          </p>
          <div>
            {datos.historial.map((f, index) => (
              <div className={index === 0 ? 'line line--top' : 'line'} key={`${f.vigente_desde}-${index}`}>
                <span className="line__label">Desde {dia(f.vigente_desde)} · {f.fuente}</span>
                <span className="line__value--md">{bs(f.costo)}</span>
              </div>
            ))}
          </div>
          <form className="stack" onSubmit={registrar} noValidate>
            <div className="grid grid--3">
              <Field label="Costo nuevo (Bs)" inputMode="decimal" value={nuevo.costo}
                onChange={(event) => setNuevo({ ...nuevo, costo: event.target.value })} />
              <Field label="Vigente desde" type="date" value={nuevo.vigente_desde}
                onChange={(event) => setNuevo({ ...nuevo, vigente_desde: event.target.value })} />
              <Field label="Fuente del dato" maxLength={200} value={nuevo.fuente}
                onChange={(event) => setNuevo({ ...nuevo, fuente: event.target.value })} />
            </div>
            <Button type="submit" variant="secondary" disabled={busy || !online}>Registrar costo</Button>
          </form>
        </>
      )}
    </section>
  )
}
