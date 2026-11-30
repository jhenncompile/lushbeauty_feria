import { useState } from 'react'
import type { ReactNode } from 'react'
import { useConnection } from '../../shared/connection'
import { parseAmountToCents } from '../../shared/money'
import { reconcile, requiresJustification } from './domain/reconcile'
import { CLOSE_DATE, EXPECTED, LAST_CLOSES } from './fixtures'
import { CashContext } from './cash'
import type { CashApi } from './cash'

/** Estado de las pantallas con datos sintéticos. Las sesiones reales usan CajaConectada. */
export function CashProvider({ children }: { children: ReactNode }) {
  const { online } = useConnection()
  const [countedText, setCountedText] = useState('')
  const [justification, setJustification] = useState('')
  const [closed, setClosed] = useState(false)
  const [attempted, setAttempted] = useState(false)
  const counted = parseAmountToCents(countedText)
  const reconciliation = counted === null ? null : reconcile(EXPECTED, counted)
  const needsJustification = reconciliation ? requiresJustification(reconciliation.cashDiffCents) : false
  const justificationMissing = needsJustification && !justification.trim()
  const valid = online && !closed && counted !== null && !justificationMissing

  const api: CashApi = {
    date: CLOSE_DATE,
    illustrative: true,
    lastCloses: LAST_CLOSES,
    countedText,
    setCountedText: (value) => !closed && setCountedText(value),
    justification,
    setJustification: (value) => !closed && setJustification(value),
    reconciliation,
    countedError: attempted && counted === null ? 'Escriba el efectivo contado, por ejemplo 402 o 402,50.' : undefined,
    justificationError: attempted && justificationMissing ? 'Explique la diferencia para cerrar la caja.' : undefined,
    canClose: online && !closed,
    closed,
    validate: () => {
      setAttempted(true)
      return valid
    },
    close: () => {
      setAttempted(true)
      if (valid) setClosed(true)
      return valid
    },
  }
  return <CashContext value={api}>{children}</CashContext>
}
