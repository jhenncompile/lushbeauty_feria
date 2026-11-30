import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { renderApp } from '../../test/renderApp'

const prior = {
  id: 'anterior', especialista_id: null, porcentaje: '0.3500', base: 'PRECIO_LISTA',
  vigente_desde: '2020-01-01', vigente_hasta: null, motivo: 'Política inicial',
}

function api(reject = false) {
  let rules: unknown[] = [prior]
  const post = vi.fn((body) => {
    if (reject) return Response.json({ detail: 'Ya existe una versión que empieza en esa fecha o después.' }, { status: 422 })
    const created = { id: 'nueva', ...body, vigente_hasta: null }
    rules = [{ ...prior, vigente_hasta: '2099-11-30' }, created]
    return Response.json(created, { status: 201 })
  })
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    if (url.endsWith('/comisiones/reglas/')) {
      return init?.method === 'POST' ? post(JSON.parse(String(init.body))) : Response.json(rules)
    }
    if (url.endsWith('/especialistas/')) {
      return Response.json([{ id: 'propia', nombre: 'Especialista demo', activo: true }])
    }
    return Response.json([])
  }))
  return post
}

async function fillRule({ specialist = false } = {}) {
  const user = userEvent.setup()
  const form = await screen.findByRole('form', { name: 'Nueva versión' })
  if (specialist) await user.selectOptions(within(form).getByLabelText('Ámbito'), 'propia')
  await user.type(within(form).getByLabelText('Comisión (%)'), '37,25')
  await user.selectOptions(within(form).getByLabelText('Base de cálculo'), 'PRECIO_COBRADO')
  await user.type(within(form).getByLabelText('Vigente desde'), '2099-12-01')
  await user.type(within(form).getByLabelText('Motivo del cambio'), 'Nueva política de prueba')
  await user.click(within(form).getByRole('button', { name: 'Publicar versión' }))
}

const ADMIN = { userName: 'Admin', role: 'administradora', token: 'tok' } as const

afterEach(() => vi.unstubAllGlobals())

it('publica una regla general y vuelve a leer el historial con la vigencia anterior cerrada', async () => {
  const post = api()
  renderApp('/web/catalogo', ADMIN)
  expect(await screen.findByText('Política inicial')).toBeInTheDocument()
  await fillRule()

  expect(await screen.findByText('Versión publicada.')).toBeInTheDocument()
  expect(post).toHaveBeenCalledExactlyOnceWith({
    especialista_id: null, porcentaje: '0.3725', base: 'PRECIO_COBRADO',
    vigente_desde: '2099-12-01', motivo: 'Nueva política de prueba',
  })
  expect(await screen.findByText('Nueva política de prueba')).toBeInTheDocument()
  expect(screen.getByRole('row', { name: /Política inicial/ })).toHaveTextContent('30/11/2099')
})

it('envía el ámbito por especialista y conserva el formulario si el API rechaza la versión', async () => {
  const post = api(true)
  renderApp('/web/catalogo', ADMIN)
  await fillRule({ specialist: true })

  expect(await screen.findByRole('alert')).toHaveTextContent('Ya existe una versión')
  expect(screen.getByLabelText('Motivo del cambio')).toHaveValue('Nueva política de prueba')
  expect(post).toHaveBeenCalledWith(expect.objectContaining({ especialista_id: 'propia' }))
})
