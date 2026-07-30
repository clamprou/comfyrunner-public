/**
 * Writes dist/api-base-url.txt from VITE_API_BASE_URL (.env.production or env)
 * so the packaged Electron app can pass the remote API URL to the workflow-server.
 * Run after vite build so dist/ exists.
 */

const fs = require('fs')
const path = require('path')

const root = path.resolve(__dirname, '..')
const distDir = path.join(root, 'dist')
const outFile = path.join(distDir, 'api-base-url.txt')
const internalTokenOut = path.join(distDir, 'internal-service-token.txt')

let apiBaseUrl = process.env.VITE_API_BASE_URL || ''
let internalServiceToken = (process.env.AI_API_INTERNAL_TOKEN || '').trim()

if (!apiBaseUrl) {
  const envProd = path.join(root, '.env.production')
  if (fs.existsSync(envProd)) {
    const content = fs.readFileSync(envProd, 'utf8')
    for (const line of content.split('\n')) {
      const trimmed = line.trim()
      if (trimmed && !trimmed.startsWith('#') && trimmed.includes('=')) {
        const idx = trimmed.indexOf('=')
        const key = trimmed.slice(0, idx).trim()
        const value = trimmed.slice(idx + 1).trim().replace(/^["']|["']$/g, '')
        if (key === 'VITE_API_BASE_URL') {
          apiBaseUrl = value
        }
        if (key === 'AI_API_INTERNAL_TOKEN' && value && !internalServiceToken) {
          internalServiceToken = value.trim()
        }
      }
    }
  }
}

if (!apiBaseUrl) {
  apiBaseUrl = 'http://localhost:8001'
}

if (!fs.existsSync(distDir)) {
  fs.mkdirSync(distDir, { recursive: true })
}
fs.writeFileSync(outFile, apiBaseUrl.trim(), 'utf8')
console.log('Wrote', outFile, '->', apiBaseUrl)

if (internalServiceToken) {
  fs.writeFileSync(internalTokenOut, internalServiceToken, 'utf8')
  console.log('Wrote', internalTokenOut, '(AI_API_INTERNAL_TOKEN present)')
} else if (fs.existsSync(internalTokenOut)) {
  try {
    fs.unlinkSync(internalTokenOut)
    console.log('Removed stale', internalTokenOut)
  } catch (_) {}
} else {
  console.log(
    'Skip',
    internalTokenOut,
    '(set AI_API_INTERNAL_TOKEN in env or .env.production for desktop YouTube upload to prod API)',
  )
}
