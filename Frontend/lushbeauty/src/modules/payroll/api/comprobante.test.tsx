import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { renderApp } from '../../../test/renderApp'

const json = (body: unknown, status = 200) => Promise.resolve(new Response(JSON.stringify(body), { status }))

afterEach(() => vi.unstubAllGlobals())

it('pide ingresar, vuelve al enlace y descarga el comprobante', async () => {
  const user = userEvent.setup()
  const fetch = vi.fn((url: string) => {
    if (url === '/api/auth/login') return json({ token: 'tok', usuario: { nombre: 'Paty', roles: ['ESPECIALISTA'] } })
    return Promise.resolve(new Response('%PDF-1.4'))
  })
  vi.stubGlobal('fetch', fetch)
  vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: vi.fn(() => 'blob:x'), revokeObjectURL: vi.fn() }))
  renderApp('/comprobante/abc:def', null)
  await user.type(screen.getByLabelText('Usuario'), 'esp@a.test')
  await user.type(screen.getByLabelText('Contraseña o PIN'), 'clave-de-prueba')
  await user.click(screen.getByRole('button', { name: 'Ingresar' }))
  await user.click(await screen.findByRole('button', { name: 'Descargar comprobante (PDF)' }))
  expect(await screen.findByText('Comprobante descargado.')).toBeInTheDocument()
  expect(fetch.mock.calls.some(([url]) => url === '/api/v1/nomina/mis-liquidaciones/enlace/abc%3Adef/pdf/')).toBe(true)
})

it('explica un enlace vencido o ajeno sin dar detalles de nadie', async () => {
  const user = userEvent.setup()
  vi.stubGlobal('fetch', vi.fn(() => json({ detail: 'No tienes permiso para esta operación.' }, 403)))
  renderApp('/comprobante/abc', { userName: 'Paty', role: 'especialista', token: 'tok' })
  await user.click(screen.getByRole('button', { name: 'Descargar comprobante (PDF)' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('El enlace venció o no corresponde a su cuenta')
})
