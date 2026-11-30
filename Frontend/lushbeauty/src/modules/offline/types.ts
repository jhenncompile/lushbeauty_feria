export type QueueStatus = 'pendiente' | 'enviada' | 'confirmada' | 'revision'

export interface QueueItem {
  /** Clave única del registro: reintentar nunca lo duplica (RN-01). */
  id: string
  label: string
  timeLabel: string
  amountCents: number
  status: QueueStatus
  error?: string
  response?: unknown
}

export interface NewQueueItem {
  id: string
  label: string
  amountCents: number
}

export interface DurableItem extends QueueItem {
  scope: string
  createdAt: number
  body?: object
  attempts: number
  retryAt: number
}

export type SendSale = (token: string, body: object) => Promise<{
  status: 'confirmada' | 'revision'
  response?: unknown
  error?: string
}>
