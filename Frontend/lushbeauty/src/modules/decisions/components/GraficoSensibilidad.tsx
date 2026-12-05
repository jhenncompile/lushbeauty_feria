import type { Matriz } from '../api/decisiones'
import { porcentaje } from '../presentacion'

type Tramos = NonNullable<Matriz['sensibilidad_pesos']['tramos']>

/** Una franja por alternativa: en qué pesos de contribución (0 a 100 %) queda preferida. La lista de abajo es su texto. */
export function GraficoSensibilidad({ tramos, actual }: { tramos: Tramos; actual: string }) {
  const nombres = [...new Set(tramos.flatMap((t) => t.preferidas))].sort()
  return (
    <div>
      {nombres.map((nombre) => {
        const suyos = tramos.filter((t) => t.preferidas.includes(nombre))
        const rangos = suyos.map((t) => `de ${porcentaje(t.desde)} a ${porcentaje(t.hasta)}`).join(' y ')
        return (
          <div className="bar-row" key={nombre}>
            <span className="t-body">{nombre}</span>
            <div className="bar-track" role="img" style={{ position: 'relative' }}
              aria-label={`${nombre} es preferida con peso de contribución ${rangos}`}>
              {suyos.map((t) => (
                <div className="bar-fill" key={t.desde} title={`${nombre}: de ${porcentaje(t.desde)} a ${porcentaje(t.hasta)}`}
                  style={{
                    position: 'absolute', left: `${Number(t.desde) * 100}%`,
                    width: `max(2px, ${(Number(t.hasta) - Number(t.desde)) * 100}%)`,
                  }} />
              ))}
            </div>
            <span className="t-caption">{suyos.length === tramos.length ? 'Siempre' : 'En tramos'}</span>
          </div>
        )
      })}
      <p className="t-caption">Escala: peso de contribución de 0 % a 100 %. Hoy: {porcentaje(actual)}.</p>
    </div>
  )
}
