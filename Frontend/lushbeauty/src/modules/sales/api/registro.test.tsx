import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { renderApp } from '../../../test/renderApp'

const services = [
  { id: 'manicura', nombre: 'Manicura', activo: true, precio_lista: '120.00' },
  { id: 'pedicura', nombre: 'Pedicura', activo: true, precio_lista: '50.00' },
]
const specialist = { id: 'paty', nombre: 'Patricia', activo: true }
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

function api({ loseResponse = false } = {}) {
  const post = vi.fn((body: { uuid_cliente: string; lineas: Array<{ servicio_id: string }>; pagos: unknown[] }) => {
    if (loseResponse && post.mock.calls.length === 1) throw new TypeError('network')
    return json({
      id: 'venta', estado: 'CONFIRMADA', fecha_servicio: '2026-11-30T14:00:00Z',
      lineas: body.lineas.map((line, i) => ({
        ...line, cantidad: 1, especialista_id: specialist.id,
        precio_lista: i === 0 ? '120.00' : '50.00',
        descuento: i === 0 && !loseResponse ? '8.00' : '0.00',
        motivo_descuento: i === 0 && !loseResponse ? 'Promoción' : null,
        importe_cobrado: i === 0 ? (loseResponse ? '120.00' : '112.00') : '50.00',
        comision: i === 0 ? '33.60' : '15.00',
      })),
      pagos: body.pagos,
    }, loseResponse ? 200 : 201)
  })
  const fetch = vi.fn(async (url: string, init?: RequestInit) => {
    if (url.endsWith('/ventas/') && init?.method === 'POST') return post(JSON.parse(String(init.body)))
    if (url.endsWith('/ventas/')) return json([])
    if (url.endsWith('/servicios/')) return json(services)
    if (url.endsWith('/especialistas/?propia=true')) return json([specialist])
    if (url.endsWith('/especialistas/')) return json([specialist, { id: 'otra', nombre: 'Otra especialista', activo: true }])
    if (url.endsWith('/clientes/')) return json([{ id: 'clienta', nombre: 'Clienta demo' }])
    throw new Error(url)
  })
  vi.stubGlobal('fetch', fetch)
  return { post, fetch }
}

afterEach(() => vi.unstubAllGlobals())

it('registra dos servicios con descuento, clienta y pagos divididos desde Ventas vacía', async () => {
  const { post } = api()
  const user = userEvent.setup()
  renderApp('/web/ventas', { userName: 'Admin', role: 'administradora', token: 'tok' })
  await user.click(await screen.findByRole('link', { name: 'Registrar servicio' }))
  const first = await screen.findByRole('group', { name: 'Servicio 1' })
  await user.selectOptions(screen.getByLabelText('Clienta (opcional)'), 'clienta')
  await user.type(within(first).getByLabelText('Descuento (Bs)'), '8')
  await user.type(within(first).getByLabelText('Motivo del descuento'), 'Promoción')
  await user.click(within(first).getByText('Propina', { exact: true }))
  await user.type(within(first).getByLabelText('Propina (Bs)'), '5')
  await user.selectOptions(within(first).getByLabelText('Método de la propina'), 'EFECTIVO')
  await user.click(screen.getByRole('button', { name: 'Agregar servicio' }))
  const second = screen.getByRole('group', { name: 'Servicio 2' })
  await user.selectOptions(within(second).getByLabelText('Servicio'), 'pedicura')
  await user.selectOptions(screen.getByLabelText('Método de pago 1'), 'EFECTIVO')
  await user.click(screen.getByRole('button', { name: 'Dividir pago' }))
  await user.type(screen.getByLabelText('Importe del pago 1 (Bs)'), '62')
  await user.selectOptions(screen.getByLabelText('Método de pago 2'), 'QR')
  await user.type(screen.getByLabelText('Importe del pago 2 (Bs)'), '99')
  const save = screen.getByRole('button', { name: 'Guardar venta' })
  expect(save).toBeDisabled()
  await user.clear(screen.getByLabelText('Importe del pago 2 (Bs)'))
  await user.type(screen.getByLabelText('Importe del pago 2 (Bs)'), '100')
  await user.click(save)

  expect(await screen.findByText('Venta confirmada')).toBeInTheDocument()
  expect(screen.getByText('Bs 33,60')).toBeInTheDocument()
  expect(screen.getByText(/Propina Bs 5,00/)).toBeInTheDocument()
  expect(post).toHaveBeenCalledExactlyOnceWith(expect.objectContaining({
    uuid_cliente: expect.any(String),
    cliente_id: 'clienta',
    lineas: [
      { servicio_id: 'manicura', especialista_id: 'paty', cantidad: 1, descuento: '8.00', motivo_descuento: 'Promoción',
        propina: '5.00', metodo_propina: 'EFECTIVO' },
      { servicio_id: 'pedicura', especialista_id: 'paty', cantidad: 1, descuento: '0.00', motivo_descuento: null },
    ],
    pagos: [{ metodo: 'EFECTIVO', monto: '62.00' }, { metodo: 'QR', monto: '100.00' }],
  }))
})

it('registra para la especialista propia y reintenta el mismo cuerpo después de perder la respuesta', async () => {
  const { post, fetch } = api({ loseResponse: true })
  const user = userEvent.setup()
  renderApp('/registrar', { userName: 'Patricia', role: 'especialista', token: 'tok' })
  await user.click(await screen.findByRole('button', { name: 'QR' }))
  await user.click(screen.getByRole('button', { name: 'Guardar servicio' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Reintente')
  expect(screen.queryByText('Venta confirmada')).not.toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: 'Reintentar envío' }))
  expect(await screen.findByText('Venta confirmada')).toBeInTheDocument()
  expect(fetch.mock.calls.some(([url]) => url.endsWith('/especialistas/?propia=true'))).toBe(true)
  expect(post.mock.calls[0][0]).toEqual(post.mock.calls[1][0])
  expect(post.mock.calls[1][0].lineas[0]).toMatchObject({ especialista_id: 'paty' })
})
