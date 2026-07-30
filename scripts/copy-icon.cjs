const fs = require('fs')
const path = require('path')

const root = path.resolve(__dirname, '..')
const icon = path.join(root, 'comfyrunner.png')

if (!fs.existsSync(icon)) {
  process.exit(0)
}

const dirs = [
  path.join(root, 'public'),
  path.join(root, 'comfyrunner-web', 'public'),
]

for (const dir of dirs) {
  fs.mkdirSync(dir, { recursive: true })
  fs.copyFileSync(icon, path.join(dir, 'comfyrunner.png'))
}
