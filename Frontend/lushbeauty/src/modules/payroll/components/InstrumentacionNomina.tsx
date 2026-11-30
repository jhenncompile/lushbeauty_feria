import { useState } from 'react'
import { Button, Panel } from '../../../shared/ui'
import { descargar } from '../api/nomina'
import type { Detalle } from '../api/nomina'

const fechaPiloto = new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/La_Paz', dateStyle: 'short' })

function csv(filename: string, rows: string[][]) {
  const text = rows.map((row) => row.map((value) => '"' + value.replaceAll('"', '""') + '"').join(';')).join('\r\n')
  descargar(new Blob(['\ufeff', text], { type: 'text/csv;charset=utf-8' }), filename)
}

export function InstrumentacionNomina({ seleccion }: { seleccion: Detalle | null }) {
  const [inicio, setInicio] = useState<{ date: Date; mark: number }>()
  const [cierre, setCierre] = useState<{ date: Date; segundos: number }>()
  const running = Boolean(inicio && !cierre)
  return (
    <Panel>
      <h2 className="t-headline">Medición del piloto</h2>
      <div className="row">
        <Button variant="secondary" disabled={running} onClick={() => {
          setInicio({ date: new Date(), mark: performance.now() })
          setCierre(undefined)
        }}>Iniciar cronómetro</Button>
        <Button variant="secondary" disabled={!running} onClick={() => {
          if (inicio) setCierre({ date: new Date(), segundos: Math.floor((performance.now() - inicio.mark) / 1000) })
        }}>Detener cronómetro</Button>
      </div>
      {running && <p role="status">Cronometraje en curso.</p>}
      {inicio && cierre && (
        <>
          <p role="status">Duración {cierre.segundos} s</p>
          <Button variant="link" onClick={() => csv('ficha-c1-liquidacion.csv', [
            ['Fecha', 'Actividad', 'Inicio', 'Fin', 'Duración (s)', 'Errores o reprocesos', 'Observaciones'],
            [fechaPiloto.format(inicio.date), 'Liquidación', inicio.date.toISOString(),
              cierre.date.toISOString(), String(cierre.segundos), '', ''],
          ])}>Descargar C.1</Button>
        </>
      )}
      <Button variant="link" disabled={!seleccion?.lineas.length} onClick={() => {
        if (!seleccion) return
        csv('ficha-c2-liquidacion.csv', [
          ['Registro', 'Comisión del sistema (Bs)', 'Comisión de referencia (Bs)', 'Diferencia (Bs)', 'Coincide (sí/no)'],
          ...seleccion.lineas.map((line) => [line.linea_id, line.comision?.replace('.', ',') ?? '', '', '', '']),
        ])
      }}>Descargar C.2</Button>
    </Panel>
  )
}
