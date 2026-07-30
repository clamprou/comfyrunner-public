const { app, BrowserWindow, ipcMain, dialog, Menu, Tray, nativeImage, shell, Notification } = require('electron')
const path = require('path')
const { existsSync, createWriteStream } = require('fs')
const { getIsDev } = require('./lib/utils.cjs')
const { startWorkflowServer, stopPython } = require('./servers/python.cjs')

let tray = null
let isQuitting = false

let autoUpdater = null
try {
  autoUpdater = require('electron-updater').autoUpdater
} catch (_) {
  // electron-updater may be missing in some packaged builds; app still runs
}

const { registerWindowHandlers } = require('./ipc/window.cjs')
const { registerDialogHandlers } = require('./ipc/dialog.cjs')
const { registerShellHandlers } = require('./ipc/shell.cjs')
const { registerStripeHandlers } = require('./ipc/stripe.cjs')
const { setupDeepLinks } = require('./protocol/deepLinks.cjs')

let mainWindow = null
const getMainWindow = () => mainWindow

let pendingUserIdResolve = null

function createWindow() {
  const appPath = app.getAppPath()
  const iconPath = path.join(__dirname, '..', 'comfyrunner.png')
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 800,
    minWidth: 800,
    minHeight: 600,
    frame: false,
    titleBarStyle: 'hidden',
    icon: existsSync(iconPath) ? iconPath : undefined,
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  })

  // On Windows: close button hides to tray instead of quitting
  if (process.platform === 'win32') {
    mainWindow.on('close', (e) => {
      if (!isQuitting) {
        e.preventDefault()
        mainWindow.hide()
      }
    })
  }

  const devServerPort = process.env.VITE_DEV_SERVER_PORT || '5173'
  if (getIsDev()) {
    mainWindow.webContents.on('did-frame-finish-load', () => {
      if (process.env.ELECTRON_ENABLE_LOGGING) {
        console.log('Renderer process ready for debugging')
      }
    })

    mainWindow.loadURL(`http://localhost:${devServerPort}`)
    if (!process.env.VSCODE_INSPECTOR_OPTIONS && !process.env.VSCODE_CWD) {
      setTimeout(() => {
        if (mainWindow && !mainWindow.webContents.isDevToolsOpened()) {
          mainWindow.webContents.openDevTools({ mode: 'detach' })
        }
      }, 1000)
    }

    mainWindow.webContents.on('before-input-event', (_event, input) => {
      if (
        input.key === 'F12' ||
        (input.control && input.shift && input.key.toLowerCase() === 'i') ||
        (input.meta && input.alt && input.key.toLowerCase() === 'i')
      ) {
        if (mainWindow.webContents.isDevToolsOpened()) {
          mainWindow.webContents.closeDevTools()
        } else {
          mainWindow.webContents.openDevTools({ mode: 'detach' })
        }
      }
    })
  } else {
    // Packaged: dist is inside app.asar next to electron/; getAppPath() is the exe dir, not asar root
    const distIndexPath = path.join(__dirname, '..', 'dist', 'index.html')
    if (!existsSync(distIndexPath)) {
      dialog.showErrorBox(
        'Renderer build missing',
        'Could not find dist/index.html. Run "npm run dev" for development or "npm run build" to create production assets.'
      )
      app.quit()
      return
    }
    mainWindow.loadFile(distIndexPath)
  }
}

const { handleProtocolUrl } = setupDeepLinks({ createWindow, getMainWindow, getIsDev })

function showMainWindow() {
  const win = getMainWindow()
  if (win) {
    win.show()
    win.focus()
  }
}

const WORKFLOW_SERVER_URL = 'http://127.0.0.1:8000'

async function quitApp() {
  isQuitting = true
  const win = getMainWindow()
  let userId = null
  if (win && !win.isDestroyed()) {
    pendingUserIdResolve = null
    const userIdPromise = new Promise((resolve) => { pendingUserIdResolve = resolve })
    win.webContents.send('app:requestUserId')
    userId = await Promise.race([
      userIdPromise,
      new Promise((r) => setTimeout(() => r(null), 2500))
    ])
  }
  if (userId) {
    try {
      const res = await fetch(`${WORKFLOW_SERVER_URL}/workflows/deactivate-all`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-User-Id': userId }
      })
      if (!res.ok) {
        console.warn('Deactivate-all response:', res.status)
      }
    } catch (e) {
      console.warn('Deactivate-all before quit:', e?.message || e)
    }
  }
  if (!getIsDev()) {
    stopPython()
  }
  app.quit()
}

function setupTray() {
  if (process.platform !== 'win32') return
  const iconPath = path.join(__dirname, '..', 'comfyrunner.png')
  if (!existsSync(iconPath)) return
  const img = nativeImage.createFromPath(iconPath)
  if (img.isEmpty()) return
  const trayIcon = img.resize({ width: 32, height: 32 })
  tray = new Tray(trayIcon)
  tray.setToolTip('ComfyRunner')
  tray.on('click', () => showMainWindow())
  const contextMenu = Menu.buildFromTemplate([
    { label: 'Open App', click: () => showMainWindow() },
    { type: 'separator' },
    { label: 'Exit', click: () => quitApp() },
  ])
  tray.setContextMenu(contextMenu)
}

