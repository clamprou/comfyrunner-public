/**
 * Window control IPC handlers (minimize, maximize, close, etc.)
 */

const { ipcMain } = require('electron')

function registerWindowHandlers(getMainWindow) {
  ipcMain.handle('window:minimize', () => {
    const win = getMainWindow()
    if (win) win.minimize()
  })

  ipcMain.handle('window:restore', () => {
    const win = getMainWindow()
    if (win) {
      if (win.isMaximized()) {
        win.unmaximize()
      } else {
        win.maximize()
      }
    }
  })

  ipcMain.handle('window:maximize', () => {
    const win = getMainWindow()
    if (win) win.maximize()
  })

  ipcMain.handle('window:isMaximized', () => {
    const win = getMainWindow()
    return win ? win.isMaximized() : false
  })

  ipcMain.handle('window:close', () => {
    const win = getMainWindow()
    if (win) win.close()
  })
}

module.exports = { registerWindowHandlers }
