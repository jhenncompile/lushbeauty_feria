import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { renderApp } from '../../../test/renderApp'
import type { Panel } from './panel'

const ADMIN = { userName: 'Admin', role: 'administradora' as const, token: 'tok' }
const json = (body: unknown, status = 200) => Promise.resolve(new Response(JSON.stringify(body), { status }))
const TOTALES = { servicios: 3, bruto: '300.00', descuentos: '15.00', cobrado: '285.00', comisiones: '105.00', propinas: '10.00' }
const PANEL: Panel = {
  ...TOTALES, hay_datos: true, ventas: 2, descuento_pct: '0.0500', por_metodo: { QR: '200.00', EFECTIVO: '85.00' },
  por_dia: [], por_especialista: [{ ...TOTALES, especialista_id: 'e1', nombre: 'Marta' }],
}
const VACIO: Panel = {
  hay_datos: false, ventas: 0, servicios: 0, bruto: '0.00', descuentos: '0.00', cobrado: '0.00', comisiones: '0.00',
  propinas: '0.00', descuento_pct: null, por_metodo: {}, por_dia: [], por_especialista: [],
}

afterEach(() => vi.unstubAllGlobals())

it('muestra las cifras del servidor, cada una con su reporte fuente', async () => {
  const fetch = vi.fn<(url: string, init?: RequestInit) => Promise<Response>>(() => json(PANEL))
  vi.stubGlobal('fetch', fetch)
  renderApp('/web/panel', ADMIN)
  const resumen = await screen.findByRole('region', { name: 'Resumen' })
  expect(within(resumen).getByText('Bs 285,00')).toBeInTheDocument()
  expect(within(resumen).getByText('5 % del bruto')).toBeInTheDocument()
  expect(within(resumen).getByRole('link', { name: 'Ver ventas' })).toHaveAttribute('href', '/web/ventas')
  expect(within(resumen).getByRole('link', { name: 'Ver nómina' })).toHaveAttribute('href', '/web/nomina')
  expect(screen.getByRole('link', { name: 'Ver caja' })).toHaveAttribute('href', '/web/caja')
  expect(screen.queryByText('Ilustrativo')).not.toBeInTheDocument()
  expect(fetch.mock.calls.find(([url]) => url.includes('/panel/'))?.[0]).toMatch(/\/analytics\/panel\/\?desde=\d{4}-\d\d-01&hasta=\d{4}-\d\d-\d\d$/)
})

it('filtra por período y especialista', async () => {
  const user = userEvent.setup()
  const fetch = vi.fn<(url: string) => Promise<Response>>(() => json(PANEL))
  vi.stubGlobal('fetch', fetch)
  renderApp('/web/panel', ADMIN)
  await user.selectOptions(await screen.findByLabelText('Especialista'), 'e1')
  await user.clear(screen.getByLabelText('Desde'))
  await user.type(screen.getByLabelText('Desde'), '2026-01-05')
  await user.click(screen.getByRole('button', { name: 'Consultar período' }))
  await screen.findByRole('region', { name: 'Resumen' })
  expect(fetch.mock.calls.at(-1)?.[0]).toMatch(/desde=2026-01-05&hasta=[\d-]+&especialista_id=e1$/)
})

it('filtra por servicio', async () => {
  const user = userEvent.setup()
  const fetch = vi.fn((url: string) => (url.endsWith('/servicios/') ? json([{ id: 's1', nombre: 'Pedicura' }]) : json(PANEL)))
  vi.stubGlobal('fetch', fetch)
  renderApp('/web/panel', ADMIN)
  await screen.findByRole('option', { name: 'Pedicura' })
  await user.selectOptions(screen.getByLabelText('Servicio'), 's1')
  await user.click(screen.getByRole('button', { name: 'Consultar período' }))
  await screen.findByRole('region', { name: 'Resumen' })
  expect(fetch.mock.calls.at(-1)?.[0]).toMatch(/&servicio_id=s1$/)
})

it('sin datos lo dice, en vez de mostrar ceros', async () => {
  vi.stubGlobal('fetch', vi.fn(() => json(VACIO)))
  renderApp('/web/panel', ADMIN)
  expect(await screen.findByText(/No hay ventas confirmadas en este período/)).toBeInTheDocument()
  expect(screen.queryByText('Bs 0,00')).not.toBeInTheDocument()
})

it('avisa mientras carga y permite reintentar si falla', async () => {
  const user = userEvent.setup()
  const fetch = vi.fn((url: string) => (url.endsWith('/servicios/') ? json([]) : json({ detail: 'El rango no puede pasar de 366 días.' }, 400)))
  vi.stubGlobal('fetch', fetch)
  renderApp('/web/panel', ADMIN)
  expect(screen.getByText('Cargando panel…')).toBeInTheDocument()
  expect(await screen.findByRole('alert')).toHaveTextContent('366 días')
  await user.click(screen.getByRole('button', { name: 'Reintentar consulta' }))
  expect(fetch.mock.calls.filter(([url]) => url.includes('/panel/'))).toHaveLength(2)
})

it('el lector no ve enlaces a pantallas que no puede abrir', async () => {
  vi.stubGlobal('fetch', vi.fn(() => json(PANEL)))
  renderApp('/web/panel', { ...ADMIN, role: 'lector' })
  await screen.findByRole('region', { name: 'Resumen' })
  expect(screen.queryByRole('link', { name: 'Ver ventas' })).not.toBeInTheDocument()
  expect(screen.queryByRole('link', { name: 'Ver caja' })).not.toBeInTheDocument()
})
