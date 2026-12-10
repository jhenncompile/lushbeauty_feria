import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { renderApp } from '../../../test/renderApp'
import type { Decision, Escenario, Matriz, Recomendacion } from './decisiones'

const ADMIN = { userName: 'Admin', role: 'administradora' as const, token: 'tok' }
const json = (body: unknown, status = 200) => Promise.resolve(new Response(JSON.stringify(body), { status }))

function escenario(id: string, nombre: string, total: string | null, minimo: number | null): Escenario {
  return {
    id, nombre, precio_lista: '120.00', tasa_descuento: '0.0000', tasa_comision: '0.3500',
    base_comision: 'PRECIO_LISTA', costo_materiales: total ? '20.00' : null, cantidad_supuesta: 100,
    puntaje_contribucion: '4.00', puntaje_liquidez: '5.00', puntaje_riesgo: '5.00', puntaje_facilidad: '5.00',
    resultados: {
      precio_cobrado: '120.00', comision: '42.00', materiales: total ? '20.00' : null,
      contribucion_unitaria: total ? '58.00' : null, contribucion_total: total,
      evidencia: total ? 'COMPLETA' : 'INSUFICIENTE',
    },
    volumen_minimo: { cantidad_minima: minimo, advertencia: 'No considera la capacidad.' },
  }
}

const DECISION: Decision = {
  id: 'd1', servicio_id: 's1', tipo: 'DESCUENTO', titulo: '¿Conviene la promoción?', estado: 'EN_ANALISIS',
  supuestos: 'Cantidades supuestas.',
  pesos: { contribucion: '0.4000', liquidez: '0.2500', riesgo: '0.2000', facilidad: '0.1500' },
  escenarios: [escenario('a', 'A', '5800.00', 100), escenario('b', 'B', '5720.00', 112), escenario('c', 'C', null, null)],
}

const MATRIZ: Matriz = {
  pesos: DECISION.pesos,
  ranking: [{ id: 'a', nombre: 'A', puntaje: '4.60', posicion: 1 }, { id: 'b', nombre: 'B', puntaje: '3.60', posicion: 2 }],
  preferidas: ['A'],
  excluidas: [{ id: 'c', nombre: 'C', causa: 'El descuento supera el máximo del salón (50 %).' }],
  sensibilidad_pesos: {
    tramos: [{ desde: '0.00', hasta: '0.69', preferidas: ['A'], explicacion: 'La preferida no cambia: A.' }],
  },
}

const RECOMENDACION: Recomendacion = {
  estado_evidencia: 'COMPLETA', faltantes: [],
  alternativa_sugerida: { nombres: ['A'], texto: 'Con los pesos y supuestos indicados, se sugiere considerar A.', aviso: 'La decisión final es de la administradora.' },
  procedencia: { catalogo: { servicio: 'Manicura', precio_lista_vigente: '120.00' }, escenarios: { detalle: 'Ingresados para la simulación.' } },
  operaciones: ['U = R − c·B − M'],
  supuestos_y_limites: { supuestos: 'Cantidades supuestas.', limites: ['La contribución no es utilidad neta del negocio.'] },
}

function servidor(extra?: (url: string, init?: RequestInit) => Promise<Response> | undefined) {
  let recomendacion: Recomendacion | null = null
  const fetch = vi.fn((url: string, init?: RequestInit) => {
    const propia = extra?.(url, init)
    if (propia) return propia
    if (url.endsWith('/recomendacion/')) {
      if (init?.method === 'POST') recomendacion = RECOMENDACION
      return recomendacion ? json(recomendacion) : json({ detail: 'No hay una recomendación vigente.' }, 404)
    }
    if (url.includes('/matriz/')) return json(MATRIZ)
    if (url.endsWith('/decisiones/bitacora/')) return json({ nota: 'La diferencia no demuestra causa.', decisiones: [] })
    if (url.endsWith('/decisiones/')) return json([{ id: 'd1', titulo: DECISION.titulo, estado: 'EN_ANALISIS' }])
    if (url.includes('/decisiones/d1/')) return json(DECISION)
    return json([])
  })
  vi.stubGlobal('fetch', fetch)
  return fetch
}

const abrir = async (user: ReturnType<typeof userEvent.setup>) =>
  user.click(await screen.findByRole('button', { name: DECISION.titulo }))

afterEach(() => vi.unstubAllGlobals())

it('compara los escenarios del servidor y no inventa la contribución que falta', async () => {
  const user = userEvent.setup()
  const fetch = servidor()
  renderApp('/web/decisiones', ADMIN)
  await abrir(user)
  const tabla = await screen.findByRole('table', { name: 'Resultado por escenario' })
  expect(within(tabla).getByText('Bs 5.800,00')).toBeInTheDocument()
  expect(within(tabla).getByText('112')).toBeInTheDocument()
  expect(within(tabla).getAllByText('Evidencia insuficiente').length).toBeGreaterThan(0)
  expect(screen.getByText(/Simulación: no modifica ventas/)).toBeInTheDocument()
  expect(screen.getByText(/El descuento supera el máximo/)).toBeInTheDocument()
  await waitFor(() => expect(fetch.mock.calls.some(([url]) => url.endsWith('/decisiones/d1/?referencia=a'))).toBe(true))
  expect(fetch.mock.calls.every(([, init]) => (init?.headers as Record<string, string>).Authorization === 'Bearer tok')).toBe(true)
})

