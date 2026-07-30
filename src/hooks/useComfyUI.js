/**
 * useComfyUI
 *
 * Connection status and test-connection for the workflow server (ComfyUI).
 */

import { useState, useCallback, useEffect } from 'react'
import { WORKFLOW_BASE_URL } from '../config/workflowServer.js'

export function useComfyUI() {
  const [isComfyUIConnected, setIsComfyUIConnected] = useState(false)
  const [showConnectionModal, setShowConnectionModal] = useState(false)
  const [isCheckingConnection, setIsCheckingConnection] = useState(true)

  const checkConnection = useCallback(async () => {
    try {
      const res = await fetch(`${WORKFLOW_BASE_URL}/comfyui/test-connection`)
      const data = await res.json()
      if (data.success) {
        setIsComfyUIConnected(true)
        setShowConnectionModal(false)
      } else {
        setIsComfyUIConnected(false)
        setShowConnectionModal(true)
      }
    } catch (e) {
      console.error('ComfyUI connection check failed:', e)
      setIsComfyUIConnected(false)
      setShowConnectionModal(true)
    } finally {
      setIsCheckingConnection(false)
    }
  }, [])

  const markConnectionSuccess = useCallback(() => {
    setIsComfyUIConnected(true)
    setShowConnectionModal(false)
  }, [])

  useEffect(() => {
    checkConnection()
  }, [checkConnection])

  return {
    isComfyUIConnected,
    showConnectionModal,
    isCheckingConnection,
    checkConnection,
    markConnectionSuccess,
  }
}
