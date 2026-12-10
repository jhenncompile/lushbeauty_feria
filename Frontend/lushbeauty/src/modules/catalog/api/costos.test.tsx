import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { renderApp } from '../../../test/renderApp'

const ADMIN = { userName: 'Admin', role: 'administradora' as const, token: 'tok' }
const json = (body: unknown, status = 200) => Promise.resolve(new Response(JSON.stringify(body), { status }))
const FILA = { costo: '18.00', vigente_desde: '2026-03-01', fuente: 'Factura 12' }

afterEach(() => vi.unstubAllGlobals())

it('muestra el historial de costos de un servicio y registra uno nuevo con su fuente', async () => {
  const user = userEvent.setup()
  const fetch = vi.fn((url: string, init?: RequestInit) => {
    if (url.endsWith('/costos/')) {
      return json({ vigente: FILA, costo_base: '15.00', historial: [FILA] }, init?.method === 'POST' ? 201 : 200)
    }
    if (url.endsWith('/servicios/')) return json([{ id: 's1', nombre: 'Pedicura', categoria: 'Uñas', precio_lista: '100.00', activo: true }])
    return json([])
  })
  vi.stubGlobal('fetch', fetch)
  renderApp('/web/catalogo', ADMIN)
  await user.click(await screen.findByRole('button', { name: 'Costos' }))
  const seccion = await screen.findByRole('region', { name: 'Costos de materiales' })
  await within(seccion).findByRole('option', { name: 'Pedicura' })
  await user.selectOptions(within(seccion).getByLabelText('Servicio'), 's1')
  expect(await within(seccion).findByText(/Factura 12/)).toBeInTheDocument()
  expect(within(seccion).getByText('Bs 18,00')).toBeInTheDocument()
  await user.type(within(seccion).getByLabelText('Costo nuevo (Bs)'), '20,5')
  await user.type(within(seccion).getByLabelText('Vigente desde'), '2026-04-01')
  await user.type(within(seccion).getByLabelText('Fuente del dato'), 'Cotización')
  await user.click(within(seccion).getByRole('button', { name: 'Registrar costo' }))
  await waitFor(() => expect(fetch.mock.calls.some(([, init]) => init?.method === 'POST')).toBe(true))
  const envio = fetch.mock.calls.find(([, init]) => init?.method === 'POST')
  expect(JSON.parse(String(envio?.[1]?.body))).toEqual({ costo: '20.50', vigente_desde: '2026-04-01', fuente: 'Cotización' })
})
