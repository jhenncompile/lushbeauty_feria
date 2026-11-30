import { useState } from 'react'
import type { ReactNode } from 'react'
import { SessionContext } from './session'
import type { SessionApi } from './session'
import type { Session } from './types'

const OFFLINE_PROFILE = 'lushbeauty.offline-scope'

function localSession(): Session | null {
  try {
    const offlineScope = sessionStorage.getItem(OFFLINE_PROFILE)
    return offlineScope ? { userName: 'Especialista', role: 'especialista', offlineScope, localOnly: true } : null
  } catch {
    return null
  }
}

/** El token vive en memoria. En la pestaña solo se conserva el identificador para la cola local. */
export function SessionProvider({ children, initial }: { children: ReactNode; initial?: Session | null }) {
  const [session, setSession] = useState<Session | null>(() => initial === undefined ? localSession() : initial)
  const api: SessionApi = {
    session,
    signIn: (next) => {
      try {
        if (next.offlineScope) sessionStorage.setItem(OFFLINE_PROFILE, next.offlineScope)
        else sessionStorage.removeItem(OFFLINE_PROFILE)
      } catch {
        // El ingreso sigue siendo válido cuando el navegador bloquea el almacenamiento.
      }
      setSession(next)
    },
    signOut: () => {
      try { sessionStorage.removeItem(OFFLINE_PROFILE) } catch { /* Almacenamiento bloqueado. */ }
      setSession(null)
    },
  }
  return <SessionContext value={api}>{children}</SessionContext>
}
