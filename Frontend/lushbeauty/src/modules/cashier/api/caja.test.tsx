import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { renderApp } from '../../../test/renderApp'
import { isoDay } from './caja'
import type { CierreApi } from './caja'

const json = (body: unknown, status = 200) => Promise.resolve(new Response(JSON.stringify(body), { status }))
const ADMIN = { userName: 'Admin', role: 'administradora' as const, token: 'tok' }
const DAY = isoDay(new Date())
const CASH_ROW: CierreApi = {
  id: 'cash', fecha: DAY, metodo: 'EFECTIVO', esperado: '100.00', declarado: '95.00', diferencia: '-5.00',
  estado: 'FALTA', justificacion: 'Cambio dado', aprobado: false, aprobado_en: null,
}

afterEach(() => vi.unstubAllGlobals())

it('registra efectivo y QR declarados y muestra enseguida el historial del servidor', async () => {
  const user = userEvent.setup()
  const qr = { ...CASH_ROW, id: 'qr', metodo: 'QR', esperado: '50.00', declarado: '48.00',
    diferencia: '-2.00', justificacion: 'Comprobante pendiente' }
  const fetch = vi.fn((url: string, init?: RequestInit) => {
    if (init?.method === 'POST') return json([CASH_ROW, qr], 201)
    if (url.includes('/caja/resumen/')) return json([{ dia: DAY, por_metodo: { EFECTIVO: '100.00', QR: '50.00' } }])
    return json([])
  })
  vi.stubGlobal('fetch', fetch)
  renderApp('/web/caja', ADMIN)
  await user.type(await screen.findByLabelText('Efectivo declarado (Bs)'), '95')
  await user.type(screen.getByLabelText('Justificación de Efectivo'), 'Cambio dado')
  await user.type(screen.getByLabelText('QR declarado (Bs)'), '48')
  await user.type(screen.getByLabelText('Justificación de QR'), 'Comprobante pendiente')
  await user.type(screen.getByLabelText('Transferencia declarada (Bs)'), '0')
  await user.click(screen.getByRole('button', { name: 'Guardar conteo' }))
  await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Confirmar conteo' }))
  await waitFor(() => expect(fetch.mock.calls.some(([, init]) => init?.method === 'POST')).toBe(true))
  const post = fetch.mock.calls.find(([, init]) => init?.method === 'POST')
  const body = JSON.parse(String(post?.[1]?.body))
  expect(body).toEqual({ fecha: DAY, declaraciones: [
    { metodo: 'EFECTIVO', declarado: '95.00', justificacion: 'Cambio dado' },
    { metodo: 'QR', declarado: '48.00', justificacion: 'Comprobante pendiente' },
    { metodo: 'TRANSFERENCIA', declarado: '0.00' },
  ] })
  expect(await screen.findByRole('button', { name: 'Aprobar QR' })).toBeInTheDocument()
})

it('recupera la aprobación guardada si se perdió la respuesta del POST', async () => {
  const user = userEvent.setup()
  let stored = CASH_ROW
  const fetch = vi.fn(async (url: string, init?: RequestInit) => {
    if (url.endsWith('/cash/aprobar/')) {
      expect(init?.headers).toMatchObject({ Authorization: 'Bearer tok' })
      stored = { ...CASH_ROW, aprobado: true, aprobado_en: '2026-11-30T20:00:00Z' }
      throw new TypeError('network')
    }
    return url.includes('/caja/resumen/') ? json([]) : json([stored])
  })
  vi.stubGlobal('fetch', fetch)
  renderApp('/web/caja', ADMIN)
  await user.click(await screen.findByRole('button', { name: 'Aprobar Efectivo' }))
  await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Confirmar aprobación' }))
  expect(await screen.findByText('Aprobado')).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Aprobar Efectivo' })).not.toBeInTheDocument()
  expect(screen.getByLabelText('Efectivo declarado (Bs)')).toBeDisabled()
  expect(fetch.mock.calls.filter(([url]) => url.endsWith('/cash/aprobar/'))).toHaveLength(1)
})

it('una especialista no consulta endpoints de caja al entrar a la PWA', () => {
  const fetch = vi.fn<(url: string) => Promise<Response>>(() => json([]))
  vi.stubGlobal('fetch', fetch)
  renderApp('/caja', { userName: 'Especialista', role: 'especialista', token: 'tok' })
  expect(fetch.mock.calls.some(([url]) => String(url).includes('/caja/'))).toBe(false)
})

it('muestra los métodos aprobados al volver a entrar y bloquea la aprobación sin conexión', async () => {
  const approved = { ...CASH_ROW, aprobado: true, aprobado_en: '2026-11-30T20:00:00Z' }
  const qr = { ...CASH_ROW, id: 'qr', metodo: 'QR' }
  vi.stubGlobal('fetch', vi.fn((url: string) => url.includes('/caja/resumen/') ? json([]) : json([approved, qr])))
  renderApp('/web/caja', ADMIN, { online: false })
  expect(await screen.findByText('Aprobado')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Aprobar QR' })).toBeDisabled()
  expect(screen.getByLabelText('Efectivo declarado (Bs)')).toHaveValue('95.00')
  expect(screen.queryByRole('button', { name: 'Aprobar Efectivo' })).not.toBeInTheDocument()
})
