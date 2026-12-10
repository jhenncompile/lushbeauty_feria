import { useState } from 'react'
import type { ReactNode } from 'react'
import { Button } from './Button'

export interface Segmento {
  id: string
  label: string
  content: ReactNode
}

/** Secciones de una pantalla, una a la vez. Las ocultas siguen montadas: no pierden lo escrito. */
export function Segmentos({ label, items }: { label: string; items: Segmento[] }) {
  const [active, setActive] = useState(items[0].id)
  return (
    <div className="stack">
      <div className="row segmentos" role="group" aria-label={label}>
        {items.map((item) => (
          <Button key={item.id} variant={item.id === active ? 'secondary' : 'link'} aria-pressed={item.id === active}
            onClick={() => setActive(item.id)}>{item.label}</Button>
        ))}
      </div>
      {items.map((item) => (
        <div key={item.id} className="stack stack--lg" hidden={item.id !== active}>{item.content}</div>
      ))}
    </div>
  )
}
