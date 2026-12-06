import { screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { renderApp } from '../test/renderApp'

const ADMIN = { userName: 'Admin', role: 'administradora' as const, token: 'tok' }
const json = (body: unknown, status = 200) => Promise.resolve(new Response(JSON.stringify(body), { status }))
const PANEL = {
  hay_datos: true, ventas: 2, servicios: 3, bruto: '300.00', descuentos: '15.00', cobrado: '285.00', comisiones: '105.00',
  propinas: '0.00', descuento_pct: '0.05', por_metodo: { QR: '200.00', EFECTIVO: '85.00' }, por_dia: [], por_especialista: [],
}

afterEach(() => vi.unstubAllGlobals())

describe('celular de la administradora con sesión', () => {
  it.each([
    ['/guard', 'Lush Guard', 'Edición de liquidación cerrada'],
    ['/insight', 'Lush Insight', '¿Qué servicios tuvieron más descuentos esta semana?'],
    ['/importar', 'Importar planilla', 'Planilla_agosto_2026.xlsx'],
    ['/importar/revisar', 'Importar planilla', 'Planilla_agosto_2026.xlsx'],
    ['/decisiones', 'Decisiones', 'Descuento en Manicura gel'],
    ['/decisiones/comparacion', 'Decisiones', 'Descuento en Manicura gel'],
    ['/decisiones/recomendacion', 'Decisiones', 'Mantener el precio de Bs 120'],
    ['/decisiones/historial', 'Decisiones', 'DEC-01'],
  ])('%s usa el servidor y no la maqueta', async (ruta, titulo, deMaqueta) => {
    vi.stubGlobal('fetch', vi.fn((url: string) => json(url.endsWith('/bitacora/') ? { nota: '', decisiones: [] } : [])))
    renderApp(ruta, ADMIN)
    expect(await screen.findByRole('heading', { name: titulo })).toBeInTheDocument()
    expect(screen.queryByText(deMaqueta)).not.toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Volver' })).toBeInTheDocument()
  })

  it('«Hoy» muestra lo cobrado hoy según el servidor y las alertas pendientes', async () => {
    const fetch = vi.fn((url: string) => (url.includes('/alertas/') ? json([{ estado: 'PENDIENTE' }, { estado: 'REVISADA' }]) : json(PANEL)))
    vi.stubGlobal('fetch', fetch)
    renderApp('/hoy', ADMIN)
    expect(await screen.findByText('Cobrado hoy · 3 servicios registrados')).toBeInTheDocument()
    expect(screen.getByText('Bs 285,00')).toBeInTheDocument()
    expect(screen.getByText('Bs 200,00')).toBeInTheDocument()
    expect(within(screen.getByRole('link', { name: /Lush Guard/ })).getByText('1 por revisar')).toBeInTheDocument()
    expect(screen.queryByText('Ilustrativo')).not.toBeInTheDocument()
    expect(fetch.mock.calls.find(([url]) => url.includes('/panel/'))?.[0]).toMatch(/desde=(\d{4}-\d\d-\d\d)&hasta=\1$/)
  })

  it('«Hoy» sin ventas lo dice en vez de mostrar cero', async () => {
    vi.stubGlobal('fetch', vi.fn((url: string) => (url.includes('/alertas/') ? json([]) : json({ ...PANEL, hay_datos: false }))))
    renderApp('/hoy', ADMIN)
    expect(await screen.findByText('Todavía no hay ventas confirmadas hoy.')).toBeInTheDocument()
    expect(screen.queryByText('Bs 0,00')).not.toBeInTheDocument()
  })

  it('«Hoy» avisa si no puede consultar', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.reject(new Error('sin red'))))
    renderApp('/hoy', ADMIN)
    expect(await screen.findByRole('alert')).toHaveTextContent('No hubo respuesta del servidor')
  })
})
