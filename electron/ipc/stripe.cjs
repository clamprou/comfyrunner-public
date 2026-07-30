/**
 * Stripe checkout IPC handlers
 */

const { ipcMain, BrowserWindow } = require('electron')

function registerStripeHandlers(getMainWindow) {
  ipcMain.handle('stripe:openCheckout', async (_event, url) => {
    try {
      const parsed = new URL(String(url))
      const hostname = parsed.hostname.toLowerCase()
      const isStripe =
        parsed.protocol.toLowerCase() === 'https:' &&
        (hostname === 'checkout.stripe.com' || hostname.endsWith('.stripe.com'))
      if (!isStripe) {
        throw new Error(`Blocked non-Stripe checkout URL: ${parsed.toString()}`)
      }

      const mainWindow = getMainWindow()
      const checkoutWindow = new BrowserWindow({
        width: 800,
        height: 900,
        parent: mainWindow,
        modal: false,
        webPreferences: {
          nodeIntegration: false,
          contextIsolation: true,
          sandbox: true,
        },
        title: 'Complete Your Subscription',
      })

      await checkoutWindow.loadURL(parsed.toString())

      checkoutWindow.on('closed', () => {
        if (mainWindow && !mainWindow.isDestroyed()) {
          mainWindow.webContents.send('stripe:checkout-closed')
        }
      })

      checkoutWindow.webContents.on('did-navigate', (_event, navigationUrl) => {
        if (navigationUrl.includes('session_id=')) {
          if (mainWindow && !mainWindow.isDestroyed()) {
            mainWindow.webContents.send('stripe:checkout-success', navigationUrl)
          }
          checkoutWindow.close()
        } else if (navigationUrl.includes('cancelled=true')) {
          if (mainWindow && !mainWindow.isDestroyed()) {
            mainWindow.webContents.send('stripe:checkout-cancelled')
          }
          checkoutWindow.close()
        }
      })

      return { success: true, windowId: checkoutWindow.id }
    } catch (error) {
      console.error('Error opening Stripe checkout window:', error)
      return { success: false, error: error.message }
    }
  })
}

module.exports = { registerStripeHandlers }
