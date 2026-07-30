/**
 * useGeneration
 *
 * Generation polling logic. Exposes pollWorkflowUntilComplete for use by
 * useImageGeneration, ImageToVideo, TextToVideo, etc.
 */

import { useCallback, useRef } from 'react'
import { pollWorkflowUntilComplete as poll } from '../utils/workflowPolling.js'

export function useGeneration(getSettings) {
  const getSettingsRef = useRef(getSettings)
  getSettingsRef.current = getSettings

  const pollWorkflowUntilComplete = useCallback(
    (promptId, comfyuiUrl, options = {}) => {
      return poll(promptId, comfyuiUrl, () => getSettingsRef.current(), options)
    },
    []
  )

  return { pollWorkflowUntilComplete }
}
