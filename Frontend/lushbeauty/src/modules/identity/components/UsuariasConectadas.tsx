import { useEffect, useState } from 'react'
import { PERMISSION_COLUMNS } from '../permissions'
import type { UserRow } from '../permissions'
import { UsuariasTabla } from './UsuariasTabla'

interface Usuaria { id: string; nombre: string; roles: string[]; permisos: string[] }

const ROLES: Record<string, string> = { ADMINISTRADORA: 'Administradora', ESPECIALISTA: 'Especialista', LECTOR: 'Lector de reportes' }
/** El permiso que habilita cada columna, en el orden de `PERMISSION_COLUMNS`. */
const PERMISOS = ['VENTA_REGISTRAR', 'LIQUIDACION_VER_PROPIA', 'LIQUIDACION_APROBAR', 'ADMIN_USUARIOS', 'REPORTES_VER']

const fila = (u: Usuaria): UserRow => ({
  name: u.nombre,
  role: u.roles.map((rol) => ROLES[rol] ?? rol).join(' y '),
  permissions: PERMISSION_COLUMNS.map((_, index) => (u.permisos.includes(PERMISOS[index]) ? 'Sí' : 'No')),
})

export function UsuariasConectadas({ token }: { token: string }) {
  const [usuarias, setUsuarias] = useState<UserRow[]>()
  const [error, setError] = useState(false)

  useEffect(() => {
    let active = true
    fetch('/api/identity/usuarios', { cache: 'no-store', headers: { Authorization: `Bearer ${token}` } })
      .then(async (response) => {
        if (!response.ok) throw new Error()
        const next = (await response.json()) as Usuaria[]
        if (active) setUsuarias(next.map(fila))
      })
      .catch(() => { if (active) setError(true) })
    return () => { active = false }
  }, [token])

  if (error) return <p role="alert">No se pudo consultar las usuarias.</p>
  if (!usuarias) return <p role="status">Cargando usuarias…</p>
  return <UsuariasTabla users={usuarias} />
}
