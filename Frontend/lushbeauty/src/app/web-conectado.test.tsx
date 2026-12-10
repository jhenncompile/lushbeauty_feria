import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { renderApp } from '../test/renderApp'

const ADMIN = { userName: 'Admin', role: 'administradora' as const, token: 'tok' }
const json = (body: unknown, status = 200) => Promise.resolve(new Response(JSON.stringify(body), { status }))
const entrada = (id: string, usuario: string, accion: string, extra: object = {}) => ({
  id, usuario, accion, entidad: 'servicio', entidad_id: id, ocurrido_en: '2026-12-05T15:00:00Z',
  valor_anterior: null, valor_nuevo: null, ...extra,
})

afterEach(() => vi.unstubAllGlobals())

describe('web de la administradora con sesión', () => {
  it('auditoría: muestra el historial del servidor, solo lo que cambió, y filtra', async () => {
    const user = userEvent.setup()
    vi.stubGlobal('fetch', vi.fn((url: string) => json(url.includes('/historial') ? [
      entrada('1', 'Ana', 'MODIFICAR', { valor_anterior: { precio_lista: '80.00', nombre: 'Corte' }, valor_nuevo: { precio_lista: '90.00', nombre: 'Corte' } }),
      entrada('2', 'Sistema', 'CREAR', { valor_nuevo: { nombre: 'Tinte' } }),
    ] : [])))
    renderApp('/web/auditoria', ADMIN)
    const tabla = await screen.findByRole('table')
    expect(within(tabla).getByText('precio_lista: 80.00')).toBeInTheDocument()
    expect(within(tabla).getByText('precio_lista: 90.00')).toBeInTheDocument()
    expect(within(tabla).queryByText(/nombre: Corte/)).not.toBeInTheDocument()
    expect(screen.queryByText('Registros ilustrativos.')).not.toBeInTheDocument()
    await user.selectOptions(screen.getByLabelText('Usuaria'), 'Sistema')
    expect(within(tabla).queryByText('precio_lista: 90.00')).not.toBeInTheDocument()
    expect(within(tabla).getByText('nombre: Tinte')).toBeInTheDocument()
  })

  it('auditoría: avisa si no puede consultar', async () => {
    vi.stubGlobal('fetch', vi.fn(() => json({}, 500)))
    renderApp('/web/auditoria', ADMIN)
    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo consultar el historial.')
  })

  it('catálogo: lista los servicios y precios del servidor, sin combos de ejemplo', async () => {
    vi.stubGlobal('fetch', vi.fn((url: string) => json(url.endsWith('/servicios/')
      ? [{ id: 's1', nombre: 'Alisado de prueba', categoria: 'Cabello', precio_lista: '321.50', activo: true }] : [])))
    renderApp('/web/catalogo', ADMIN)
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Servicios' }))
    const lista = await screen.findByRole('region', { name: 'Servicios' })
    expect(await within(lista).findByText('Alisado de prueba')).toBeInTheDocument()
    expect(within(lista).getByText('Bs 321,50')).toBeInTheDocument()
    expect(screen.queryByText('Manicura gel')).not.toBeInTheDocument()
    expect(screen.queryByText('Manicura + Pedicura + Tips')).not.toBeInTheDocument()
  })

  it('ajustes: lista las usuarias reales según sus permisos y no ofrece botones sin efecto', async () => {
    vi.stubGlobal('fetch', vi.fn((url: string) => json(url.includes('/usuarios')
      ? [{ id: 'u1', nombre: 'Lucía', roles: ['ESPECIALISTA'], permisos: ['LIQUIDACION_VER_PROPIA', 'VENTA_REGISTRAR'] }] : [])))
    renderApp('/web/ajustes', ADMIN)
    const fila = (await screen.findByRole('cell', { name: 'Lucía' })).closest('tr')!
    expect(within(fila).getByText('Especialista')).toBeInTheDocument()
    expect(within(fila).getAllByText('Sí')).toHaveLength(2)
    expect(within(fila).getAllByText('No')).toHaveLength(3)
    expect(screen.queryByText('Marisol')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Invitar usuaria' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Exportar a Excel' })).not.toBeInTheDocument()
  })
})
