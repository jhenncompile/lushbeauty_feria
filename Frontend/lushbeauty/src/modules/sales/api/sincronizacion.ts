import type { SendSale } from '../../offline'
import { registrarVenta, VentasError } from './ventas'
import type { VentaEntrada } from './ventas'

export const enviarVentaLocal: SendSale = async (token, body) => {
  try {
    const venta = await registrarVenta(token, body as VentaEntrada, AbortSignal.timeout(12_000))
    return venta.estado === 'CONFIRMADA'
      ? { status: 'confirmada', response: venta }
      : { status: 'revision', error: 'El servidor devolvió una venta que necesita revisión.' }
  } catch (error) {
    if (!(error instanceof VentasError) || error.status === 0 || error.status === 408 || error.status === 429 || error.status >= 500) throw error
    if (error.status === 401) throw new Error('Vuelva a iniciar sesión para sincronizar.', { cause: error })
    return { status: 'revision', error: error.message }
  }
}
