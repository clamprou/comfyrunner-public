/**
 * Workflow polling utilities
 *
 * Shared logic for polling workflow status and fetching result file URL.
 */

import { WORKFLOW_BASE_URL } from '../config/workflowServer.js'

const DEFAULT_POLL_INTERVAL_MS = 2000
// Match server WORKFLOW_COMPLETION_TIMEOUT_SECONDS (24h) so long ComfyUI runs are not aborted client-side.
const DEFAULT_TIMEOUT_MS = 86400000

/**
 * Poll workflow status until completed or error.
 *
 * @param {string} promptId - Workflow prompt ID
 * @param {string} comfyuiUrl - ComfyUI server URL
 * @param {() => { comfyuiPath?: string }} getSettings - Settings getter
 * @param {{ timeoutMs?: number, onStatus?: (message: string, progress?: number) => void, signal?: AbortSignal }} [options]
 * @returns {Promise<{ success: boolean, fileUrl: string }>}
 */
export async function pollWorkflowUntilComplete(promptId, comfyuiUrl, getSettings, options = {}) {
  const {
    timeoutMs = DEFAULT_TIMEOUT_MS,
    onStatus,
    signal,
  } = options

  let pollIntervalId = null
  let timeoutId = null

  let rejectFn = null

  const clear = () => {
    if (pollIntervalId) {
      clearInterval(pollIntervalId)
      pollIntervalId = null
    }
    if (timeoutId) {
      clearTimeout(timeoutId)
      timeoutId = null
    }
  }

  if (signal?.aborted) {
    throw new DOMException('Aborted', 'AbortError')
  }

  return new Promise((resolve, reject) => {
    rejectFn = reject

    const onAbort = () => {
      clear()
      if (rejectFn) {
        rejectFn(new DOMException('Aborted', 'AbortError'))
        rejectFn = null
      }
      signal.removeEventListener('abort', onAbort)
    }
    if (signal) {
      signal.addEventListener('abort', onAbort)
    }

    pollIntervalId = setInterval(async () => {
      try {
        if (signal?.aborted) {
          clear()
          if (rejectFn) rejectFn(new DOMException('Aborted', 'AbortError'))
          if (signal) signal.removeEventListener('abort', onAbort)
          return
        }

        const statusRes = await fetch(
          `${WORKFLOW_BASE_URL}/status/${promptId}?comfyui_url=${encodeURIComponent(comfyuiUrl)}`
        )
        const statusData = await statusRes.json()

        if (!statusData.success) {
          clear()
          if (signal) signal.removeEventListener('abort', onAbort)
          reject(new Error(statusData.message || 'Status check failed'))
          return
        }

        if (typeof onStatus === 'function') {
          onStatus(statusData.message || '', statusData.progress)
        }

        if (statusData.status === 'completed') {
          clear()
          if (signal) signal.removeEventListener('abort', onAbort)
          const settings = getSettings()
          const comfyuiPath = settings?.comfyuiPath || null
          let resultUrl = `${WORKFLOW_BASE_URL}/result/${promptId}?comfyui_url=${encodeURIComponent(comfyuiUrl)}`
          if (comfyuiPath) {
            resultUrl += `&comfyui_path=${encodeURIComponent(comfyuiPath)}`
          }

          const resultRes = await fetch(resultUrl)
          const resultData = await resultRes.json()

          if (!resultData.success) {
            clear()
            if (signal) signal.removeEventListener('abort', onAbort)
            reject(new Error(resultData.message || resultData.error || 'Failed to get result'))
            return
          }
          rejectFn = null

          const fileUrl = `${WORKFLOW_BASE_URL}/comfyui-file?filename=${encodeURIComponent(resultData.filename)}&subfolder=${encodeURIComponent(resultData.subfolder || '')}&comfyui_path=${encodeURIComponent(comfyuiPath || '')}`
          resolve({ success: true, fileUrl })
          return
        }

        if (statusData.status === 'error') {
          clear()
          if (signal) signal.removeEventListener('abort', onAbort)
          reject(new Error(statusData.message || 'Generation error'))
          return
        }
      } catch (e) {
        clear()
        if (signal) signal.removeEventListener('abort', onAbort)
        reject(e)
      }
    }, DEFAULT_POLL_INTERVAL_MS)

    timeoutId = setTimeout(() => {
      clear()
      if (signal) signal.removeEventListener('abort', onAbort)
      reject(new Error('Generation timed out'))
    }, timeoutMs)
  })
}