it('muestra la sensibilidad en un gráfico y las justificaciones junto al puntaje', async () => {
  const user = userEvent.setup()
  const conTexto = { ...DECISION, escenarios: [{ ...DECISION.escenarios[0], justificaciones: { liquidez: 'La mayoría paga por QR.' } }, ...DECISION.escenarios.slice(1)] }
  const fetch = servidor((url, init) => (url.includes('/decisiones/d1/') && !url.includes('/matriz/') && !url.endsWith('/recomendacion/') && !init?.method
    ? json(conTexto) : undefined))
  renderApp('/web/decisiones', ADMIN)
  await abrir(user)
  await user.click(await screen.findByRole('button', { name: 'Matriz' }))
  const matriz = await screen.findByRole('table', { name: 'Matriz multicriterio' })
  expect(within(matriz).getByText('La mayoría paga por QR.')).toBeInTheDocument()
  expect(screen.getByRole('img', { name: 'A es preferida con peso de contribución de 0 % a 69 %' })).toBeInTheDocument()
  expect(fetch).toHaveBeenCalled()
})

it('envía la justificación escrita al editar un escenario', async () => {
  const user = userEvent.setup()
  const fetch = servidor((_url, init) => (init?.method === 'PUT' ? json(DECISION) : undefined))
  renderApp('/web/decisiones', ADMIN)
  await abrir(user)
  await user.click(await screen.findByRole('button', { name: 'Editar A' }))
  await user.type(screen.getByLabelText('Justificación de riesgo (opcional)'), 'Ya se probó en marzo.')
  await user.click(screen.getByRole('button', { name: 'Guardar escenario' }))
  await waitFor(() => expect(fetch.mock.calls.some(([, init]) => init?.method === 'PUT')).toBe(true))
  const envio = fetch.mock.calls.find(([, init]) => init?.method === 'PUT')
  expect(JSON.parse(String(envio?.[1]?.body)).justificaciones).toEqual({ riesgo: 'Ya se probó en marzo.' })
})

it('genera la recomendación y aprueba solo tras confirmar', async () => {
  const user = userEvent.setup()
  const fetch = servidor((url) => (url.endsWith('/aprobar/') ? json({}) : undefined))
  renderApp('/web/decisiones', ADMIN)
  await abrir(user)
  await user.click(await screen.findByRole('button', { name: 'Recomendación' }))
  await user.click(await screen.findByRole('button', { name: 'Generar recomendación' }))
  expect(await screen.findByText(RECOMENDACION.alternativa_sugerida.texto)).toBeInTheDocument()
  const elegir = screen.getByLabelText('Escenario que aprueba')
  expect(within(elegir).queryByRole('option', { name: 'C' })).not.toBeInTheDocument()
  await user.selectOptions(elegir, 'a')
  await user.type(screen.getByLabelText('Motivo de la decisión'), 'Menor riesgo.')
  await user.type(screen.getByLabelText('Fecha de revisión'), '2099-01-15')
  await user.click(screen.getByRole('button', { name: 'Aprobar decisión' }))
  expect(fetch.mock.calls.some(([url]) => url.endsWith('/aprobar/'))).toBe(false)
  await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Confirmar aprobación' }))
  await waitFor(() => expect(fetch.mock.calls.some(([url]) => url.endsWith('/aprobar/'))).toBe(true))
  const envio = fetch.mock.calls.find(([url]) => url.endsWith('/aprobar/'))
  expect(JSON.parse(String(envio?.[1]?.body))).toEqual({ escenario_id: 'a', motivo: 'Menor riesgo.', fecha_revision: '2099-01-15' })
})

it('solo normaliza los pesos si la administradora lo confirma', async () => {
  const user = userEvent.setup()
  const propuesta = { contribucion: '0.5556', liquidez: '0.1852', riesgo: '0.1481', facilidad: '0.1111' }
  const fetch = servidor((url, init) => {
    if (!url.endsWith('/pesos/')) return undefined
    return JSON.parse(String(init?.body)).normalizar
      ? json(MATRIZ)
      : json({ detail: 'Los pesos deben sumar 100 %.', codigo: 'pesos_no_suman', pesos_normalizados: propuesta }, 422)
  })
  renderApp('/web/decisiones', ADMIN)
  await abrir(user)
  await user.click(await screen.findByRole('button', { name: 'Matriz' }))
  const campo = await screen.findByLabelText('Peso de contribución (%)')
  await user.clear(campo)
  await user.type(campo, '75')
  await user.click(screen.getByRole('button', { name: 'Guardar pesos' }))
  expect(await screen.findByText(/55,56 %/)).toBeInTheDocument()
  expect(fetch.mock.calls.filter(([url]) => url.endsWith('/pesos/'))).toHaveLength(1)
  await user.click(screen.getByRole('button', { name: 'Usar pesos normalizados' }))
  await waitFor(() => expect(fetch.mock.calls.filter(([url]) => url.endsWith('/pesos/'))).toHaveLength(2))
  const envio = fetch.mock.calls.filter(([url]) => url.endsWith('/pesos/'))[1]
  expect(JSON.parse(String(envio[1]?.body))).toEqual({ contribucion: '0.7500', liquidez: '0.2500', riesgo: '0.2000', facilidad: '0.1500', normalizar: true })
})

it('sin conexión no permite escribir', async () => {
  servidor()
  renderApp('/web/decisiones', ADMIN, { online: false })
  expect(await screen.findByText(/Conéctese a internet/)).toBeInTheDocument()
  expect(await screen.findByRole('button', { name: DECISION.titulo })).toBeDisabled()
})

it('dice qué dato falta cuando la evidencia es insuficiente', async () => {
  const user = userEvent.setup()
  servidor((url) => (url.endsWith('/recomendacion/')
    ? json({ ...RECOMENDACION, estado_evidencia: 'INSUFICIENTE', faltantes: [{ escenario: 'C', dato: 'costo_materiales' }] })
    : undefined))
  renderApp('/web/decisiones', ADMIN)
  await abrir(user)
  expect(await screen.findByText('Falta en C: costo materiales.')).toBeInTheDocument()
})
