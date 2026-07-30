/**
 * Shell IPC handlers (open external URLs)
 */

const { ipcMain, shell } = require('electron')

function registerShellHandlers() {
  ipcMain.handle('shell:openExternal', async (_event, url) => {
    try {
      const parsed = new URL(String(url))
      const protocol = parsed.protocol.toLowerCase()
      if (protocol === 'https:') {
        await shell.openExternal(parsed.toString())
        return { success: true }
      }
      if (
        protocol === 'http:' &&
        (parsed.hostname === '127.0.0.1' || parsed.hostname === 'localhost')
      ) {
        await shell.openExternal(parsed.toString())
        return { success: true }
      }
      throw new Error(`Blocked external URL: ${parsed.toString()}`)
    } catch (error) {
      console.error('Error opening external URL:', error)
      return { success: false, error: error.message }
    }
  })
}

module.exports = { registerShellHandlers }
