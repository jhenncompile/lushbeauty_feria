export const BASES = { PRECIO_LISTA: 'Precio de lista', PRECIO_COBRADO: 'Importe cobrado' } as const
export type Base = keyof typeof BASES

export interface NuevaRegla {
  especialista_id: string | null
  porcentaje: string
  base: Base
  vigente_desde: string
  motivo: string
}

export interface Regla extends NuevaRegla {
  id: string
  vigente_hasta: string | null
}

export interface Especialista {
  id: string
  nombre: string
  activo: boolean
}
