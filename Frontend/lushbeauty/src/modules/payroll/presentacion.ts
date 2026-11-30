import { formatBs, toCents } from '../../shared/money'
import type { Liquidacion } from './api/nomina'

export const ESTADOS = { BORRADOR: 'Borrador', APROBADA: 'Aprobada', PAGADA: 'Pagada' }
export const bs = (money: string) => formatBs(toCents(money))
export const fechaBolivia = (date: string) => date.split('-').reverse().join('/')
export const periodo = ({ periodo_inicio, periodo_fin }: Pick<Liquidacion, 'periodo_inicio' | 'periodo_fin'>) =>
  `${fechaBolivia(periodo_inicio)} al ${fechaBolivia(periodo_fin)}`
