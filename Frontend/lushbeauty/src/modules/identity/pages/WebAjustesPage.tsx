import { Link } from 'react-router-dom'
import { ROUTES, WebScreen } from '../../../shared/layout'
import { Button, Segmentos } from '../../../shared/ui'
import { AutomationsSection } from '../../notifications'
import { UsuariasConectadas } from '../components/UsuariasConectadas'
import { UsuariasTabla } from '../components/UsuariasTabla'
import { USERS } from '../permissions'
import { useSession } from '../session'

export function WebAjustesPage() {
  const token = useSession().session?.token
  return (
    <WebScreen>
      <div className="stack" style={{ gap: 'var(--space-7)' }}>
        <div className="stack" style={{ gap: 'var(--space-2)' }}>
          <p className="eyebrow">Salón Lush Beauty</p>
          <h1 className="display-lg">Ajustes</h1>
        </div>

        <Segmentos label="Secciones de ajustes" items={[
          { id: 'usuarias', label: 'Usuarias', content: (
        <section className="stack--lg stack" aria-label="Usuarias y roles">
          <div className="row row--between">
            <div className="stack" style={{ gap: 'var(--space-2)' }}>
              <p className="eyebrow">Usuarias y roles</p>
              <h2 className="t-headline">Quién puede qué</h2>
            </div>
            {!token && <Button variant="secondary">Invitar usuaria</Button>}
          </div>
          {token ? <UsuariasConectadas key={token} token={token} /> : <UsuariasTabla users={USERS} />}
        </section>
          ) },
          { id: 'avisos', label: 'Avisos', content: <AutomationsSection token={token} /> },
          { id: 'seguridad', label: 'Seguridad', content: (
        <section className="stack--lg stack" aria-label="Seguridad y datos">
          <div className="stack" style={{ gap: 'var(--space-2)' }}>
            <p className="eyebrow">Seguridad y datos</p>
            <h2 className="t-headline">Su salón, en su propio espacio</h2>
          </div>
          <div className="grid grid--3">
            <div className="stack" style={{ borderTop: '1px solid var(--ink)', paddingTop: 'var(--space-4)' }}>
              <p className="t-label">Aislamiento por salón</p>
              <p className="t-body muted">Los datos de cada salón se mantienen separados y no se mezclan.</p>
            </div>
            <div className="stack" style={{ borderTop: '1px solid var(--ink)', paddingTop: 'var(--space-4)' }}>
              <p className="t-label">Historial inalterable</p>
              <p className="t-body muted">Cada cambio guarda quién lo hizo, cuándo y el valor anterior.</p>
              <Link className="lb-btn lb-btn--link" style={{ alignSelf: 'flex-start' }} to={ROUTES.webAudit}>Ver auditoría</Link>
            </div>
            {!token && (
              <div className="stack" style={{ borderTop: '1px solid var(--ink)', paddingTop: 'var(--space-4)' }}>
                <p className="t-label">Exportar sus datos</p>
                <p className="t-body muted">Descargue ventas y liquidaciones en Excel cuando lo necesite.</p>
                <Button variant="secondary" style={{ alignSelf: 'flex-start' }}>Exportar a Excel</Button>
              </div>
            )}
          </div>
        </section>
          ) },
        ]} />
      </div>
    </WebScreen>
  )
}
