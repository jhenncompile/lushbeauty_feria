export type Role = 'administradora' | 'especialista' | 'lector'

export interface Session {
  userName: string
  role: Role
  /** Token del servidor; solo en memoria. Ausente en sesiones de prueba. */
  token?: string
  /** Llave local basada en la identidad y el salón que devuelve el servidor. */
  offlineScope?: string
  localOnly?: true
}

export interface Specialist {
  id: string
  name: string
}
