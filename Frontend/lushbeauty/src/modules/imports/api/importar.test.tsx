import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { renderApp } from '../../../test/renderApp'
import type { Fila, Revision } from './importar'

const ADMIN = { userName: 'Admin', role: 'administradora' as const, token: 'tok' }
const json = (body: unknown, status = 200) => Promise.resolve(new Response(JSON.stringify(body), { status }))

const fila = (id: string, extra: Partial<Fila> = {}): Fila => ({
  id, hoja: 'Enero', numero_fila: Number(id), datos_originales: { B: 'PEDI', C: 'Martita' }, texto_servicio: 'PEDI',
  estado: 'PENDIENTE', observacion: null, servicio_id: null, venta_id: null,
  sugerencia: { servicio_id: 's1', nombre: 'Pedicura', origen: 'APROXIMADA' }, precio_distinto: null, monto: '100.00', division: null, division_sugerida: null, ...extra,
})

const revision = (filas: Fila[]): Revision => ({
  id: 'i1', estado: 'EN_REVISION', nombre_archivo: 'ventas.xlsx',
  mapeo: { Enero: { servicio: 'B', especialista: 'C' } },
  resumen: {
    total: filas.length, PENDIENTE: filas.filter((f) => f.estado === 'PENDIENTE').length,
    ACEPTADA: filas.filter((f) => f.estado === 'ACEPTADA').length, RECHAZADA: 0,
  },
  filas,
})

function servidor(inicial: Revision, extra?: (url: string, init?: RequestInit) => Promise<Response> | undefined) {
  const fetch = vi.fn((url: string, init?: RequestInit) => {
    const propia = extra?.(url, init)
    if (propia) return propia
    if (url.endsWith('/servicios/')) return json([{ id: 's1', nombre: 'Pedicura', activo: true }])
    if (url.endsWith('/especialistas/')) return json([{ id: 'e1', nombre: 'Marta', activo: true }])
    if (url.endsWith('/importaciones/')) {
      return init?.method === 'POST'
        ? json({ hojas: [{ nombre: 'Enero', fila_encabezado: 1, columnas: [
          { columna: 'B', encabezado: 'Servicio', campo_sugerido: 'servicio' },
          { columna: 'C', encabezado: 'Quién', campo_sugerido: null },
        ] }] })
        : json([{ id: 'i1', nombre_archivo: 'ventas.xlsx', estado: 'EN_REVISION', cargada_en: '2026-12-05T10:00:00Z' }])
    }
    if (url.endsWith('/revision/')) return json(inicial, 201)
    if (url.endsWith('/importaciones/i1/') || url.endsWith('/filas/')) return json(inicial)
    return json({})
  })
  vi.stubGlobal('fetch', fetch)
  return fetch
}

const llamada = (fetch: ReturnType<typeof servidor>, fin: string) =>
  fetch.mock.calls.find(([url, init]) => url.endsWith(fin) && init?.method === 'POST')

afterEach(() => vi.unstubAllGlobals())

it('carga la planilla con el mapeo que confirma la administradora', async () => {
  const user = userEvent.setup()
  const fetch = servidor(revision([fila('2')]))
  renderApp('/web/importar', ADMIN)
  await user.upload(await screen.findByLabelText('Planilla (.xlsx)'), new File(['x'], 'ventas.xlsx'))
  await user.selectOptions(await screen.findByLabelText('Campo para Quién'), 'especialista')
  await user.click(screen.getByRole('button', { name: 'Revisar filas' }))
  expect(await screen.findByText('Posible: Pedicura')).toBeInTheDocument()
  const envio = llamada(fetch, '/revision/')?.[1]?.body as FormData
  expect(JSON.parse(String(envio.get('mapeo')))).toEqual([
    { hoja: 'Enero', fila_encabezado: 1, columnas: { servicio: 'B', especialista: 'C' } },
  ])
  expect(llamada(fetch, '/revision/')?.[1]?.headers).toEqual({ Authorization: 'Bearer tok' })
})

it('acepta las sugerencias solo cuando se pide y rechaza con motivo', async () => {
  const user = userEvent.setup()
  const fetch = servidor(revision([fila('2'), fila('3', { sugerencia: null, texto_servicio: 'tinte' })]))
  renderApp('/web/importar', ADMIN)
  await user.click(await screen.findByRole('button', { name: 'Retomar ventas.xlsx' }))
  expect(llamada(fetch, '/filas/')).toBeUndefined()
  await user.click(await screen.findByRole('button', { name: 'Aceptar 1 sugerida' }))
  await waitFor(() => expect(llamada(fetch, '/filas/')).toBeDefined())
  expect(JSON.parse(String(llamada(fetch, '/filas/')?.[1]?.body))).toEqual({ filas: ['2'], estado: 'ACEPTADA', servicio_id: 's1' })
  fetch.mockClear()
  await user.type(screen.getByLabelText('Motivo de rechazo de la fila 3'), 'No es un servicio')
  await user.click(screen.getByRole('button', { name: 'Rechazar fila 3' }))
  await waitFor(() => expect(llamada(fetch, '/filas/')).toBeDefined())
  expect(JSON.parse(String(llamada(fetch, '/filas/')?.[1]?.body))).toEqual({ filas: ['3'], estado: 'RECHAZADA', motivo: 'No es un servicio' })
})

