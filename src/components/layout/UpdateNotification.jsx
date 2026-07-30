/**
 * In-app update banner (Electron only).
 * Listens for updater events and shows a banner when an update is available or ready,
 * with "Restart now" / "Later" so the user can install or dismiss.
 */

import React, { useState, useEffect } from 'react'
import { Download, RefreshCw, X } from 'lucide-react'

export default function UpdateNotification() {
  const [state, setState] = useState(null) // null | { status: 'available' | 'downloaded', version: string }
  const [dismissed, setDismissed] = useState(false)

  useEffect(() => {
    const api = window.electronAPI
    if (!api?.onUpdateAvailable || !api?.onUpdateDownloaded) return

    const onAvailable = (version) => {
      setDismissed(false)
      setState({ status: 'available', version: version || 'unknown' })
    }
    const onDownloaded = (version) => {
      setDismissed(false)
      setState({ status: 'downloaded', version: version || 'unknown' })
    }

    api.onUpdateAvailable(onAvailable)
    api.onUpdateDownloaded(onDownloaded)
  }, [])

  const handleRestartNow = () => {
    if (window.electronAPI?.quitAndInstall) {
      window.electronAPI.quitAndInstall()
    }
  }

  const handleLater = () => {
    setDismissed(true)
  }

  if (!state || dismissed) return null

  const isDownloaded = state.status === 'downloaded'

  return (
    <div
      className="flex items-center justify-between gap-4 px-4 py-3 bg-green-900/90 border-b border-green-700 text-green-100 text-sm"
      role="alert"
    >
      <div className="flex items-center gap-3 min-w-0">
        {isDownloaded ? (
          <RefreshCw className="h-5 w-5 text-green-400 shrink-0" aria-hidden />
        ) : (
          <Download className="h-5 w-5 text-green-400 shrink-0 animate-pulse" aria-hidden />
        )}
        <span className="truncate">
          {isDownloaded
            ? `Update v${state.version} is ready to install.`
            : `Update v${state.version} is downloading…`}
        </span>
      </div>
      <div className="flex items-center gap-2 shrink-0">
        {isDownloaded && (
          <>
            <button
              type="button"
              onClick={handleRestartNow}
              className="px-3 py-1.5 rounded-md bg-green-600 hover:bg-green-500 text-white font-medium transition-colors"
            >
              Restart now
            </button>
            <button
              type="button"
              onClick={handleLater}
              className="px-3 py-1.5 rounded-md text-green-200 hover:bg-green-800/50 transition-colors"
            >
              Later
            </button>
          </>
        )}
        {!isDownloaded && (
          <button
            type="button"
            onClick={handleLater}
            className="p-1.5 rounded-md text-green-300 hover:bg-green-800/50 transition-colors"
            title="Dismiss"
            aria-label="Dismiss"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>
    </div>
  )
}
