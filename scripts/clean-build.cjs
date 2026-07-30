/**
 * Removes previous build outputs so each build starts fresh.
 * Prevents installer size from growing when old dist artifacts accumulate.
 */

const fs = require('fs')
const path = require('path')

const root = path.join(__dirname, '..')
const dirs = ['dist', path.join('workflow-server', 'dist')]

for (const d of dirs) {
  const full = path.join(root, d)
  if (fs.existsSync(full)) {
    fs.rmSync(full, { recursive: true })
    console.log('Removed:', full)
  }
}
