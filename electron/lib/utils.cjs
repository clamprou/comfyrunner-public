/**
 * Shared Electron main-process helpers
 */

const { app } = require('electron')

function getIsDev() {
  return process.env.VITE_DEV_SERVER_PORT !== undefined || !app.isPackaged
}

function getAppBasePath() {
  // In dev, process.cwd() can drift (e.g. System32 on Windows shell launches).
  // app.getAppPath() is stable and points to the project root.
  return app.isPackaged ? process.resourcesPath : app.getAppPath()
}

module.exports = { getIsDev, getAppBasePath }
