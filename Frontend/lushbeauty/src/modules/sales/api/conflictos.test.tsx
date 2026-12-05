import { screen, within } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { renderApp } from '../../../test/renderApp'

const ADMIN = { userName: 'Admin', role: 'administradora' as const, token: 'tok' }
const json = (body: unknown) => Promise.resolve(new Response(JSON.stringify(body), { status: 200 }))

afterEach(() => vi.unstubAllGlobals())

it('muestra los rechazos de ventas sin conexión aunque no haya ventas', async () => {
  vi.stubGlobal('fetch', vi.fn((url: string) => (url.endsWith('/ventas/conflictos/')
    ? json([{ uuid_cliente: 'u1', codigo: 'precio_cambiado', causa: 'El precio de Pedicura cambió.', registrado_por: 'Paty',
      fecha_servicio: '2026-03-02T15:00:00Z', ocurrida_en: '2026-03-02T18:00:00Z', resuelta: false }])
    : json([]))))
  renderApp('/web/ventas', ADMIN)
  const seccion = await screen.findByRole('region', { name: 'Rechazos de ventas sin conexión' })
  expect(within(seccion).getByText('El precio de Pedicura cambió.')).toBeInTheDocument()
  expect(within(seccion).getByText(/Paty/)).toBeInTheDocument()
  expect(within(seccion).getByText('Sin confirmar')).toBeInTheDocument()
})
