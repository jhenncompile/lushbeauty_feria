import { useEffect, useState } from 'react'
import { change, list } from './persistence/cola'
import type { DurableItem, NewQueueItem, SendSale } from './types'

const LEASE_MS = 30_000
const DATES = new Intl.DateTimeFormat('es-BO', {
  timeZone: 'America/La_Paz', dateStyle: 'short', timeStyle: 'short',
})

function announceChange() {
  if (typeof BroadcastChannel === 'undefined') return
  const channel = new BroadcastChannel('lushbeauty-offline')
  channel.postMessage(null)
  channel.close()
}

const activeItem = (item: DurableItem) => item.status === 'pendiente' || item.status === 'enviada'

export function useDurableQueue(scope: string | undefined, token: string | undefined, online: boolean, send?: SendSale) {
  const [rows, setRows] = useState<DurableItem[]>([])
  const [responses, setResponses] = useState<Record<string, unknown>>({})
  const [error, setError] = useState('')
  const [version, setVersion] = useState(0)

  useEffect(() => {
    if (!scope) return
    let active = true
    let timer: ReturnType<typeof setTimeout> | undefined
    const channel = typeof BroadcastChannel === 'undefined' ? null : new BroadcastChannel('lushbeauty-offline')
    if (channel) channel.onmessage = () => setVersion((value) => value + 1)

    async function pump() {
      if (!active || !scope) return
      const items = (await list(scope)).sort((a, b) => a.createdAt - b.createdAt)
      if (!active) return
      setRows(items)
      setError('')
      if (!token || !send || !online) return
      const now = Date.now()
      const scheduled = items.filter(activeItem).sort((a, b) => a.retryAt - b.retryAt)
      const next = scheduled[0]
      if (!next) return
      if (next.retryAt > now) {
        timer = setTimeout(run, Math.min(next.retryAt - now, LEASE_MS))
        return
      }

      const claim = await change(scope, next.id, (item) => {
        if (!item?.body || !activeItem(item) || item.retryAt > Date.now()) return
        return { ...item, status: 'enviada', attempts: item.attempts + 1, retryAt: Date.now() + LEASE_MS }
      })
      if (!claim?.body) {
        if (active) timer = setTimeout(run, 0)
        return
      }
      if (!active) {
        await change(scope, claim.id, (item) => item?.attempts === claim.attempts && item.status === 'enviada'
          ? { ...item, status: 'pendiente', retryAt: 0 }
          : undefined)
        announceChange()
        return
      }
      setRows((current) => current.map((item) => item.id === claim.id ? claim : item))
      try {
        const result = await send(token, claim.body)
        await change(scope, claim.id, (item) => item?.attempts === claim.attempts && item.status === 'enviada'
          ? { ...item, status: result.status, error: result.error, retryAt: 0,
              body: result.status === 'confirmada' ? undefined : item.body }
          : undefined)
        if (active && result.response) setResponses((current) => ({ ...current, [claim.id]: result.response }))
      } catch (failure) {
        const message = failure instanceof Error ? failure.message : 'El servidor no confirmó la venta.'
        await change(scope, claim.id, (item) => item?.attempts === claim.attempts && item.status === 'enviada'
          ? { ...item, status: 'pendiente', error: message, retryAt: Date.now() + Math.min(60_000, 1000 * 2 ** item.attempts) }
          : undefined)
      }
      announceChange()
      if (active) timer = setTimeout(run, 0)
    }

    function run() {
      void pump().catch(() => { if (active) setError('No se pudo acceder a la cola de este dispositivo.') })
    }

    run()
    return () => {
      active = false
      clearTimeout(timer)
      channel?.close()
    }
  }, [scope, token, online, send, version])

  function refresh() {
    announceChange()
    setVersion((value) => value + 1)
  }

  async function persist(item: NewQueueItem, body: object) {
    if (!scope) throw new Error('No se pudo identificar la cola de esta cuenta.')
    const now = Date.now()
    await change(scope, item.id, (saved) => saved ?? {
      ...item, body, scope, createdAt: now, status: 'pendiente', retryAt: 0, attempts: 0,
      timeLabel: DATES.format(now),
    })
    refresh()
  }

  async function retry(id?: string) {
    if (!scope) return
    try {
      const items = await list(scope)
      await Promise.all(items.filter((item) =>
        id ? item.id === id && item.status === 'revision' : item.status === 'pendiente',
      ).map((item) => change(scope, item.id, (current) =>
        current?.status === item.status ? { ...current, status: 'pendiente', retryAt: 0 } : undefined,
      )))
      refresh()
    } catch {
      setError('No se pudo acceder a la cola de este dispositivo.')
    }
  }

  return {
    queue: rows.filter((item) => item.scope === scope).toReversed().map(({ id, label, amountCents, timeLabel, status, error }) =>
      ({ id, label, amountCents, timeLabel, status, error, response: responses[id] })),
    persist, retry, error,
  }
}