it('confirma tras avisar, con el método y la especialista elegidos', async () => {
  const user = userEvent.setup()
  const aceptada = revision([fila('2', { estado: 'ACEPTADA', servicio_id: 's1', sugerencia: null })])
  const fetch = servidor(aceptada, (url) => (url.endsWith('/confirmar/')
    ? json({ ...aceptada, estado: 'CONFIRMADA', ventas_creadas: 1 }) : undefined))
  renderApp('/web/importar', ADMIN)
  await user.click(await screen.findByRole('button', { name: 'Retomar ventas.xlsx' }))
  await user.selectOptions(await screen.findByLabelText('Método para las filas sin método de pago'), 'QR')
  await user.selectOptions(screen.getByLabelText('Especialista para «Martita»'), 'e1')
  await user.click(screen.getByRole('button', { name: 'Confirmar importación' }))
  expect(llamada(fetch, '/confirmar/')).toBeUndefined()
  await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Crear ventas' }))
  expect(await screen.findByText('Se crearon 1 ventas.')).toBeInTheDocument()
  expect(JSON.parse(String(llamada(fetch, '/confirmar/')?.[1]?.body))).toEqual({ metodo_pago: 'QR', especialistas: { Martita: 'e1' } })
})

it('ofrece especialista para las filas que no la indican y la envía', async () => {
  const user = userEvent.setup()
  const aceptada = revision([fila('2', { estado: 'ACEPTADA', servicio_id: 's1', sugerencia: null, datos_originales: { B: 'PEDI' } })])
  const fetch = servidor(aceptada, (url) => (url.endsWith('/confirmar/')
    ? json({ ...aceptada, estado: 'CONFIRMADA', ventas_creadas: 1 }) : undefined))
  renderApp('/web/importar', ADMIN)
  await user.click(await screen.findByRole('button', { name: 'Retomar ventas.xlsx' }))
  await user.selectOptions(await screen.findByLabelText('Especialista para las filas que no la indican'), 'e1')
  await user.click(screen.getByRole('button', { name: 'Confirmar importación' }))
  await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Crear ventas' }))
  await waitFor(() => expect(llamada(fetch, '/confirmar/')).toBeDefined())
  expect(JSON.parse(String(llamada(fetch, '/confirmar/')?.[1]?.body))).toEqual({ especialista_sin_nombre: 'e1' })
})

it('usa el precio de la planilla solo en las filas marcadas', async () => {
  const user = userEvent.setup()
  const aceptada = revision([fila('2', {
    estado: 'ACEPTADA', servicio_id: 's1', sugerencia: null, precio_distinto: { planilla: '95.00', catalogo: '100.00' },
  })])
  const fetch = servidor(aceptada, (url) => (url.endsWith('/confirmar/')
    ? json({ ...aceptada, ventas_creadas: 1 }) : undefined))
  renderApp('/web/importar', ADMIN)
  await user.click(await screen.findByRole('button', { name: 'Retomar ventas.xlsx' }))
  const marca = await screen.findByRole('checkbox', { name: /Usar el precio de la planilla en la fila 2/ })
  expect(marca).not.toBeChecked()
  expect(screen.getByText(/Planilla Bs 95,00 · catálogo Bs 100,00/)).toBeInTheDocument()
  await user.click(marca)
  await user.click(screen.getByRole('button', { name: 'Confirmar importación' }))
  expect(within(screen.getByRole('dialog')).getByText(/1 con el precio de la planilla/)).toBeInTheDocument()
  await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Crear ventas' }))
  await waitFor(() => expect(llamada(fetch, '/confirmar/')).toBeDefined())
  expect(JSON.parse(String(llamada(fetch, '/confirmar/')?.[1]?.body))).toEqual({ precio_de_planilla: ['2'] })
})

it('divide un combo conocido: propone las partes y solo guarda si suman lo cobrado', async () => {
  const user = userEvent.setup()
  const conocida = revision([fila('2', {
    sugerencia: null, monto: '120.00',
    division_sugerida: [{ servicio_id: 's1', monto: '70.00', nombre: 'Pedicura' }, { servicio_id: 's1', monto: '40.00', nombre: 'Pedicura' }],
  })])
  const fetch = servidor(conocida, (url) => (url.endsWith('/division/') ? json(conocida) : undefined))
  renderApp('/web/importar', ADMIN)
  await user.click(await screen.findByRole('button', { name: 'Retomar ventas.xlsx' }))
  await user.click(await screen.findByRole('button', { name: 'Dividir fila 2' }))
  const dialogo = within(screen.getByRole('dialog'))
  const guardar = dialogo.getByRole('button', { name: 'Guardar división' })
  expect(dialogo.getByText('Suma Bs 110,00 de Bs 120,00 cobrados.')).toBeInTheDocument()
  expect(guardar).toBeDisabled()
  const segundo = dialogo.getByLabelText('Importe de la parte 2 (Bs)')
  await user.clear(segundo)
  await user.type(segundo, '50')
  await user.click(guardar)
  await waitFor(() => expect(llamada(fetch, '/filas/2/division/')).toBeDefined())
  expect(JSON.parse(String(llamada(fetch, '/filas/2/division/')?.[1]?.body))).toEqual({
    partes: [{ servicio_id: 's1', monto: '70.00' }, { servicio_id: 's1', monto: '50.00' }],
  })
})

it('sin conexión no deja cargar ni retomar', async () => {
  servidor(revision([fila('2')]))
  renderApp('/web/importar', ADMIN, { online: false })
  expect(await screen.findByRole('button', { name: 'Retomar ventas.xlsx' })).toBeDisabled()
  expect(screen.getByLabelText('Planilla (.xlsx)')).toBeDisabled()
})