function setupAutoUpdater() {
  if (!autoUpdater || getIsDev()) return
  autoUpdater.autoDownload = true
  autoUpdater.autoInstallOnAppQuit = true
  // Self-signed certs are not trusted by Windows during update verification; skip so updates can install.
  autoUpdater.verifyUpdateCodeSignature = false

  const userData = app.getPath('userData')
  const logPath = path.join(userData, 'app-updater.log')
  let logStream
  try {
    logStream = createWriteStream(logPath, { flags: 'a' })
  } catch (_) {
    logStream = null
  }

  function log (msg) {
    const line = `[${new Date().toISOString()}] ${msg}\n`
    if (logStream && logStream.writable) logStream.write(line)
    console.log(msg)
  }

  const send = (channel, ...args) => getMainWindow()?.webContents?.send(channel, ...args)

  autoUpdater.on('checking-for-update', () => {
    log('[updater] Checking for updates...')
    send('updater:checking')
  })
  autoUpdater.on('update-available', (info) => {
    const version = info?.version ?? 'unknown'
    log(`[updater] Update available: ${version}`)
    send('updater:available', version)
    if (Notification.isSupported()) {
      new Notification({
        title: 'ComfyRunner update available',
        body: `Version ${version} is downloading. You'll be notified when it's ready to install.`
      }).show()
    }
  })
  autoUpdater.on('update-not-available', (info) => {
    log(`[updater] No update available. Current: ${info?.version ?? 'unknown'}`)
    send('updater:not-available')
  })
  autoUpdater.on('update-downloaded', (info) => {
    const version = info?.version ?? 'unknown'
    log(`[updater] Update downloaded. Restart to install: ${version}`)
    send('updater:downloaded', version)
    if (Notification.isSupported()) {
      new Notification({
        title: 'ComfyRunner update ready',
        body: `Version ${version} is ready. Open the app and click "Restart now" to install, or it will install when you quit.`
      }).show()
    }
  })
  autoUpdater.on('download-progress', (progress) => {
    log(`[updater] Download progress: ${progress.percent?.toFixed(1) ?? 0}% (${progress.transferred ?? 0} / ${progress.total ?? '?'} bytes)`)
  })
  autoUpdater.on('error', (err) => {
    const msg = err?.message ?? String(err)
    const stack = err?.stack ?? ''
    log(`[updater] Error: ${msg}`)
    if (stack) log(stack)
    send('updater:error', msg)
  })

  ipcMain.handle('app:checkForUpdates', () => {
    if (!autoUpdater || getIsDev()) return Promise.resolve(null)
    log('[updater] Manual check for updates triggered')
    return autoUpdater.checkForUpdates().catch((err) => {
      const msg = err?.message ?? String(err)
      const stack = err?.stack ?? ''
      log(`[updater] Check failed: ${msg}`)
      if (stack) log(stack)
      send('updater:error', msg)
      return null
    })
  })

  function doCheckForUpdates() {
  autoUpdater.checkForUpdatesAndNotify().catch(() => {})
}
doCheckForUpdates()
  // Check again every 4 hours so the user doesn't have to restart to see new releases
  const FOUR_HOURS_MS = 4 * 60 * 60 * 1000
  setInterval(doCheckForUpdates, FOUR_HOURS_MS)
}

function registerAppHandlers() {
  const userData = app.getPath('userData')
  ipcMain.handle('app:getUpdaterLogPath', () => path.join(userData, 'app-updater.log'))
  ipcMain.handle('app:getAppLogFolder', () => userData)
  ipcMain.handle('app:openLogFolder', () => shell.openPath(userData))
  ipcMain.handle('app:provideUserId', (_e, userId) => {
    if (typeof pendingUserIdResolve === 'function') {
      pendingUserIdResolve(userId ?? null)
      pendingUserIdResolve = null
    }
  })
  ipcMain.handle('app:quitAndInstall', () => {
    if (!autoUpdater || getIsDev()) return
    autoUpdater.quitAndInstall(false, true)
  })
}

app.whenReady().then(async () => {
  await startWorkflowServer()
  if (!getIsDev()) {
    setupAutoUpdater()
  }
  createWindow()
  setupTray()
  Menu.setApplicationMenu(null)

  ipcMain.handle('app:getVersion', () => app.getVersion())
  registerAppHandlers()
  registerWindowHandlers(getMainWindow)
  registerDialogHandlers(getMainWindow)
  registerShellHandlers()
  registerStripeHandlers(getMainWindow)

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow()
  })

  if (process.platform === 'darwin') {
    app.on('open-url', (event, url) => {
      event.preventDefault()
      handleProtocolUrl(url)
    })
  }

  if (process.env.PROTOCOL_URL) {
    handleProtocolUrl(process.env.PROTOCOL_URL)
    delete process.env.PROTOCOL_URL
  }
})

app.on('window-all-closed', () => {
  // Windows: keep app running in tray; don't quit. macOS: keep running (no quit). Linux: quit.
  if (process.platform === 'linux') {
    app.quit()
  }
})

app.on('before-quit', () => {
  stopPython()
})
