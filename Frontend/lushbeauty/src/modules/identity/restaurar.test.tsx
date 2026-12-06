import { render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { SessionProvider, useSession } from '.'

const GUARDADA = JSON.stringify({ token: 'tok', userName: 'Ana', role: 'administradora' })

function Quien() {
  const { session } = useSession()
  return <p>{session ? `${session.userName} ${session.token}` : 'sin sesión'}</p>
}
const montar = () => render(<SessionProvider><Quien /></SessionProvider>)
const responde = (status: number, body: unknown = {}) =>
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status })))

beforeEach(() => sessionStorage.clear())
afterEach(() => vi.unstubAllGlobals())

describe('restaurar la sesión al recargar', () => {
  it('con una sesión guardada y vigente, vuelve a entrar sin pedir la clave', async () => {
    sessionStorage.setItem('lushbeauty.sesion', GUARDADA)
    responde(200, { nombre: 'Ana Pérez', roles: ['ADMINISTRADORA'] })
    montar()
    expect(await screen.findByText('Ana Pérez tok')).toBeInTheDocument()
  })

  it('si el servidor ya no la acepta, la descarta', async () => {
    sessionStorage.setItem('lushbeauty.sesion', GUARDADA)
    responde(401)
    montar()
    expect(await screen.findByText('sin sesión')).toBeInTheDocument()
    expect(sessionStorage.getItem('lushbeauty.sesion')).toBeNull()
  })

  it('sin nada guardado no consulta al servidor', () => {
    responde(200)
    montar()
    expect(screen.getByText('sin sesión')).toBeInTheDocument()
    expect(fetch).not.toHaveBeenCalled()
  })
})
