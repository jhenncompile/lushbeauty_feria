import 'fake-indexeddb/auto'
import { act, renderHook, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { useDurableQueue } from './useDurableQueue'
import type { SendSale } from './types'

const sale = { id: 'uuid-original', label: 'Manicura', amountCents: 12000 }
const body = { uuid_cliente: sale.id, fecha_servicio: '2026-11-30T20:15:00.000Z', origen: 'PWA_OFFLINE' }

it('recupera el registro al reabrir la cola y aísla la cuenta del siguiente inicio de sesión', async () => {
  const first = renderHook(() => useDurableQueue('salon:espa', undefined, false))
  await act(() => first.result.current.persist(sale, body))
  await waitFor(() => expect(first.result.current.queue[0]?.status).toBe('pendiente'))
  first.unmount()

  const other = renderHook(() => useDurableQueue('salon:espb', undefined, false))
  const restored = renderHook(() => useDurableQueue('salon:espa', undefined, false))
  await waitFor(() => expect(restored.result.current.queue[0]?.id).toBe(sale.id))
  expect(other.result.current.queue).toEqual([])
})

it('reenvía el cuerpo original después de perder una respuesta', async () => {
  const send = vi.fn<SendSale>()
    .mockRejectedValueOnce(new Error('Sin respuesta'))
    .mockResolvedValue({ status: 'confirmada' })
  const queue = renderHook(() => useDurableQueue('salon:reintento', 'token', true, send))
  await act(() => queue.result.current.persist(sale, body))
  await waitFor(() => expect(queue.result.current.queue[0]?.error).toBe('Sin respuesta'))
  expect(queue.result.current.queue[0]?.status).toBe('pendiente')
  await act(() => queue.result.current.retry())
  await waitFor(() => expect(queue.result.current.queue[0]?.status).toBe('confirmada'))
  expect(send.mock.calls).toEqual([['token', body], ['token', body]])
})

it('deja en revisión un conflicto sin anunciar una confirmación', async () => {
  const send = vi.fn<SendSale>().mockResolvedValue({ status: 'revision', error: 'Cambió el precio' })
  const queue = renderHook(() => useDurableQueue('salon:conflicto', 'token', true, send))
  await act(() => queue.result.current.persist(sale, body))
  await waitFor(() => expect(queue.result.current.queue[0]).toMatchObject({ status: 'revision', error: 'Cambió el precio' }))
  expect(send).toHaveBeenCalledTimes(1)
})
