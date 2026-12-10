import { useEffect, useId, useState } from 'react'
import { historial } from '../api/historial'
import type { Entrada } from '../api/historial'

const unique = (values: string[]) => Array.from(new Set(values)).sort()
const momento = new Intl.DateTimeFormat('es-BO', { timeZone: 'America/La_Paz', dateStyle: 'short', timeStyle: 'short' })

/** Los campos de un lado del cambio; si hay antes y después, solo los que difieren. */
function campos(lado: Entrada['valor_nuevo'], otro: Entrada['valor_nuevo']) {
  const cambios = Object.entries(lado ?? {}).filter(([campo, valor]) => !otro || JSON.stringify(otro[campo]) !== JSON.stringify(valor))
  if (!cambios.length) return '—'
  return cambios.map(([campo, valor]) => (
    <div key={campo}>{campo}: {typeof valor === 'object' ? JSON.stringify(valor) : String(valor)}</div>
  ))
}

export function HistorialConectado({ token }: { token: string }) {
  const [entradas, setEntradas] = useState<Entrada[]>()
  const [error, setError] = useState('')
  const [usuario, setUsuario] = useState('Todas')
  const [accion, setAccion] = useState('Todas')
  const ids = { usuario: useId(), accion: useId() }

  useEffect(() => {
    let active = true
    historial(token)
      .then((next) => { if (active) setEntradas(next) })
      .catch((failure: Error) => { if (active) setError(failure.message) })
    return () => { active = false }
  }, [token])

  if (error) return <p role="alert">{error}</p>
  if (!entradas) return <p role="status">Cargando historial…</p>
  const filas = entradas.filter((e) => (usuario === 'Todas' || e.usuario === usuario) && (accion === 'Todas' || e.accion === accion))
  return (
    <>
      <div className="toolbar">
        <div>
          <label className="eyebrow" htmlFor={ids.usuario}>Usuaria</label>
          <select className="sel" id={ids.usuario} value={usuario} onChange={(event) => setUsuario(event.target.value)}>
            {['Todas', ...unique(entradas.map((e) => e.usuario))].map((value) => <option key={value}>{value}</option>)}
          </select>
        </div>
        <div>
          <label className="eyebrow" htmlFor={ids.accion}>Acción</label>
          <select className="sel" id={ids.accion} value={accion} onChange={(event) => setAccion(event.target.value)}>
            {['Todas', ...unique(entradas.map((e) => e.accion))].map((value) => <option key={value}>{value}</option>)}
          </select>
        </div>
      </div>
      <div className="scroll">
        <table className="tbl tbl--web">
          <thead>
            <tr>
              <th className="l" scope="col">Fecha y hora</th>
              <th className="l" scope="col">Usuaria</th>
              <th className="l" scope="col">Acción</th>
              <th className="l" scope="col">Registro</th>
              <th className="l" scope="col">Antes</th>
              <th className="l" scope="col">Después</th>
            </tr>
          </thead>
          <tbody>
            {filas.length === 0 && <tr><td colSpan={6} className="l">No hay registros con esos filtros.</td></tr>}
            {filas.map((e) => (
              <tr key={e.id}>
                <td>{momento.format(new Date(e.ocurrido_en))}</td>
                <td className="l">{e.usuario}</td>
                <td className="l">{e.accion}</td>
                <td className="l">{e.entidad}</td>
                <td className="l"><div className="celda-larga">{campos(e.valor_anterior, e.valor_nuevo)}</div></td>
                <td className="l"><div className="celda-larga">{campos(e.valor_nuevo, e.valor_anterior)}</div></td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="t-caption" style={{ marginTop: 'var(--space-3)' }}>Últimos 100 registros.</p>
      </div>
    </>
  )
}
