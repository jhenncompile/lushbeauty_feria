import { useEffect, useRef, useState } from 'react'
import { useConnection } from '../../../shared/connection'
import { MobileScreen, ROUTES, WebScreen } from '../../../shared/layout'
import { Button, Dialog, Panel, Stat, Tag } from '../../../shared/ui'
import * as api from '../api/importar'
import type { Carga, HojaPropuesta, Opcion, Revision } from '../api/importar'
import { FilasRevision } from '../components/FilasRevision'
import { MapeoColumnas } from '../components/MapeoColumnas'

const METODOS = [['EFECTIVO', 'Efectivo'], ['QR', 'QR'], ['TRANSFERENCIA', 'Transferencia'], ['TARJETA', 'Tarjeta']]
const ESTADOS = { EN_REVISION: 'En revisión', CONFIRMADA: 'Confirmada', RECHAZADA: 'Rechazada' }
const comparable = (texto: string) => texto.normalize('NFKD').replace(/\p{M}/gu, '').trim().toLowerCase()

/** Nombres escritos en filas aceptadas que no coinciden con ninguna especialista. */
function sinReconocer(revision: Revision, especialistas: Opcion[]) {
  const conocidas = new Set(especialistas.filter((e) => e.activo).map((e) => comparable(e.nombre)))
  const nombres = revision.filas
    .filter((f) => f.estado !== 'RECHAZADA' && !f.venta_id)
    .map((f) => f.datos_originales[revision.mapeo[f.hoja]?.especialista]?.trim())
    .filter((nombre): nombre is string => !!nombre && !conocidas.has(comparable(nombre)))
  return [...new Set(nombres)]
}

