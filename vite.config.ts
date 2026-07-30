import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'
import { readFileSync } from 'fs'

const packageJson = JSON.parse(readFileSync(path.resolve(__dirname, 'package.json'), 'utf-8'))
const appVersion = packageJson.version || '0.0.0'

export default defineConfig(({ mode }) => {
  const isDev = mode === 'development'

  return {
    define: {
      'import.meta.env.VITE_APP_VERSION': JSON.stringify(appVersion),
    },
    // Relative base so packaged Electron loadFile() resolves assets correctly (no white screen)
    base: isDev ? '/' : './',
    plugins: [react()],
    resolve: {
      alias: {
        '@': path.resolve(__dirname, './src'),
      },
    },
    build: {
      outDir: 'dist',
      // Do not empty dist/ so we don't delete dist/win-unpacked from a previous
      // electron-builder run (which can leave app.asar locked and cause EBUSY).
      emptyOutDir: false,
      // Source maps are useful in dev, but leak implementation details in production builds.
      sourcemap: isDev,
    },
    server: {
      port: 5173,
      strictPort: false,
    },
    css: {
      devSourcemap: isDev,
    },
    esbuild: {
      sourcemap: isDev,
    },
    optimizeDeps: {
      esbuildOptions: {
        sourcemap: isDev,
      },
    },
  }
})


