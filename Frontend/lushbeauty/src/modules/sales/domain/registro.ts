import { parseAmountToCents, toCents } from '../../../shared/money'
import type { PaymentCode, ServicioApi } from '../api/ventas'

export interface LineaBorrador {
  id: string
  serviceId: string
  specialistId: string
  quantity: string
  discount: string
  reason: string
  tip: string
  tipMethod: PaymentCode | ''
}

export interface PagoBorrador {
  id: string
  method: PaymentCode | ''
  amount: string
}

// Precisión de los campos monetarios de la venta en el API.
const MAX_CENTS = 999_999_999_999

function decimal(cents: number) {
  return `${Math.floor(cents / 100)}.${String(cents % 100).padStart(2, '0')}`
}

export function calcularRegistro(
  lines: LineaBorrador[],
  payments: PagoBorrador[],
  services: ServicioApi[],
) {
  let total = 0
  let paid = 0
  let validLines = true
  let validPayments = true

  const lineas = lines.map((line) => {
    const service = services.find((item) => item.id === line.serviceId)
    const quantity = Number(line.quantity)
    const discount = parseAmountToCents(line.discount || '0')
    const reason = line.reason.trim()
    const tip = parseAmountToCents(line.tip || '0')
    const gross = service ? toCents(service.precio_lista) * quantity : 0
    const validQuantity = Number.isInteger(quantity) && quantity >= 1 && quantity <= 2_147_483_647
    if (!service || !line.specialistId || !validQuantity || gross > MAX_CENTS ||
        discount === null || discount > gross || (discount > 0 && !reason) ||
        tip === null || tip > MAX_CENTS || (tip > 0 && !line.tipMethod)) {
      validLines = false
    } else {
      total += gross - discount
    }
    return {
      servicio_id: line.serviceId,
      especialista_id: line.specialistId,
      cantidad: quantity,
      descuento: decimal(discount ?? 0),
      motivo_descuento: discount ? reason : null,
      ...(tip && line.tipMethod && { propina: decimal(tip), metodo_propina: line.tipMethod }),
    }
  })

  const pagos = payments.flatMap((payment) => {
    const amount = payments.length === 1 ? total : parseAmountToCents(payment.amount)
    if (!payment.method || amount === null || amount <= 0 || amount > MAX_CENTS) {
      validPayments = false
      return []
    }
    paid += amount
    return [{ metodo: payment.method, monto: decimal(amount) }]
  })

  return { lineas, pagos, total, paid, validLines, balanced: validPayments && total === paid }
}
