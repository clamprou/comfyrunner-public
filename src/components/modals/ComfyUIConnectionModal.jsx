import React, { useState } from 'react'
import { AlertCircle, CheckCircle, FolderOpen, Loader2, Server, Settings } from 'lucide-react'
import { WORKFLOW_BASE_URL } from '../../config/workflowServer.js'

export default function ComfyUIConnectionModal({ isOpen, folderNotSet, onConnectionSuccess, onOpenSettings }) {
  const [isTesting, setIsTesting] = useState(false)
  const [testResult, setTestResult] = useState(null)
  const [errorMessage, setErrorMessage] = useState(null)

  if (!isOpen) return null

  const isFolderNotSet = folderNotSet === true

  const handleTestConnection = async () => {
    setIsTesting(true)
    setTestResult(null)
    setErrorMessage(null)

    try {
      const response = await fetch(`${WORKFLOW_BASE_URL}/comfyui/test-connection`)
      
      // Check if response is OK (status 200-299)
      if (!response.ok) {
        throw new Error(`Server returned status ${response.status}: ${response.statusText}`)
      }
      
      // Try to parse JSON response
      let data
      try {
        data = await response.json()
      } catch (jsonError) {
        throw new Error(`Invalid response from server. The workflow server may not be running correctly.`)
      }

      if (data.success) {
        setTestResult({
          success: true,
          message: data.message || 'ComfyUI connection successful!'
        })
      } else {
        // Use user-friendly message from backend
        // Only show technical error details if it's not a simple "not running" case
        const isComfyUIOffline = data.isComfyUIOffline === true
        const userMessage = data.message || 'Failed to connect to ComfyUI'
        
        setTestResult({
          success: false,
          message: userMessage
        })
        
        // Only show technical error if it's not a simple connection refused error
        // This keeps the UI clean for common "not running" cases
        if (!isComfyUIOffline && data.error) {
          setErrorMessage(data.error)
        } else {
          setErrorMessage(null) // Clear error message for simple "not running" cases
        }
      }
    } catch (error) {
      // Determine if it's a network error (server not running) or other error
      const isNetworkError = error.message?.includes('Failed to fetch') || 
                            error.message?.includes('NetworkError') ||
                            error.message?.includes('ERR_CONNECTION_REFUSED') ||
                            error.name === 'TypeError';
      
      setTestResult({
        success: false,
        message: isNetworkError 
          ? 'Workflow server is not running. Please ensure the workflow server is started.'
          : 'Failed to test connection'
      })
      setErrorMessage(
        isNetworkError
          ? `Cannot connect to workflow server at ${WORKFLOW_BASE_URL}. Make sure the workflow server is running.`
          : (error.message || 'Unknown error occurred')
      )
    } finally {
      setIsTesting(false)
    }
  }

  const handleClose = () => {
    if (testResult && testResult.success) {
      onConnectionSuccess()
    }
  }

  const handleOpenSettings = () => {
    if (onOpenSettings) {
      onOpenSettings()
    }
  }

  return (
    <div 
      className="fixed top-12 left-0 right-0 bottom-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-[9999]"
      style={{ pointerEvents: 'auto' }}
    >
      <div 
        className="bg-gray-900 border border-gray-800 rounded-xl p-6 w-full max-w-md mx-4 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className={`p-2 rounded-lg ${isFolderNotSet ? 'bg-amber-900/20' : 'bg-red-900/20'}`}>
              {isFolderNotSet ? (
                <FolderOpen className="h-6 w-6 text-amber-400" />
              ) : (
                <Server className="h-6 w-6 text-red-400" />
              )}
            </div>
            <h3 className="text-lg font-semibold text-gray-200">
              {isFolderNotSet ? 'ComfyUI Folder Required' : 'ComfyUI Connection Required'}
            </h3>
          </div>
        </div>

        {/* Content */}
        <div className="space-y-4">
          {isFolderNotSet ? (
            <>
              <p className="text-sm text-gray-300">
                The ComfyUI folder is not configured. You must set the ComfyUI folder in Settings before running any workflows or manual generations (Text to Image, Image to Video, Text to Video).
              </p>
              <p className="text-sm text-gray-400">
                Go to Settings → ComfyUI Integration → click &quot;Select ComfyUI Folder&quot; and choose the folder that contains your ComfyUI installation.
              </p>
            </>
          ) : (
            <>
              <p className="text-sm text-gray-300">
                The application requires a connection to ComfyUI server to function. Please ensure ComfyUI is running and click &quot;Test Connection&quot; to verify.
              </p>

              {/* Test Result Display */}
              {testResult && (
                <div className={`p-4 rounded-lg border ${
                  testResult.success 
                    ? 'bg-green-900/20 border-green-600/30' 
                    : 'bg-red-900/20 border-red-600/30'
                }`}>
                  <div className="flex items-center gap-3">
                    {testResult.success ? (
                      <CheckCircle className="h-5 w-5 text-green-400 flex-shrink-0" />
                    ) : (
                      <AlertCircle className="h-5 w-5 text-red-400 flex-shrink-0" />
                    )}
                    <p className={`text-sm font-medium ${
                      testResult.success ? 'text-green-300' : 'text-red-300'
                    }`}>
                      {testResult.message}
                    </p>
                  </div>
                  {errorMessage && !testResult.success && (
                    <p className="text-xs text-red-400 mt-2 ml-8">
                      {errorMessage}
                    </p>
                  )}
                </div>
              )}

              {/* Instructions */}
              <div className="bg-gray-800 rounded-lg p-3 border border-gray-700">
                <p className="text-xs text-gray-400 mb-2">To start ComfyUI:</p>
                <ol className="text-xs text-gray-300 space-y-1 list-decimal list-inside">
                  <li>Open a terminal/command prompt</li>
                  <li>Navigate to your ComfyUI directory</li>
                  <li>Start ComfyUI either by running the script file or with python: <code className="bg-gray-900 px-1 rounded">python main.py</code></li>
                  <li>Wait for the server to start (usually on port 8188)</li>
                </ol>
              </div>
            </>
          )}

          {/* Actions */}
          <div className="flex items-center justify-between pt-2">
            <button
              type="button"
              onClick={handleOpenSettings}
              className={`flex items-center gap-2 px-4 py-2 text-sm rounded-lg transition-colors ${
                isFolderNotSet
                  ? 'bg-amber-600 hover:bg-amber-500 text-gray-200'
                  : 'bg-gray-700 hover:bg-gray-600 text-gray-200'
              }`}
            >
              <Settings className="h-4 w-4" />
              {isFolderNotSet ? 'Open Settings' : 'Settings'}
            </button>
            
            {!isFolderNotSet && (
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  onClick={handleTestConnection}
                  disabled={isTesting || (testResult && testResult.success)}
                  className="flex items-center gap-2 px-4 py-2 text-sm bg-blue-700 hover:bg-blue-600 disabled:bg-gray-700 disabled:text-gray-500 text-gray-200 rounded-lg transition-colors"
                >
                  {isTesting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Testing...
                    </>
                  ) : (
                    <>
                      <Server className="h-4 w-4" />
                      Test Connection
                    </>
                  )}
                </button>
                
                {testResult && testResult.success && (
                  <button
                    type="button"
                    onClick={handleClose}
                    className="px-4 py-2 text-sm bg-green-700 hover:bg-green-600 text-gray-200 rounded-lg transition-colors"
                  >
                    Close
                  </button>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
