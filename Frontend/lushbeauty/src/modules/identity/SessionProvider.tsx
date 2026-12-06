import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { SessionContext } from './session'
import type { SessionApi } from './session'
import { roleFromCodes } from './api/auth'
import type { Session } from './types'

const OFFLINE_PROFILE = 'lushbeauty.offline-scope'
// Solo dura mientras la pestaña esté abierta; al recargar se valida con el servidor antes de usarla.
const SAVED_SESSION = 'lushbeauty.sesion'

function savedSession(): Session | null {
  try {
    const raw = sessionStorage.getItem(SAVED_SESSION)
    return raw ? (JSON.parse(raw) as Session) : null
  } catch {
    return null
  }
}

function forget() {
  try { sessionStorage.removeItem(SAVED_SESSION) } catch { /* Almacenamiento bloqueado. */ }
}

function localSession(): Session | null {
  try {
    const offlineScope = sessionStorage.getItem(OFFLINE_PROFILE)
    return offlineScope ? { userName: 'Especialista', role: 'especialista', offlineScope, localOnly: true } : null
  } catch {
    return null
  }
}

/** La sesión se guarda en la pestaña (no en disco) para sobrevivir a una recarga; el servidor la revalida al volver. */
export function SessionProvider({ children, initial }: { children: ReactNode; initial?: Session | null }) {
  const [session, setSession] = useState<Session | null>(() => initial === undefined ? localSession() : initial)
  const [restoring, setRestoring] = useState(() => initial === undefined && savedSession()?.token !== undefined)

  useEffect(() => {
    if (!restoring) return
    const saved = savedSession()
    if (!saved?.token) return
    let active = true
    fetch('/api/auth/me', { cache: 'no-store', headers: { Authorization: `Bearer ${saved.token}` } })
      .then(async (response) => {
        if (response.status === 401) { forget(); return }
        if (!response.ok) return
        const me = (await response.json()) as { nombre: string; roles: string[] }
        const role = roleFromCodes(me.roles)
        if (active && role) setSession({ ...saved, userName: me.nombre, role })
        else if (!role) forget()
      })
      .catch(() => { /* Sin conexión: se queda con lo local. */ })
      .finally(() => { if (active) setRestoring(false) })
    return () => { active = false }
    // Solo al montar.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const api: SessionApi = {
    session,
    signIn: (next) => {
      try {
        if (next.offlineScope) sessionStorage.setItem(OFFLINE_PROFILE, next.offlineScope)
        else sessionStorage.removeItem(OFFLINE_PROFILE)
      } catch {
        // El ingreso sigue siendo válido cuando el navegador bloquea el almacenamiento.
      }
      try {
        if (next.token) sessionStorage.setItem(SAVED_SESSION, JSON.stringify(next))
        else forget()
      } catch { /* Sin almacenamiento, la sesión dura hasta recargar. */ }
      setSession(next)
    },
    signOut: () => {
      try { sessionStorage.removeItem(OFFLINE_PROFILE) } catch { /* Almacenamiento bloqueado. */ }
      forget()
      setSession(null)
    },
  }
  if (restoring) return null
  return <SessionContext value={api}>{children}</SessionContext>
}
