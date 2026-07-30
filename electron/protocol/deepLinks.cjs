/**
 * Deep link / protocol URL handling (comfyrunner://)
 */

const path = require('path')
const { app } = require('electron')

const PROTOCOL_NAME = 'comfyrunner'

function setupDeepLinks({ createWindow, getMainWindow, getIsDev }) {
  function handleProtocolUrl(url) {
    if (!url || !url.startsWith(`${PROTOCOL_NAME}://`)) {
      return
    }

    const urlWithoutProtocol = url.replace(/^comfyrunner:\/\//, '')
    const [pathPart, queryPart] = urlWithoutProtocol.split('?')
    const queryString = queryPart ? `?${queryPart}` : ''

    const mainWindow = getMainWindow()
    if (!mainWindow) {
      createWindow()
    } else {
      if (mainWindow.isMinimized()) mainWindow.restore()
      mainWindow.focus()
    }

    const navigateToRoute = (routePath) => {
      setTimeout(() => {
        const win = getMainWindow()
        if (!win) return
        if (getIsDev()) {
          const port = process.env.VITE_DEV_SERVER_PORT || '5173'
          win.loadURL(`http://localhost:${port}${routePath}${queryString}`)
        } else {
          const escaped = (queryString || '')
            .replace(/'/g, "\\'")
            .replace(/\n/g, '\\n')
            .replace(/\r/g, '\\r')
          win.webContents.executeJavaScript(`
            window.location.hash = '${routePath}${escaped}';
            window.dispatchEvent(new PopStateEvent('popstate'));
          `)
        }
      }, 100)
    }

    if (pathPart === 'email-confirmation') {
      navigateToRoute('/email-confirmation')
      return
    }

    if (pathPart === 'google-oauth-callback' || pathPart === 'auth') {
      navigateToRoute('/google-oauth-callback')
      return
    }
  }

  if (process.defaultApp) {
    if (process.argv.length >= 2) {
      app.setAsDefaultProtocolClient(PROTOCOL_NAME, process.execPath, [
        path.resolve(process.argv[1]),
      ])
    }
  } else {
    app.setAsDefaultProtocolClient(PROTOCOL_NAME)
  }

  const gotTheLock = app.requestSingleInstanceLock()
  if (!gotTheLock) {
    app.quit()
    return { handleProtocolUrl }
  }

  app.on('second-instance', (_event, commandLine) => {
    const win = getMainWindow()
    if (win) {
      if (win.isMinimized()) win.restore()
      win.focus()
    }
    const url = commandLine.find((arg) => arg.startsWith(`${PROTOCOL_NAME}://`))
    if (url) handleProtocolUrl(url)
  })

  const protocolUrl = process.argv.find((arg) => arg.startsWith(`${PROTOCOL_NAME}://`))
  if (protocolUrl) {
    process.env.PROTOCOL_URL = protocolUrl
  }

  return { handleProtocolUrl }
}

module.exports = { setupDeepLinks }
