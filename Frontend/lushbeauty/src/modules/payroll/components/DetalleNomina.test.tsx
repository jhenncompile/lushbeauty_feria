import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { Detalle } from '../api/nomina'
import { DetalleNomina } from './DetalleNomina'

const linea = (linea_id: string, dia: string) => ({
  linea_id, dia, servicio_id: linea_id, importe_cobrado: '100.00', comision: '35.00', propina: '0.00',
})

const detalle: Detalle = {
  id: 'l1', especialista_id: 'e1', estado: 'BORRADOR', periodo_inicio: '2026-12-07', periodo_fin: '2026-12-13',
  sueldo_fijo: '1500.00', total_comision: '70.00', total_propina: '0.00', total_movimientos: '0.00',
  neto: '1570.00', excedente: '0.00', movimientos: [], lineas_sin_comision: 0,
  lineas: [linea('tardia', '2026-12-05'), linea('actual', '2026-12-08')],
}
const nombres = new Map([['tardia', 'Pedicura'], ['actual', 'Corte']])
const titulos = () => screen.getAllByRole('heading').map((h) => h.textContent)

describe('DetalleNomina', () => {
  it('separa los servicios de semanas anteriores de los del período', () => {
    render(<DetalleNomina item={detalle} nombres={nombres} />)
    expect(titulos()).toEqual(['Servicios de semanas anteriores', 'Servicios', 'Movimientos'])
    const texto = document.body.textContent ?? ''
    expect(texto.indexOf('Pedicura')).toBeLessThan(texto.indexOf('Corte'))
    expect(screen.queryByText('Sin servicios en el período.')).toBeNull()
  })

  it('no muestra el apartado si no hay atrasados', () => {
    render(<DetalleNomina item={{ ...detalle, lineas: [linea('actual', '2026-12-08')] }} nombres={nombres} />)
    expect(titulos()).toEqual(['Servicios', 'Movimientos'])
  })

  it('dice que el período no tiene servicios aunque haya atrasados', () => {
    render(<DetalleNomina item={{ ...detalle, lineas: [linea('tardia', '2026-12-05')] }} nombres={nombres} />)
    expect(screen.getByText('Sin servicios en el período.')).toBeTruthy()
  })
})
