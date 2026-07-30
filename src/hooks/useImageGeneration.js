/**
 * useImageGeneration
 *
 * Custom hook for managing image generation state and logic.
 * Uses shared workflow polling util.
 */

import React, { useState, useCallback, useRef, useEffect } from 'react'
import { WORKFLOW_BASE_URL } from '../config/workflowServer.js'
import { pollWorkflowUntilComplete } from '../utils/workflowPolling.js'

export function useImageGeneration(getSettings) {
  const [isGenerating, setIsGenerating] = useState(false)
  const [imageUrl, setImageUrl] = useState('')
  const [promptId, setPromptId] = useState(null)
  const [statusMessage, setStatusMessage] = useState('')
  const [showComfyUIError, setShowComfyUIError] = useState(false)
  const abortRef = useRef(null)

  const startGeneration = useCallback(
    async (prompt, negativePrompt, workflowFile, imageWidth, imageHeight, numSteps, cfgScale, seed) => {
      if (!prompt.trim() || !workflowFile) return

      const settings = getSettings()
      if (!settings.comfyuiPath) {
        alert(
          'Please configure ComfyUI path in Settings first. Go to Settings and click "Select ComfyUI Folder".'
        )
        return
      }

      if (abortRef.current) {
        abortRef.current.abort()
      }
      const controller = new AbortController()
      abortRef.current = controller

      setIsGenerating(true)
      setImageUrl('')
      setPromptId(null)
      setStatusMessage('Starting generation...')

      try {
        const formData = new FormData()
        const workflowBlob = new Blob([JSON.stringify(workflowFile.json)], {
          type: 'application/json',
        })
        formData.append('workflow_file', workflowBlob, workflowFile.fileName)
        formData.append('prompt', prompt.trim())
        if (negativePrompt.trim()) {
          formData.append('negative_prompt', negativePrompt.trim())
        }
        if (imageWidth.trim()) formData.append('width', imageWidth.trim())
        if (imageHeight.trim()) formData.append('height', imageHeight.trim())
        if (numSteps.trim()) formData.append('steps', numSteps.trim())
        if (cfgScale.trim()) formData.append('cfg_scale', cfgScale.trim())
        if (seed.trim()) formData.append('seed', seed.trim())

        const prefs = JSON.parse(localStorage.getItem('userPreferences') || '{}')
        const comfyuiUrl = prefs.comfyUiServer || 'http://127.0.0.1:8188'
        formData.append('comfyui_url', comfyuiUrl)

        const response = await fetch(`${WORKFLOW_BASE_URL}/generate_image`, {
          method: 'POST',
          body: formData,
        })
        const result = await response.json()

        if (!result.success) {
          if (result.isComfyUIOffline) {
            setShowComfyUIError(true)
          } else {
            alert(`Generation failed: ${result.message}`)
          }
          setIsGenerating(false)
          return
        }

        setPromptId(result.prompt_id)
        setStatusMessage('Generation started, checking status...')

        const { fileUrl } = await pollWorkflowUntilComplete(
          result.prompt_id,
          comfyuiUrl,
          getSettings,
          {
            signal: controller.signal,
            onStatus: (msg) => setStatusMessage(msg || 'Checking status...'),
          }
        )
        setImageUrl(fileUrl)
        setStatusMessage('Generation completed successfully!')
      } catch (e) {
        if (e?.name === 'AbortError') return
        if (e?.message === 'Generation timed out') {
          alert('Generation timed out')
        } else if (e?.message) {
          alert(e.message)
        } else {
          console.error('Error during generation:', e)
          alert('Error checking generation status')
        }
      } finally {
        abortRef.current = null
        setIsGenerating(false)
      }
    },
    [getSettings]
  )

  const handleDownload = useCallback(async () => {
    if (!imageUrl) return
    try {
      const res = await fetch(imageUrl)
      const blob = await res.blob()
      const objectUrl = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = objectUrl
      a.download = 'generated-image.png'
      document.body.appendChild(a)
      a.click()
      a.remove()
      URL.revokeObjectURL(objectUrl)
    } catch (e) {
      window.open(imageUrl, '_blank')
    }
  }, [imageUrl])

  useEffect(() => {
    return () => {
      if (abortRef.current) abortRef.current.abort()
    }
  }, [])

  return {
    isGenerating,
    imageUrl,
    promptId,
    statusMessage,
    showComfyUIError,
    setShowComfyUIError,
    startGeneration,
    handleDownload,
  }
}
