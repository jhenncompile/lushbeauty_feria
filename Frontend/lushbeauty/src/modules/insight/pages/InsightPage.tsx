import { useSession } from '../../identity'
import { InsightConectado } from './InsightConectado'
import { MobileScreen, ROUTES } from '../../../shared/layout'
import { Conversation } from '../components/Conversation'
import { Suggested } from '../components/Suggested'

export function InsightPage() {
  const token = useSession().session?.token
  return token ? <InsightConectado key={token} token={token} mobile /> : <InsightPageDemo />
}

function InsightPageDemo() {
  return (
    <MobileScreen title="Lush Insight" backTo={ROUTES.home}>
      <p className="t-body muted">
        Lush Insight responde con cifras de sus reportes. No modifica registros ni autoriza pagos.
      </p>
      <Conversation />
      <Suggested />
    </MobileScreen>
  )
}
