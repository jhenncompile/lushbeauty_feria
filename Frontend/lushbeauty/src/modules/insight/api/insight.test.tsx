import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { renderApp } from '../../../test/renderApp'
import type { Respuesta } from './insight'

const ADMIN = { userName: 'Admin', role: 'administradora' as const, token: 'tok' }
const json = (body: unknown, status = 200) => Promise.resolve(new Response(JSON.stringify(body), { status }))
const RESPUESTA: Respuesta = {
  estado: 'respondida', intencion: 'metodos', texto: 'Cobrado por método de pago entre el 01/03/2026 y el 31/03/2026.',
  periodo: { desde: '2026-03-01', hasta: '2026-03-31' }, fuente: 'caja', version: 'reglas-1',
  cifras: [{ etiqueta: 'QR', valor: '700.00', tipo: 'dinero' }, { etiqueta: 'Ventas', valor: '3', tipo: 'numero' }],
}

afterEach(() => vi.unstubAllGlobals())

it('responde con las cifras del servidor y el enlace a su fuente', async () => {
  const user = userEvent.setup()
  const fetch = vi.fn<(url: string, init?: RequestInit) => Promise<Response>>(() => json(RESPUESTA))
  vi.stubGlobal('fetch', fetch)
  renderApp('/web/insight', ADMIN)
  await user.type(screen.getByLabelText('Su pregunta'), 'método de pago en marzo')
  await user.click(screen.getByRole('button', { name: 'Preguntar' }))
  expect(await screen.findByText(RESPUESTA.texto)).toBeInTheDocument()
  expect(screen.getByText('Bs 700,00')).toBeInTheDocument()
  expect(screen.getByText('3')).toBeInTheDocument()
  expect(screen.getByRole('link', { name: 'Ver reporte fuente' })).toHaveAttribute('href', '/web/caja')
  expect(screen.getByLabelText('Su pregunta')).toHaveValue('')
  expect(JSON.parse(String(fetch.mock.calls[0][1]?.body))).toEqual({ pregunta: 'método de pago en marzo' })
})

it('una pregunta sugerida se envía y un rechazo se explica', async () => {
  const user = userEvent.setup()
  vi.stubGlobal('fetch', vi.fn(() => json({ detail: 'No tiene permiso para consultar eso.' }, 403)))
  renderApp('/web/insight', ADMIN)
  await user.click(screen.getByRole('button', { name: '¿Cuánto se cobró en caja este mes?' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('No tiene permiso')
})

it('sin conexión no permite preguntar', () => {
  vi.stubGlobal('fetch', vi.fn())
  renderApp('/web/insight', ADMIN, { online: false })
  expect(screen.getByRole('button', { name: 'Preguntar' })).toBeDisabled()
})
