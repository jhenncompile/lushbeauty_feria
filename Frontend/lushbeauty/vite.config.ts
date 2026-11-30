import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import react, { reactCompilerPreset } from '@vitejs/plugin-react'
import babel from '@rolldown/plugin-babel'
import { defineConfig } from 'vitest/config'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    babel({ presets: [reactCompilerPreset()] }),
    {
      name: 'lushbeauty-offline-shell',
      apply: 'build',
      generateBundle: {
        order: 'post',
        handler(_, bundle) {
          const assets = ['/index.html', ...Object.keys(bundle).filter((name) => name.startsWith('assets/')).sort().map((name) => `/${name}`)]
          const template = readFileSync(new URL('./sw.js', import.meta.url), 'utf8')
          const html = bundle['index.html']
          const version = createHash('sha256')
            .update(template).update(JSON.stringify(assets))
            .update(html?.type === 'asset' ? html.source : '').digest('hex').slice(0, 12)
          this.emitFile({
            type: 'asset', fileName: 'sw.js',
            source: template.replace('__VERSIÓN__', version).replace('/* PRECACHE */ []', JSON.stringify(assets)),
          })
        },
      },
    },
  ],
  server: {
    // En desarrollo el navegador habla con /api y Vite lo reenvía al backend.
    proxy: { '/api': process.env.VITE_API_TARGET ?? 'http://127.0.0.1:8010' },
  },
  build: {
    rollupOptions: {
      output: {
        // Librerías en su propio archivo: cambian poco y el navegador las guarda aparte del código de la app.
        manualChunks(id) {
          if (id.includes('node_modules')) return 'vendor'
        },
      },
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    css: false,
  },
})
