import { useState } from 'react'
import { Navigate, useLocation, useParams } from 'react-router-dom'
import { useConnection } from '../../../shared/connection'
import { MobileScreen, ROUTES } from '../../../shared/layout'
import { Button } from '../../../shared/ui'
import { useSession } from '../../identity'
import { descargar, NominaError, pdfPorEnlace } from '../api/nomina'

/** Destino del enlace del aviso de liquidación: exige ingresar y el servidor decide si le corresponde. */
export function ComprobantePage() {
  const { enlace = '' } = useParams()
  const { pathname } = useLocation()
  const token = useSession().session?.token
  const { online } = useConnection()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [done, setDone] = useState(false)

  if (!token) return <Navigate to={ROUTES.login} state={{ volver: pathname }} replace />

  async function bajar(sesion: string) {
    setBusy(true)
    setError('')
    setDone(false)
    try {
      descargar(await pdfPorEnlace(sesion, enlace), 'comprobante-liquidacion.pdf')
      setDone(true)
    } catch (failure) {
      const rechazado = failure instanceof NominaError && failure.status === 403
      setError(rechazado
        ? 'El enlace venció o no corresponde a su cuenta. Puede ver sus comprobantes en «Mi liquidación».'
        : failure instanceof Error ? failure.message : 'No se pudo descargar.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <MobileScreen>
      <div>
        <p className="eyebrow">Documento personal</p>
        <h1 className="t-headline" style={{ marginTop: 'var(--space-2)' }}>Su comprobante</h1>
      </div>
      {!online && <p role="status">Conéctese a internet para descargarlo.</p>}
      {done && <p role="status">Comprobante descargado.</p>}
      {error && <p role="alert">{error}</p>}
      <Button block disabled={busy || !online} onClick={() => void bajar(token)}>Descargar comprobante (PDF)</Button>
      <Button variant="link" to={ROUTES.myPayroll}>Ir a Mi liquidación</Button>
    </MobileScreen>
  )
}
