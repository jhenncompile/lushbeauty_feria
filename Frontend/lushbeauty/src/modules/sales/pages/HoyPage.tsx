import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { formatBs, toCents } from '../../../shared/money'
import { ADMIN_TABS, MobileScreen, ROUTES } from '../../../shared/layout'
import { Link } from 'react-router-dom'
import { useConnection } from '../../../shared/connection'
import { CountBs } from '../../../shared/motion'
import { Backdrop, Button, Tag, Wordmark } from '../../../shared/ui'
import { panel } from '../../analytics'
import type { Panel } from '../../analytics'
import { listarAlertas } from '../../guard'
import { useSession } from '../../identity'
import { PAYMENT_LABELS } from '../api/ventas'
import type { PaymentCode } from '../api/ventas'
import { TODAY } from '../fixtures'

interface HoyProps {
  hero: ReactNode
  metodos: Array<{ method: string; value: string }>
  porRevisar?: number
}

function Hoy({ hero, metodos, porRevisar }: HoyProps) {
  const { pending } = useConnection()
  return (
    <MobileScreen
      header={
        <header className="lb-nav">
          <span />
          <Link className="lb-nav__brand" to={ROUTES.home} aria-label="Lush Beauty, inicio">
            <Wordmark size={20} />
          </Link>
          <div className="lb-nav__actions">
            <Link className="lb-nav__link" to={ROUTES.webSettings}>
              Cuenta
            </Link>
          </div>
        </header>
      }
      tabs={ADMIN_TABS}
      footer={
        <Button block to={ROUTES.register}>
          Registrar servicio
        </Button>
      }
      footerBorderless
    >
      <section className="noir rel hoy__hero">
        <Backdrop opacity={0.16} />
        <div className="above stack">{hero}</div>
      </section>
      {metodos.length > 0 && (
        <div>
          {metodos.map((item) => (
            <div className="line" key={item.method}>
              <span className="line__label">{item.method}</span>
              <span className="line__value">{item.value}</span>
            </div>
          ))}
        </div>
      )}
      <div>
        <p className="eyebrow">Atajos</p>
        <Link className="line line--link" style={{ marginTop: 'var(--space-2)' }} to={ROUTES.insight}>
          <span className="line__label">Preguntar a Lush Insight</span>
        </Link>
        <Link className="line line--link" to={ROUTES.guard}>
          <span className="line__label">Lush Guard</span>
          {porRevisar ? <Tag tone="rouge">{porRevisar} por revisar</Tag> : null}
        </Link>
        <Link className="line line--link" to={ROUTES.import}>
          <span className="line__label">Importar planilla</span>
        </Link>
        <Link className="line line--link" to={ROUTES.sync}>
          <span className="line__label">Cola de envío</span>
          {pending > 0 ? <Tag tone="rouge">{pending} por enviar</Tag> : <Tag tone="ok">Al día</Tag>}
        </Link>
      </div>
    </MobileScreen>
  )
}

const hoyEnBolivia = () =>
  new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/La_Paz', dateStyle: 'short' }).format(new Date())

const fechaLarga = () =>
  new Intl.DateTimeFormat('es-BO', { timeZone: 'America/La_Paz', weekday: 'long', day: 'numeric', month: 'short', year: 'numeric' })
    .format(new Date())

function HoyConectada({ token }: { token: string }) {
  const [datos, setDatos] = useState<Panel>()
  const [error, setError] = useState('')
  const [porRevisar, setPorRevisar] = useState<number>()

  useEffect(() => {
    let active = true
    const dia = hoyEnBolivia()
    panel(token, { desde: dia, hasta: dia })
      .then((next) => { if (active) setDatos(next) })
      .catch((failure: Error) => { if (active) setError(failure.message) })
    // Sin alertas no se muestra la etiqueta: el resto de «Hoy» no depende de ellas.
    listarAlertas(token)
      .then((alertas) => { if (active) setPorRevisar(alertas.filter((a) => a.estado === 'PENDIENTE').length) })
      .catch(() => undefined)
    return () => { active = false }
  }, [token])

  const conDatos = datos?.hay_datos
  return (
    <Hoy
      porRevisar={porRevisar}
      metodos={conDatos ? Object.entries(datos.por_metodo ?? {}).map(([metodo, monto]) => ({
        method: PAYMENT_LABELS[metodo as PaymentCode] ?? metodo, value: formatBs(toCents(monto)),
      })) : []}
      hero={
        <>
          <h1 className="eyebrow">{fechaLarga()} · Hoy</h1>
          {error && <p role="alert" className="t-body">{error}</p>}
          {!error && !datos && <p role="status" className="t-body">Cargando lo de hoy…</p>}
          {datos && !conDatos && <p className="t-body">Todavía no hay ventas confirmadas hoy.</p>}
          {conDatos && (
            <>
              <p className="hoy__total hoy__total--exacto">{formatBs(toCents(datos.cobrado))}</p>
              <p className="t-body">Cobrado hoy · {datos.servicios} servicios registrados</p>
            </>
          )}
        </>
      }
    />
  )
}

function HoyDemo() {
  const total = TODAY.byMethod.reduce((sum, item) => sum + item.cents, 0)
  return (
    <Hoy
      porRevisar={2}
      metodos={TODAY.byMethod.map(({ method, cents }) => ({ method, value: formatBs(cents, { decimals: 0 }) }))}
      hero={
        <>
          <h1 className="eyebrow">{TODAY.label} · Hoy</h1>
          <p className="hoy__total">
            <CountBs cents={total} />
          </p>
          <p className="t-body">Cobrado hoy · {TODAY.servicesCount} servicios registrados</p>
          <p className="t-caption">Ilustrativo</p>
        </>
      }
    />
  )
}

export function HoyPage() {
  const token = useSession().session?.token
  return token ? <HoyConectada key={token} token={token} /> : <HoyDemo />
}
