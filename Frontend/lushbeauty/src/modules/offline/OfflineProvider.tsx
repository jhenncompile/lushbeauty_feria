import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { ConnectionContext } from '../../shared/connection'
import { useSession } from '../identity'
import { useDurableQueue } from './useDurableQueue'
import { OfflineContext } from './queue'
import type { OfflineApi } from './queue'
import type { QueueItem, SendSale } from './types'

interface OfflineProviderProps {
  children: ReactNode
  /** Cola inicial (demos y pruebas). La app arranca con la cola vacía. */
  initialQueue?: QueueItem[]
  /** Fuerza la conexión (pruebas); si no se indica, se sigue al navegador. */
  online?: boolean
  send?: SendSale
  useAccount?: boolean
}

const hhmm = new Intl.DateTimeFormat('es-BO', { hour: '2-digit', minute: '2-digit', hour12: false })

function flush(queue: QueueItem[]): QueueItem[] {
  // El servidor confirma lo pendiente; lo que está en revisión espera a la usuaria.
  return queue.map((item) => (item.status === 'pendiente' ? { ...item, status: 'confirmada' } : item))
}

/**
 * Cola de envío de la cuenta autenticada, con datos sintéticos para las sesiones de prueba.
 */
export function OfflineProvider(props: OfflineProviderProps) {
  return props.useAccount ? <AccountQueue {...props} /> : <OfflineState {...props} />
}

function AccountQueue(props: OfflineProviderProps) {
  const { session } = useSession()
  return <OfflineState {...props} key={session?.offlineScope} scope={session?.offlineScope} token={session?.token} />
}

function OfflineState({ children, initialQueue = [], online: forced, send, scope, token }:
  OfflineProviderProps & { scope?: string; token?: string }) {
  const [browserOnline, setBrowserOnline] = useState(() => (typeof navigator === 'undefined' ? true : navigator.onLine))
  const [queue, setQueue] = useState<QueueItem[]>(initialQueue)
  const online = forced ?? browserOnline
  const durable = useDurableQueue(scope, token, online, send)

  function goOnline(next: boolean) {
    setBrowserOnline(next)
    if (next) setQueue(flush)
  }

  useEffect(() => {
    const on = () => {
      setBrowserOnline(true)
      setQueue(flush)
    }
    const off = () => setBrowserOnline(false)
    window.addEventListener('online', on)
    window.addEventListener('offline', off)
    return () => {
      window.removeEventListener('online', on)
      window.removeEventListener('offline', off)
    }
  }, [])

  const api: OfflineApi = {
    online,
    queue: scope ? durable.queue : queue,
    durable: Boolean(scope),
    storageError: durable.error,
    persist: durable.persist,
    enqueue: (item) =>
      setQueue((current) =>
        current.some((existing) => existing.id === item.id)
          ? current // misma clave: no se duplica
          : [
              {
                ...item,
                timeLabel: `Hoy ${hhmm.format(new Date())}`,
                status: online ? 'confirmada' : 'pendiente',
              },
              ...current,
            ],
      ),
    confirmReview: (id) => {
      if (scope) { void durable.retry(id); return }
      setQueue((current) =>
        current.map((item) =>
          item.id === id ? { id: item.id, label: item.label, timeLabel: item.timeLabel, amountCents: item.amountCents, status: online ? 'confirmada' : 'pendiente' } : item,
        ),
      )
    },
    retry: () => {
      if (!online) return 'offline'
      if (scope) {
        if (!token) return 'login'
        void durable.retry()
        return 'queued'
      }
      setQueue(flush)
      return 'sent'
    },
    simulateOnline: goOnline,
  }

  const pending = api.queue.filter((item) => scope ? item.status !== 'confirmada' : item.status === 'pendiente').length
  return (
    <OfflineContext value={api}>
      <ConnectionContext value={{ online, pending }}>{children}</ConnectionContext>
    </OfflineContext>
  )
}
