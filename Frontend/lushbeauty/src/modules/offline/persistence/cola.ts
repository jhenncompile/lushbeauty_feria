import type { DurableItem } from '../types'

const DATABASE = 'lushbeauty-offline'
const SALES = 'ventas'
const CATALOG = 'catalogo'

function open(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DATABASE, 1)
    request.onupgradeneeded = () => {
      const db = request.result
      db.createObjectStore(SALES, { keyPath: ['scope', 'id'] }).createIndex('scope', 'scope')
      db.createObjectStore(CATALOG)
    }
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
}

async function operation<T>(
  name: string, mode: IDBTransactionMode, execute: (store: IDBObjectStore, set: (result: T) => void) => void,
): Promise<T> {
  const db = await open()
  try {
    return await new Promise<T>((resolve, reject) => {
      const txn = db.transaction(name, mode)
      let result: T
      txn.oncomplete = () => resolve(result)
      txn.onabort = () => reject(txn.error ?? new Error('No se pudo guardar el registro local.'))
      txn.onerror = () => reject(txn.error)
      execute(txn.objectStore(name), (value) => { result = value })
    })
  } finally {
    db.close()
  }
}

export function list(scope: string) {
  return operation<DurableItem[]>(SALES, 'readonly', (store, set) => {
    const request = store.index('scope').getAll(scope)
    request.onsuccess = () => set(request.result as DurableItem[])
  })
}

/** Lee y modifica en una única transacción, también cuando dos pestañas comparten la cola. */
export function change(scope: string, id: string, fn: (item?: DurableItem) => DurableItem | undefined) {
  return operation<DurableItem | undefined>(SALES, 'readwrite', (store, set) => {
    const request = store.get([scope, id])
    request.onsuccess = () => {
      const item = fn(request.result as DurableItem | undefined)
      if (item) store.put(item)
      set(item)
    }
  })
}

export function readCatalog<T>(scope: string) {
  return operation<T | undefined>(CATALOG, 'readonly', (store, set) => {
    const request = store.get(scope)
    request.onsuccess = () => set(request.result as T | undefined)
  })
}

export function writeCatalog<T>(scope: string, catalog: T) {
  return operation<void>(CATALOG, 'readwrite', (store) => { store.put(catalog, scope) })
}
