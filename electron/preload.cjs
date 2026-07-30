const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('electronAPI', {
  getVersion: () => ipcRenderer.invoke('app:getVersion'),
  getUpdaterLogPath: () => ipcRenderer.invoke('app:getUpdaterLogPath'),
  getAppLogFolder: () => ipcRenderer.invoke('app:getAppLogFolder'),
  openLogFolder: () => ipcRenderer.invoke('app:openLogFolder'),
  checkForUpdates: () => ipcRenderer.invoke('app:checkForUpdates'),
  quitAndInstall: () => ipcRenderer.invoke('app:quitAndInstall'),
  onRequestUserId: (callback) => {
    const handler = () => callback()
    ipcRenderer.on('app:requestUserId', handler)
    return () => ipcRenderer.removeListener('app:requestUserId', handler)
  },
  sendUserIdToMain: (userId) => ipcRenderer.invoke('app:provideUserId', userId),
  onUpdateChecking: (cb) => { ipcRenderer.on('updater:checking', () => cb()) },
  onUpdateAvailable: (cb) => { ipcRenderer.on('updater:available', (_e, version) => cb(version)) },
  onUpdateNotAvailable: (cb) => { ipcRenderer.on('updater:not-available', () => cb()) },
  onUpdateDownloaded: (cb) => { ipcRenderer.on('updater:downloaded', (_e, version) => cb(version)) },
  onUpdateError: (cb) => { ipcRenderer.on('updater:error', (_e, message) => cb(message)) },
  minimizeWindow: () => ipcRenderer.invoke('window:minimize'),
  restoreWindow: () => ipcRenderer.invoke('window:restore'),
  maximizeWindow: () => ipcRenderer.invoke('window:maximize'),
  isMaximized: () => ipcRenderer.invoke('window:isMaximized'),
  closeWindow: () => ipcRenderer.invoke('window:close'),
  selectFolder: () => ipcRenderer.invoke('dialog:selectFolder'),
  validateComfyUIFolder: (folderPath) => ipcRenderer.invoke('comfyui:validateFolder', folderPath),
  openExternal: (url) => ipcRenderer.invoke('shell:openExternal', url),
  openStripeCheckout: (url) => ipcRenderer.invoke('stripe:openCheckout', url),
  onStripeCheckoutSuccess: (callback) => {
    ipcRenderer.on('stripe:checkout-success', (event, url) => callback(url))
  },
  onStripeCheckoutCancelled: (callback) => {
    ipcRenderer.on('stripe:checkout-cancelled', () => callback())
  },
  onStripeCheckoutClosed: (callback) => {
    ipcRenderer.on('stripe:checkout-closed', () => callback())
  },
  removeStripeListeners: () => {
    ipcRenderer.removeAllListeners('stripe:checkout-success')
    ipcRenderer.removeAllListeners('stripe:checkout-cancelled')
    ipcRenderer.removeAllListeners('stripe:checkout-closed')
  }
})


