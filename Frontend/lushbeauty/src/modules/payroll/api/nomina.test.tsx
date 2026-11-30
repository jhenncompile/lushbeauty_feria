import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { renderApp } from '../../../test/renderApp'
import type { Detalle } from './nomina'

const base: Detalle = {
  id: 'liquidacion', especialista_id: 'propia', estado: 'BORRADOR',
  periodo_inicio: '2026-11-23', periodo_fin: '2026-11-29', sueldo_fijo: '0.00', total_comision: '42.00',
  total_propina: '5.00', total_movimientos: '0.00', neto: '47.00', excedente: '0.00',
  lineas: [{ linea_id: 'linea', servicio_id: 's', dia: '2026-11-25', importe_cobrado: '112.00', comision: '42.00', propina: '5.00' }],
  movimientos: [], lineas_sin_comision: 0,
}

afterEach(() => vi.unstubAllGlobals())

it('genera, registra una deducción, actualiza el borrador y aprueba con el API', async () => {
  const user = userEvent.setup()
  let row = base
  const fetch = vi.fn(async (url: string, init?: RequestInit) => {
    if (url.endsWith('/especialistas/')) return Response.json([{ id: 'propia', nombre: 'Especialista demo', activo: true }])
    if (url.endsWith('/servicios/')) return Response.json([{ id: 's', nombre: 'Manicura demo' }])
    if (url.endsWith('/generar/')) return Response.json(row, { status: 201 })
    if (url.endsWith('/deducciones/')) {
      const movement = { ...JSON.parse(String(init?.body)), id: 'd' }
      row = { ...base, neto: '44.50', total_movimientos: '-2.50', movimientos: [movement] }
      return Response.json(movement, { status: 201 })
    }
    if (url.endsWith('/aprobar/')) {
      row = { ...row, estado: 'APROBADA' }
      return Response.json(row)
    }
    return Response.json(url.endsWith('/liquidacion/') ? row : [])
  })
  vi.stubGlobal('fetch', fetch)
  renderApp('/web/nomina', { userName: 'Admin', role: 'administradora', token: 'tok' })
  const form = await screen.findByRole('form', { name: 'Generar liquidación' })
  await user.selectOptions(within(form).getByLabelText('Especialista'), 'propia')
  await user.type(within(form).getByLabelText('Fecha de la semana'), '2026-11-25')
  await user.click(within(form).getByRole('button', { name: 'Generar borrador' }))
  expect(await screen.findByText(/Manicura demo/)).toBeInTheDocument()
  const deduction = screen.getByRole('form', { name: 'Registrar deducción' })
  await user.type(within(deduction).getByLabelText('Importe (Bs)'), '2,50')
  await user.type(within(deduction).getByLabelText('Motivo'), 'Material de prueba')
  await user.click(within(deduction).getByRole('button', { name: 'Registrar deducción' }))
  expect(await screen.findByText('Material de prueba')).toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: 'Aprobar liquidación' }))
  await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Confirmar aprobación' }))
  expect(await screen.findByRole('button', { name: 'Descargar PDF' })).toBeInTheDocument()
  const call = fetch.mock.calls.find(([url]) => url.endsWith('/deducciones/'))
  expect(JSON.parse(String(call?.[1]?.body))).toMatchObject({ monto: '-2.50', especialista_id: 'propia' })
  expect(call?.[1]?.headers).toMatchObject({ Authorization: 'Bearer tok' })
})

it('lee el historial y el detalle desde el API de la especialista autenticada', async () => {
  const own = { ...base, estado: 'APROBADA' }
  const fetch = vi.fn(async (url: string) => {
    if (url.endsWith('/mis-liquidaciones/')) return Response.json([own])
    if (url.endsWith('/mis-liquidaciones/liquidacion/')) return Response.json(own)
    return Response.json([])
  })
  vi.stubGlobal('fetch', fetch)
  renderApp('/mi-liquidacion', { userName: 'Nombre distinto', role: 'especialista', token: 'tok' })
  expect(await screen.findByRole('button', { name: 'Descargar PDF' })).toBeInTheDocument()
  expect(screen.getAllByText('Bs 47,00').length).toBeGreaterThan(0)
  const paths = fetch.mock.calls.map(([url]) => url).filter((url) => url.includes('/nomina/'))
  expect(paths).toEqual(['/api/v1/nomina/mis-liquidaciones/', '/api/v1/nomina/mis-liquidaciones/liquidacion/'])
})
