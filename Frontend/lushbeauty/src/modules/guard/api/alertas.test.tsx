import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { renderApp } from '../../../test/renderApp'
import type { Alerta } from './alertas'

const ADMIN = { userName: 'Admin', role: 'administradora' as const, token: 'tok' }
const json = (body: unknown, status = 200) => Promise.resolve(new Response(JSON.stringify(body), { status }))
const ALERTA: Alerta = {
  id: 'a1', tipo: 'DESCUENTO_EXCEDIDO', entidad: 'linea_venta', entidad_id: 'l1', estado: 'PENDIENTE', revisada_por: null,
  creada_en: '2026-03-02T15:00:00Z',
  detalle: { regla: 'Descuento sobre el umbral que requiere aprobación', valor: '0.2000', umbral: '0.10', descripcion: 'Conviene revisar su motivo.' },
}

function servidor() {
  let alertas = [ALERTA]
  const fetch = vi.fn((url: string, init?: RequestInit) => {
    if (url.endsWith('/analizar/')) return json({ nuevas: 0 })
    if (url.endsWith('/revisar/')) {
      alertas = [{ ...ALERTA, estado: 'REVISADA' }]
      return json(alertas[0])
    }
    return json(init?.method ? {} : alertas)
  })
  vi.stubGlobal('fetch', fetch)
  return fetch
}

afterEach(() => vi.unstubAllGlobals())

it('muestra regla, dato y umbral, y marca como revisada sin borrar', async () => {
  const user = userEvent.setup()
  const fetch = servidor()
  renderApp('/web/guard', ADMIN)
  expect(await screen.findByText(ALERTA.detalle.regla)).toBeInTheDocument()
  expect(screen.getByText('20 %')).toBeInTheDocument()
  expect(screen.getByText('10 %')).toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: 'Marcar revisada' }))
  expect(await screen.findByText('Revisada')).toBeInTheDocument()
  expect(screen.getByText(ALERTA.detalle.regla)).toBeInTheDocument()
  expect(fetch.mock.calls.some(([url]) => url.endsWith('/alertas/a1/revisar/'))).toBe(true)
})

it('analiza el período solo cuando se pide y dice cuántas alertas nuevas hay', async () => {
  const user = userEvent.setup()
  const fetch = servidor()
  renderApp('/web/guard', ADMIN)
  await screen.findByText(ALERTA.detalle.regla)
  expect(fetch.mock.calls.every(([, init]) => !init?.method)).toBe(true)
  await user.click(screen.getByRole('button', { name: 'Analizar período' }))
  expect(await screen.findByText('Análisis terminado: sin alertas nuevas.')).toBeInTheDocument()
  const envio = fetch.mock.calls.find(([url]) => url.endsWith('/analizar/'))
  expect(Object.keys(JSON.parse(String(envio?.[1]?.body)))).toEqual(['desde', 'hasta'])
})

it('sin conexión no permite analizar ni revisar', async () => {
  servidor()
  renderApp('/web/guard', ADMIN, { online: false })
  await screen.findByText(ALERTA.detalle.regla)
  await waitFor(() => expect(screen.getByRole('button', { name: 'Marcar revisada' })).toBeDisabled())
  expect(screen.getByRole('button', { name: 'Analizar período' })).toBeDisabled()
})
