import { useEffect } from 'react'
import type { RefObject } from 'react'

const CAJAS = '.scroll, .lista:not(.lista--corta), .cols--ventas > aside'
const MINIMO = 160

/** Espacio que ocupa lo que viene debajo de `caja` (sin contar columnas vecinas). */
function debajo(caja: HTMLElement, raiz: HTMLElement) {
  let alto = 0
  for (let nodo: HTMLElement = caja; nodo !== raiz && nodo.parentElement; nodo = nodo.parentElement) {
    const { bottom } = nodo.getBoundingClientRect()
    let fin = bottom
    for (let sig = nodo.nextElementSibling; sig; sig = sig.nextElementSibling) {
      const r = sig.getBoundingClientRect()
      if (r.height > 0 && r.top >= bottom - 1) fin = Math.max(fin, r.bottom)
    }
    alto += fin - bottom + parseFloat(getComputedStyle(nodo.parentElement).paddingBottom || '0')
  }
  return alto
}

/**
 * En escritorio, cada lista o tabla larga mide lo que queda de ventana: se desplaza por dentro y la
 * página no. Se mide en vez de suponer una altura de encabezado, que cambia con cada pantalla.
 */
export function useAltoDisponible(ref: RefObject<HTMLElement | null>) {
  useEffect(() => {
    const raiz = ref.current
    if (!raiz || typeof ResizeObserver === 'undefined') return
    let cuadro = 0

    const ajustar = () => {
      const ancha = window.matchMedia('(min-width: 900px)').matches
      for (const caja of raiz.querySelectorAll<HTMLElement>(CAJAS)) {
        // Una caja dentro de otra no se mide: se desplaza la de afuera.
        if (!ancha || caja.parentElement?.closest(CAJAS)) {
          caja.style.maxHeight = ancha ? 'none' : ''
          continue
        }
        const arriba = caja.getBoundingClientRect().top + window.scrollY
        const alto = `${Math.max(MINIMO, Math.floor(window.innerHeight - arriba - debajo(caja, raiz)))}px`
        if (caja.style.maxHeight !== alto) caja.style.maxHeight = alto
      }
    }
    const pedir = () => {
      cancelAnimationFrame(cuadro)
      cuadro = requestAnimationFrame(ajustar)
    }

    const tamano = new ResizeObserver(pedir)
    tamano.observe(raiz)
    const cambios = new MutationObserver(pedir)
    cambios.observe(raiz, { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden', 'open'] })
    window.addEventListener('resize', pedir)
    pedir()
    return () => {
      cancelAnimationFrame(cuadro)
      tamano.disconnect()
      cambios.disconnect()
      window.removeEventListener('resize', pedir)
    }
  }, [ref])
}
