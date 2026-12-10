import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { renderApp } from '../../../test/renderApp'
import type { Evento } from './eventos'

const ADMIN = { userName: 'Admin', role: 'administradora' as const, token: 'tok' }
const json = (body: unknown, status = 200) => Promise.resolve(new Response(JSON.stringify(body), { status }))
const FALLIDO: Evento = {
  id: 'e1', tipo: 'liquidacion.aprobada', estado: 'FALLIDO', intentos: 5, ultimo_error: 'TimeoutError: sin respuesta',
  creado_en: '2026-03-09T14:00:00Z', enviado_en: null,
}

afterEach(() => vi.unstubAllGlobals())

it('muestra los envíos fallidos reales y permite reintentarlos', async () => {
  const user = userEvent.setup()
  let eventos = [FALLIDO]
  const fetch = vi.fn((url: string) => {
    if (url.endsWith('/reintentar/')) {
      eventos = [{ ...FALLIDO, estado: 'PENDIENTE', intentos: 0, ultimo_error: null }]
      return json(eventos[0])
    }
    return json(eventos)
  })
  vi.stubGlobal('fetch', fetch)
  renderApp('/web/ajustes', ADMIN)
  await user.click(await screen.findByRole('button', { name: 'Avisos' }))
  const seccion = await screen.findByRole('region', { name: 'Avisos con n8n' })
  expect(await within(seccion).findByText('Liquidación aprobada')).toBeInTheDocument()
  expect(within(seccion).getByText('Falló')).toBeInTheDocument()
  expect(within(seccion).getByText(/TimeoutError/)).toBeInTheDocument()
  await user.click(within(seccion).getByRole('button', { name: 'Reintentar' }))
  expect(await within(seccion).findByText('En cola')).toBeInTheDocument()
  expect(fetch.mock.calls.some(([url]) => url.endsWith('/eventos/e1/reintentar/'))).toBe(true)
})

it('sin avisos lo dice y no muestra los ejemplos', async () => {
  vi.stubGlobal('fetch', vi.fn(() => json([])))
  renderApp('/web/ajustes', ADMIN)
  await userEvent.setup().click(await screen.findByRole('button', { name: 'Avisos' }))
  expect(await screen.findByText('Todavía no hay avisos.')).toBeInTheDocument()
  expect(screen.queryByText(/Katherine sigue sin correo|aviso a Katherine/)).not.toBeInTheDocument()
})
