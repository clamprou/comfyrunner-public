/**
 * Dialog IPC handlers (folder selection, ComfyUI validation)
 */

const path = require('path')
const { existsSync, statSync } = require('fs')
const { ipcMain, dialog } = require('electron')

function registerDialogHandlers(getMainWindow) {
  ipcMain.handle('dialog:selectFolder', async () => {
    const win = getMainWindow()
    const result = await dialog.showOpenDialog(win, {
      properties: ['openDirectory'],
      title: 'Select ComfyUI Folder',
      buttonLabel: 'Select Folder',
    })
    return result
  })

  ipcMain.handle('comfyui:validateFolder', async (_event, folderPath) => {
    try {
      if (!folderPath || typeof folderPath !== 'string') {
        return {
          isValid: false,
          missingItems: ['Invalid folder path'],
          message: 'Invalid folder path provided',
        }
      }

      if (!existsSync(folderPath)) {
        return {
          isValid: false,
          missingItems: ['Folder does not exist'],
          message: 'Selected folder does not exist',
        }
      }

      const stats = statSync(folderPath)
      if (!stats.isDirectory()) {
        return {
          isValid: false,
          missingItems: ['Not a directory'],
          message: 'Selected path is not a directory',
        }
      }

      const comfyUIPath = path.join(folderPath, 'ComfyUI')
      const mainPyPath = path.join(comfyUIPath, 'main.py')

      if (!existsSync(comfyUIPath)) {
        return {
          isValid: false,
          missingItems: ['ComfyUI folder'],
          message: 'ComfyUI folder not found in selected directory',
        }
      }

      if (!existsSync(mainPyPath)) {
        return {
          isValid: false,
          missingItems: ['main.py'],
          message: 'main.py file not found in ComfyUI folder',
        }
      }

      return {
        isValid: true,
        missingItems: [],
        message: 'ComfyUI folder validation passed',
      }
    } catch (error) {
      console.error('Error validating ComfyUI folder:', error)
      return {
        isValid: false,
        missingItems: ['Validation error'],
        message: `Error validating ComfyUI folder: ${error.message}`,
      }
    }
  })
}

module.exports = { registerDialogHandlers }