export function ImportarConectada({ token, mobile }: { token: string; mobile?: boolean }) {
  const { online } = useConnection()
  const [cargas, setCargas] = useState<Carga[] | null>(null)
  const [servicios, setServicios] = useState<Opcion[]>([])
  const [especialistas, setEspecialistas] = useState<Opcion[]>([])
  const [archivo, setArchivo] = useState<File | null>(null)
  const [hojas, setHojas] = useState<HojaPropuesta[] | null>(null)
  const [revision, setRevision] = useState<Revision | null>(null)
  const [metodo, setMetodo] = useState('')
  const [asignadas, setAsignadas] = useState<Record<string, string>>({})
  const [sinNombre, setSinNombre] = useState('')
  const [conPrecio, setConPrecio] = useState<string[]>([])
  const [confirmando, setConfirmando] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [loadError, setLoadError] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const pending = useRef(false)

  useEffect(() => {
    let active = true
    Promise.all([api.listar(token), api.servicios(token), api.especialistas(token)])
      .then(([lista, catalogo, personas]) => {
        if (!active) return
        setCargas(lista)
        setServicios(catalogo)
        setEspecialistas(personas)
      })
      .catch(() => { if (active) setLoadError(true) })
    return () => { active = false }
  }, [token, attempt])

  async function run(action: () => Promise<void>) {
    if (pending.current || !online) return
    pending.current = true
    setBusy(true)
    setError('')
    setNotice('')
    try {
      await action()
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'No se pudo completar la operación.')
    } finally {
      pending.current = false
      setBusy(false)
    }
  }

  function mostrar(nueva: Revision) {
    setRevision(nueva)
    setHojas(null)
    setAsignadas({})
    setMetodo('')
    setSinNombre('')
    setConPrecio([])
  }

  const disabled = busy || !online
  const desconocidas = revision ? sinReconocer(revision, especialistas) : []
  const faltaEspecialista = !!revision?.filas.some((f) =>
    f.estado !== 'RECHAZADA' && !f.venta_id && !f.datos_originales[revision.mapeo[f.hoja]?.especialista]?.trim())
  const porSugerencia = new Map<string, string[]>()
  for (const f of revision?.filas ?? []) {
    if (f.estado === 'PENDIENTE' && f.sugerencia && !f.observacion) {
      porSugerencia.set(f.sugerencia.servicio_id, [...(porSugerencia.get(f.sugerencia.servicio_id) ?? []), f.id])
    }
  }
  const sugeridas = [...porSugerencia.values()].flat().length
  const porImportar = revision?.filas.filter((f) => f.estado === 'ACEPTADA' && !f.venta_id).length ?? 0
  // Una marca solo vale mientras la fila siga aceptada y con otro precio.
  const marcadas = conPrecio.filter((id) =>
    revision?.filas.some((f) => f.id === id && f.estado === 'ACEPTADA' && !f.venta_id && f.precio_distinto))

  const contenido = (
    <>
      <div className="stack" style={{ gap: 'var(--space-2)' }}>
        <p className="eyebrow">Importador inteligente</p>
        {!mobile && <h1 className="display-lg">Importar planilla</h1>}
        <p className="t-body muted measure">Nada se registra como venta hasta que usted confirme.</p>
      </div>
      {!online && <p role="status">Conéctese a internet para importar planillas.</p>}
      {busy && <p role="status">Procesando planilla…</p>}
      {notice && <p role="status">{notice}</p>}
      {error && <p role="alert">{error}</p>}
      {loadError && (
        <>
          <p role="alert">No se pudieron cargar las importaciones.</p>
          <Button variant="link" disabled={disabled} onClick={() => { setLoadError(false); setAttempt((n) => n + 1) }}>
            Reintentar consulta
          </Button>
        </>
      )}
      {cargas === null && !loadError && <p role="status">Cargando importaciones…</p>}
      <label className="lb-field">
        <span className="lb-field__label">Planilla (.xlsx)</span>
        <input className="lb-field__input" type="file" accept=".xlsx" disabled={disabled}
          onChange={(event) => {
            const elegido = event.target.files?.[0]
            if (!elegido) return
            void run(async () => {
              const propuesta = await api.proponer(token, elegido)
              setArchivo(elegido)
              setRevision(null)
              setHojas(propuesta.hojas)
            })
          }} />
      </label>
      {hojas && archivo && (
        <MapeoColumnas key={archivo.name} hojas={hojas} disabled={disabled}
          onConfirm={(mapeo) => void run(async () => {
            mostrar(await api.cargar(token, archivo, mapeo))
            setCargas(await api.listar(token))
          })} />
      )}
      {!!cargas?.length && (
        <section className="stack" aria-labelledby="cargas">
          <h2 className="t-headline" id="cargas">Planillas cargadas</h2>
          {cargas.map((c) => (
            <div className="line" key={c.id}>
              <Button variant="link" disabled={disabled}
                onClick={() => void run(async () => mostrar(await api.obtener(token, c.id)))}>
                Retomar {c.nombre_archivo}
              </Button>
              <Tag tone={c.estado === 'CONFIRMADA' ? 'ok' : undefined}>{ESTADOS[c.estado]}</Tag>
            </div>
          ))}
        </section>
      )}
      {revision && (
        <section className="stack--lg stack" aria-labelledby="revision">
          <h2 className="t-headline" id="revision">{revision.nombre_archivo}</h2>
          <div className="grid grid--3">
            <Stat label="Aceptadas" value={String(revision.resumen.ACEPTADA)} />
            <Stat label="Pendientes" value={String(revision.resumen.PENDIENTE)} />
            <Stat label="Rechazadas" value={String(revision.resumen.RECHAZADA)} />
          </div>
          {sugeridas > 0 && (
            <Button variant="secondary" disabled={disabled} onClick={() => void run(async () => {
              for (const [servicio_id, filas] of porSugerencia) {
                setRevision(await api.revisar(token, revision.id, { filas, estado: 'ACEPTADA', servicio_id }))
              }
            })}>Aceptar {sugeridas} {sugeridas === 1 ? 'sugerida' : 'sugeridas'}</Button>
          )}
          <FilasRevision key={revision.id} filas={revision.filas} servicios={servicios} disabled={disabled}
            conPrecio={conPrecio}
            onDivide={(fila, partes) => void run(async () => setRevision(await api.dividir(token, revision.id, fila, partes)))}
            onPrecio={(id, usar) => setConPrecio(usar ? [...conPrecio, id] : conPrecio.filter((otra) => otra !== id))}
            onReview={(cambio) => void run(async () => setRevision(await api.revisar(token, revision.id, cambio)))} />
          {revision.estado === 'EN_REVISION' && (
            <Panel>
              <p className="eyebrow">Antes de confirmar</p>
              <label className="lb-field">
                <span className="lb-field__label">Método para las filas sin método de pago</span>
                <select className="sel" value={metodo} onChange={(event) => setMetodo(event.target.value)}>
                  <option value="">No asignar: quedan pendientes</option>
                  {METODOS.map(([codigo, nombre]) => <option key={codigo} value={codigo}>{nombre}</option>)}
                </select>
              </label>
              {faltaEspecialista && (
                <label className="lb-field">
                  <span className="lb-field__label">Especialista para las filas que no la indican</span>
                  <select className="sel" value={sinNombre} onChange={(event) => setSinNombre(event.target.value)}>
                    <option value="">No asignar: quedan pendientes</option>
                    {especialistas.filter((e) => e.activo).map((e) => <option key={e.id} value={e.id}>{e.nombre}</option>)}
                  </select>
                </label>
              )}
              {desconocidas.map((nombre) => (
                <label className="lb-field" key={nombre}>
                  <span className="lb-field__label">Especialista para «{nombre}»</span>
                  <select className="sel" value={asignadas[nombre] ?? ''}
                    onChange={(event) => setAsignadas({ ...asignadas, [nombre]: event.target.value })}>
                    <option value="">Sin asignar: queda pendiente</option>
                    {especialistas.filter((e) => e.activo).map((e) => <option key={e.id} value={e.id}>{e.nombre}</option>)}
                  </select>
                </label>
              ))}
              <p className="t-caption">
                Si el monto no coincide con el precio actual menos el descuento, la fila queda pendiente, salvo que marque
                «Usar el precio de la planilla».
              </p>
              <Button disabled={disabled || !porImportar} onClick={() => setConfirmando(true)}>Confirmar importación</Button>
            </Panel>
          )}
        </section>
      )}
      <Dialog open={confirmando} title="¿Crear las ventas?" onClose={() => setConfirmando(false)}
        actions={
          <>
            <Button variant="link" onClick={() => setConfirmando(false)}>Cancelar</Button>
            <Button disabled={disabled} onClick={() => {
              setConfirmando(false)
              if (!revision) return
              const especialistasElegidas = Object.fromEntries(Object.entries(asignadas).filter(([, id]) => id))
              void run(async () => {
                const resultado = await api.confirmar(token, revision.id, {
                  ...(metodo && { metodo_pago: metodo }),
                  ...(sinNombre && { especialista_sin_nombre: sinNombre }),
                  ...(marcadas.length && { precio_de_planilla: marcadas }),
                  ...(Object.keys(especialistasElegidas).length && { especialistas: especialistasElegidas }),
                })
                setRevision(resultado)
                setNotice(`Se crearon ${resultado.ventas_creadas} ventas.`)
                setCargas(await api.listar(token))
              })
            }}>Crear ventas</Button>
          </>
        }>
        <p>Se intentará crear {porImportar} ventas. Una venta no se borra: solo se puede anular con motivo.</p>
        {marcadas.length > 0 && <p>{marcadas.length} con el precio de la planilla, distinto del catálogo. Queda registrado.</p>}
      </Dialog>
    </>
  )
  return mobile
    ? <MobileScreen title="Importar planilla" backTo={ROUTES.home}>{contenido}</MobileScreen>
    : <WebScreen>{contenido}</WebScreen>
}
