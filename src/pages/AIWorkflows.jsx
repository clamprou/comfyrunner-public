import React, { useState, useEffect, useRef, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Bot, Workflow, Sparkles, Plus, Edit, Trash2, Clock, ChevronDown, ChevronUp, Timer, Power, PowerOff, Loader2, X, Zap, ImageIcon, Film, Repeat, PlayCircle, AlertCircle, Youtube, FolderOpen, History } from 'lucide-react'
import { useWorkflows } from '../hooks/useWorkflows.js'
import { useSettings } from '../hooks/useSettings.js'
import { ConfirmationModal, OutputFolderModal, SubscriptionModal, ErrorModal, WorkflowExecutionHistoryModal } from '../components/modals/index.js'
import { useAuth } from '../contexts/AuthContext.jsx'
import { WORKFLOW_BASE_URL } from '../config/workflowServer.js'
import { ROUTES, ROUTE_PATHS } from '../constants/routes.js'
import { getWorkflowType, isTextToImageWorkflow } from '../utils/workflowType.js'
import { fetchLlmProvider, isOwnLlmProvider } from '../utils/llmProvider.js'

const BACKEND_URL = WORKFLOW_BASE_URL

export default function AIWorkflows() {
  const navigate = useNavigate()
  const { userId, token, subscriptionStatus, fetchSubscriptionStatus } = useAuth()
  const { workflows, getWorkflows, deleteWorkflow, updateWorkflow } = useWorkflows()
  const { getAIWorkflowsOutputFolder } = useSettings()
  const [workflowStates, setWorkflowStates] = useState({})
  const [deleteModal, setDeleteModal] = useState({ isOpen: false, workflowId: null, workflowName: '' })
  const [isHelpSectionExpanded, setIsHelpSectionExpanded] = useState(false)
  const [activatingWorkflow, setActivatingWorkflow] = useState(null)
  const [showOutputFolderModal, setShowOutputFolderModal] = useState(false)
  const [cancellingWorkflow, setCancellingWorkflow] = useState(null)
  const [cancelConfirmModal, setCancelConfirmModal] = useState({ isOpen: false, workflowId: null })
  const [errorModal, setErrorModal] = useState({ isOpen: false, message: '' })
  const [executionErrorModal, setExecutionErrorModal] = useState({
    isOpen: false,
    workflowName: '',
    message: '',
  })
  const [showSubscriptionModal, setShowSubscriptionModal] = useState(false)
  const [countdowns, setCountdowns] = useState({})
  const [historyModal, setHistoryModal] = useState({
    isOpen: false,
    workflowId: null,
    workflowName: '',
  })

  // Update countdowns every second for active workflows
  useEffect(() => {
    const updateCountdowns = () => {
      const now = new Date()
      const newCountdowns = {}
      
      workflows.forEach(workflow => {
        const state = workflowStates[workflow.id]
        if (state?.isActive && !state?.isRunning && state?.nextExecutionTime) {
          const nextExec = new Date(state.nextExecutionTime)
          const remainingMs = nextExec - now
          const scheduleMs = (workflow.schedule || 60) * 60 * 1000
          
          if (remainingMs > 0) {
            const totalSeconds = Math.floor(remainingMs / 1000)
            const hours = Math.floor(totalSeconds / 3600)
            const minutes = Math.floor((totalSeconds % 3600) / 60)
            const seconds = totalSeconds % 60
            
            // Progress: 0% = just started waiting, 100% = about to execute
            const elapsed = scheduleMs - remainingMs
            const progress = Math.min(100, Math.max(0, (elapsed / scheduleMs) * 100))
            
            newCountdowns[workflow.id] = {
              hours,
              minutes,
              seconds,
              progress,
              timeString: hours > 0 
                ? `${hours}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`
                : `${minutes}:${seconds.toString().padStart(2, '0')}`
            }
          }
        }
      })
      
      setCountdowns(newCountdowns)
    }
    
    updateCountdowns()
    const interval = setInterval(updateCountdowns, 1000)
    return () => clearInterval(interval)
  }, [workflows, workflowStates])

  // Load workflow states from backend
  const loadWorkflowStates = React.useCallback(async () => {
    if (!userId) {
      setWorkflowStates({})
      return
    }
    
    try {
      const response = await fetch(`${BACKEND_URL}/workflows/status`, {
        headers: {
          'X-User-Id': userId
        }
      })
      if (response.ok) {
        const data = await response.json()
        if (data.success) {
          setWorkflowStates(data.states || {})
        }
      }
    } catch (error) {
      console.error('Error loading workflow states:', error)
    }
  }, [userId])

  // Check subscription status on mount - only once when token/userId changes
  useEffect(() => {
    if (token && userId) {
      fetchSubscriptionStatus()
    }
    // Only run when token or userId changes, not when fetchSubscriptionStatus changes
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, userId])

  // Don't automatically show modal on page load - only show when user tries to activate

  // Check if output folder is set when component mounts
  useEffect(() => {
    const outputFolder = getAIWorkflowsOutputFolder()
    if (!outputFolder) {
      setShowOutputFolderModal(true)
    }
  }, [getAIWorkflowsOutputFolder])

  // Watch for output folder changes
  useEffect(() => {
    const outputFolder = getAIWorkflowsOutputFolder()
    if (outputFolder) {
      setShowOutputFolderModal(false)
    }
  }, [getAIWorkflowsOutputFolder])

  // Sync workflows to backend (POST current list). Call on mount and after delete only.
  const syncWorkflowsToBackend = useCallback(async () => {
    if (!userId) return
    const toSync = getWorkflows()
    try {
      await fetch(`${BACKEND_URL}/workflows/sync`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-User-Id': userId,
        },
        body: JSON.stringify(toSync),
      })
    } catch (error) {
      console.error('Error syncing workflows:', error)
    }
    await loadWorkflowStates()
  }, [userId, getWorkflows, loadWorkflowStates])

  const syncSpecificWorkflowsToBackend = useCallback(async (workflowsToSync) => {
    if (!userId) return
    try {
      await fetch(`${BACKEND_URL}/workflows/sync`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-User-Id': userId,
        },
        body: JSON.stringify(workflowsToSync),
      })
    } catch (error) {
      console.error('Error syncing workflows:', error)
    }
    await loadWorkflowStates()
  }, [userId, loadWorkflowStates])

  const syncRef = useRef(syncWorkflowsToBackend)
  syncRef.current = syncWorkflowsToBackend

  // Run sync once on mount; poll workflow states every 2s. Do NOT re-run when workflows change.
  useEffect(() => {
    if (!userId) return
    syncRef.current?.()
    const statePollInterval = setInterval(loadWorkflowStates, 2000)
    return () => clearInterval(statePollInterval)
  }, [userId, loadWorkflowStates])

  // Handle activate/deactivate workflow
  const handleToggleWorkflow = async (workflowId, isCurrentlyActive) => {
    if (!userId) return
    
    // If trying to activate, check subscription only when using Platform AI
    if (!isCurrentlyActive) {
      const currentProvider = await fetchLlmProvider(BACKEND_URL)
      const usesOwnLlm = isOwnLlmProvider(currentProvider)
      const canExecute = subscriptionStatus?.can_execute || usesOwnLlm
      if (!canExecute) {
        // Show subscription modal instead of activating
        setShowSubscriptionModal(true)
        return
      }
    }
    
    setActivatingWorkflow(workflowId)
    try {
      const endpoint = isCurrentlyActive ? 'deactivate' : 'activate'
      const response = await fetch(`${BACKEND_URL}/workflows/${workflowId}/${endpoint}`, {
        method: 'POST',
        headers: {
          'X-User-Id': userId
        }
      })
      
      if (response.ok) {
        const data = await response.json()
        if (data.success) {
          // Reload states
          await loadWorkflowStates()
        } else if (data.subscription_error) {
          setShowSubscriptionModal(true)
        } else {
          setErrorModal({ isOpen: true, message: data.error || 'Failed to update workflow state' })
        }
      } else {
        setErrorModal({ isOpen: true, message: 'Failed to update workflow state' })
      }
    } catch (error) {
      console.error('Error toggling workflow:', error)
      setErrorModal({ isOpen: true, message: 'Error updating workflow state' })
    } finally {
      setActivatingWorkflow(null)
    }
  }

  const handleSetFinishedVideoDestination = async (workflow, useYouTubeUpload) => {
    if (Boolean(workflow.autoUploadToYouTube) === Boolean(useYouTubeUpload)) return
    updateWorkflow(workflow.id, { autoUploadToYouTube: useYouTubeUpload })
    try {
      const toSync = workflows.map((w) => (
        w.id === workflow.id ? { ...w, autoUploadToYouTube: useYouTubeUpload } : w
      ))
      await syncSpecificWorkflowsToBackend(toSync)
    } catch (error) {
      console.error('Error syncing workflow video destination:', error)
    }
  }

  const openExternalLink = useCallback(async (url) => {
    if (!url) return
    try {
      if (window.electronAPI?.openExternal) {
        await window.electronAPI.openExternal(url)
        return
      }
      window.open(url, '_blank', 'noopener,noreferrer')
    } catch (error) {
      console.error('Failed to open external link:', error)
      window.open(url, '_blank', 'noopener,noreferrer')
    }
  }, [])

  // Handle cancel workflow execution
  const handleCancelWorkflow = (workflowId) => {
    setCancelConfirmModal({ isOpen: true, workflowId })
  }

  const confirmCancelWorkflow = async () => {
    const workflowId = cancelConfirmModal.workflowId
    setCancelConfirmModal({ isOpen: false, workflowId: null })
    
    if (!workflowId || !userId) return
    
    setCancellingWorkflow(workflowId)
    try {
      const response = await fetch(`${BACKEND_URL}/workflows/${workflowId}/cancel`, {
        method: 'POST',
        headers: {
          'X-User-Id': userId
        }
      })
      
      if (response.ok) {
        const data = await response.json()
        if (data.success) {
          // Reload states immediately
          await loadWorkflowStates()
        } else {
          setErrorModal({ isOpen: true, message: data.error || 'Failed to cancel workflow' })
        }
      } else {
        setErrorModal({ isOpen: true, message: 'Failed to cancel workflow' })
      }
    } catch (error) {
      console.error('Error cancelling workflow:', error)
      setErrorModal({ isOpen: true, message: 'Error cancelling workflow' })
    } finally {
      setCancellingWorkflow(null)
    }
  }

  // Get workflow state helper
  const getWorkflowState = (workflowId) => {
    return workflowStates[workflowId] || {
      isActive: false,
      isRunning: false,
      executionPhase: null,
      executionProgress: 0,
      lastExecutionError: null,
      lastExecutionErrorAt: null,
      lastExecutionIsComfyUIOffline: false,
      youtubeUploadStatus: null,
      youtubeUploadError: null,
      youtubeVideoUrl: null,
      youtubeUploadedAt: null,
    }
  }

  const navigateToCreateWorkflow = () => {
    navigate(ROUTE_PATHS[ROUTES.WORKFLOW_TYPE_SELECTION])
  }

  const handleDeleteWorkflow = (workflowId, workflowName) => {
    setDeleteModal({
      isOpen: true,
      workflowId,
      workflowName
    })
  }

  const confirmDelete = async () => {
    if (!deleteModal.workflowId) {
      closeDeleteModal()
      return
    }
    deleteWorkflow(deleteModal.workflowId)
    closeDeleteModal()
    await syncRef.current?.()
  }

  const closeDeleteModal = () => {
    setDeleteModal({ isOpen: false, workflowId: null, workflowName: '' })
  }

  const handleEditWorkflow = (workflowId) => {
    window.editingWorkflowId = workflowId
    navigate(ROUTE_PATHS[ROUTES.CREATE_WORKFLOW])
  }

  const handleSubscriptionModalClose = () => {
    // Just close the modal, don't navigate away
    setShowSubscriptionModal(false)
  }

  return (
    <div className="p-6 max-w-6xl mx-auto relative">
      {/* Subscription Modal */}
      <SubscriptionModal
        isOpen={showSubscriptionModal}
        onClose={handleSubscriptionModalClose}
        subscriptionStatus={subscriptionStatus}
      />
      <WorkflowExecutionHistoryModal
        isOpen={historyModal.isOpen}
        onClose={() =>
          setHistoryModal({ isOpen: false, workflowId: null, workflowName: '' })
        }
        workflowId={historyModal.workflowId}
        workflowName={historyModal.workflowName}
        userId={userId}
        backendUrl={BACKEND_URL}
      />
        {/* Header */}
        <div className="mb-8">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-600/20 rounded-lg">
              <Bot className="h-6 w-6 text-blue-400" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-100">AI Workflows</h1>
              <p className="text-gray-400">Advanced AI-powered content generation pipelines</p>
            </div>
          </div>
          <button 
            onClick={navigateToCreateWorkflow}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors"
          >
            <Plus className="h-4 w-4" />
            Create Workflow
          </button>
        </div>
      </div>

      {/* Workflows List */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-8 mb-8">
        <div className="flex items-center justify-between mb-8">
          <h3 className="text-xl font-semibold text-gray-200">Your Workflows</h3>
          <div className="text-base text-gray-400">
            {workflows.length} workflow{workflows.length !== 1 ? 's' : ''}
          </div>
        </div>
        
        {workflows.length > 0 ? (
          <div className="space-y-4">
            {workflows.map((workflow) => {
              const state = getWorkflowState(workflow.id)
              const isActive = state.isActive
              const isRunning = state.isRunning
              const executionPhase = state.executionPhase || null
              const executionProgress = state.executionProgress || 0
              const workflowType = getWorkflowType(workflow)
              const isImageWorkflow = isTextToImageWorkflow(workflow)
              const lastExecutionError = state.lastExecutionError || null
              const lastExecutionErrorAt = state.lastExecutionErrorAt || null
              const lastExecutionIsComfyUIOffline = Boolean(state.lastExecutionIsComfyUIOffline)
              const showExecutionError = Boolean(lastExecutionError) && !isRunning
              const youtubeUploadStatus = state.youtubeUploadStatus || null
              const youtubeUploadError = state.youtubeUploadError || null
              const youtubeVideoUrl = state.youtubeVideoUrl || null
              
              // Determine card styling based on state
              let cardClasses =
                'bg-gray-800 border rounded-lg p-5 pb-14 hover:bg-gray-750 transition-colors relative'
              if (isRunning) {
                // Blue border for running state
                cardClasses += ' border-blue-600 bg-blue-600/5'
              } else if (showExecutionError) {
                cardClasses += ' border-red-600/80 bg-red-950/20'
              } else if (isActive) {
                // Green border and subtle green background for activated state
                cardClasses += ' border-green-600 bg-green-600/10'
              } else {
                // Default gray border for inactive state
                cardClasses += ' border-gray-700'
              }
              
              // Get phase display text
              const getPhaseText = () => {
                if (executionPhase === 'generating_prompts') {
                  return 'Generating prompts with AI...'
                } else if (executionPhase === 'executing_comfyui') {
                  return 'Executing in ComfyUI...'
                }
                return 'Running...'
              }
              
              return (
              <div key={workflow.id} className={cardClasses}>
                {/* Loading overlay for running state */}
                {isRunning && (
                  <div className="absolute inset-0 flex flex-col items-center justify-center bg-blue-600/10 rounded-lg z-10 p-6">
                    <Loader2 className="h-8 w-8 text-blue-400 animate-spin mb-3" />
                    <div className="text-center mb-4 w-full max-w-xs">
                      <p className="text-sm font-medium text-blue-300">{getPhaseText()}</p>
                    </div>
                    <button
                      onClick={() => handleCancelWorkflow(workflow.id)}
                      disabled={cancellingWorkflow === workflow.id}
                      className="px-2 py-1 text-sm bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors flex items-center gap-1 disabled:opacity-50 disabled:cursor-not-allowed"
                      title="Cancel Workflow Execution"
                    >
                      {cancellingWorkflow === workflow.id ? (
                        <>
                          <Loader2 className="h-3 w-3 animate-spin" />
                          <span>Cancelling...</span>
                        </>
                      ) : (
                        <>
                          <X className="h-3 w-3" />
                          <span>Cancel</span>
                        </>
                      )}
                    </button>
                  </div>
                )}
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-3">
                      <h4 className="font-medium text-base text-gray-200">{workflow.name}</h4>
                      {(() => {
                        // Determine badge color and text
                        let badgeClass, badgeText
                        if (isRunning) {
                          // Blue for running
                          badgeClass = 'bg-blue-600/20 text-blue-400 border border-blue-600/30'
                          badgeText = 'Running'
                        } else if (showExecutionError) {
                          badgeClass = 'bg-red-600/20 text-red-400 border border-red-600/30'
                          badgeText = 'Failed'
                        } else if (isActive) {
                          // Green for active and not running
                          badgeClass = 'bg-green-600/20 text-green-400 border border-green-600/30'
                          badgeText = 'Active'
                        } else {
                          // Red for inactive
                          badgeClass = 'bg-red-600/20 text-red-400 border border-red-600/30'
                          badgeText = 'Inactive'
                        }
                        
                        return (
                          <span className={`px-2 py-1 rounded-full text-xs font-medium ${badgeClass}`}>
                            {badgeText}
                          </span>
                        )
                      })()}
                      {showExecutionError && (
                        <button
                          type="button"
                          onClick={() => {
                            const parts = [lastExecutionError]
                            if (lastExecutionErrorAt) {
                              try {
                                parts.push(`Time: ${new Date(lastExecutionErrorAt).toLocaleString()}`)
                              } catch {
                                parts.push(`Time: ${lastExecutionErrorAt}`)
                              }
                            }
                            if (lastExecutionIsComfyUIOffline) {
                              parts.push('ComfyUI appears to be offline or unreachable.')
                            }
                            setExecutionErrorModal({
                              isOpen: true,
                              workflowName: workflow.name,
                              message: parts.join('\n\n'),
                            })
                          }}
                          className="p-1 rounded-full text-red-400 hover:text-red-300 hover:bg-red-600/20 border border-red-600/40 transition-colors"
                          title="View execution error details"
                          aria-label="View execution error details"
                        >
                          <AlertCircle className="h-4 w-4" />
                        </button>
                      )}
                      <span className="px-2 py-1 bg-gray-700 text-gray-300 rounded-full text-xs">
                        {workflow.numberOfClips} {isImageWorkflow ? 'images' : 'clips'}
                      </span>
                      <span className="px-2 py-1 bg-gray-700/60 text-gray-400 rounded-full text-xs capitalize">
                        {workflowType.replace(/-/g, ' ')}
                      </span>
                    </div>
                    <p className="text-sm text-gray-400 mb-4">{workflow.description}</p>
                    <div className="flex items-center gap-4 text-sm text-gray-500">
                      <div className="flex items-center gap-1">
                        <Timer className="h-3 w-3" />
                        {(() => {
                          const scheduleMinutes = workflow.schedule || 60
                          if (scheduleMinutes >= 60 && scheduleMinutes % 60 === 0) {
                            return `Every ${scheduleMinutes / 60} hour${scheduleMinutes / 60 !== 1 ? 's' : ''}`
                          } else {
                            return `Every ${scheduleMinutes} minute${scheduleMinutes !== 1 ? 's' : ''}`
                          }
                        })()}
                      </div>
                      <div className="flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        Created: {new Date(workflow.createdAt).toLocaleDateString()}
                      </div>
                    </div>
                    {!isImageWorkflow && (
                    <div className="mt-3 w-full max-w-xs">
                      <p className="text-[10px] font-medium uppercase tracking-wide text-gray-500 mb-1.5">
                        When a run finishes
                      </p>
                      <div className="inline-flex rounded-lg border border-gray-600 bg-gray-900/60 p-0.5 gap-0.5">
                        <button
                          type="button"
                          onClick={() => handleSetFinishedVideoDestination(workflow, false)}
                          title="Save each finished video into your AI Workflows output folder (no YouTube)"
                          aria-pressed={!workflow.autoUploadToYouTube}
                          className={`flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors ${
                            !workflow.autoUploadToYouTube
                              ? 'bg-gray-700 text-white shadow-sm'
                              : 'text-gray-400 hover:text-gray-200 hover:bg-gray-800/80'
                          }`}
                        >
                          <FolderOpen className="h-3.5 w-3.5 shrink-0 text-emerald-400" />
                          <span className="whitespace-nowrap">Save locally</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleSetFinishedVideoDestination(workflow, true)}
                          title="Upload videos to YouTube instead of saving to your output folder (visibility: Settings → YouTube Auto Upload)"
                          aria-pressed={Boolean(workflow.autoUploadToYouTube)}
                          className={`flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors ${
                            workflow.autoUploadToYouTube
                              ? 'bg-red-900/50 text-white ring-1 ring-red-600/40'
                              : 'text-gray-400 hover:text-gray-200 hover:bg-gray-800/80'
                          }`}
                        >
                          <Youtube className="h-3.5 w-3.5 shrink-0 text-red-400" />
                          <span className="whitespace-nowrap">YouTube</span>
                        </button>
                      </div>
                      {workflow.autoUploadToYouTube && youtubeUploadStatus && (
                        <p className="mt-1.5 text-[11px] text-gray-500">
                          Last upload: <span className="text-gray-400">{youtubeUploadStatus}</span>
                        </p>
                      )}
                    </div>
                    )}
                    {!isImageWorkflow && youtubeUploadError && (
                      <p className="mt-2 text-xs text-red-400">YouTube upload error: {youtubeUploadError}</p>
                    )}
                    {!isImageWorkflow && youtubeVideoUrl && (
                      <a
                        href={youtubeVideoUrl}
                        onClick={(e) => {
                          e.preventDefault()
                          openExternalLink(youtubeVideoUrl)
                        }}
                        className="mt-1 inline-block text-xs text-blue-400 hover:text-blue-300 underline"
                      >
                        Open uploaded YouTube video
                      </a>
                    )}
                    {isImageWorkflow && (
                      <p className="mt-3 text-xs text-gray-500">
                        Generated images are saved to your AI Workflows output folder after each run.
                      </p>
                    )}
                    {/* Progress bar for active workflows */}
                    {isActive && !isRunning && countdowns[workflow.id] && (
                      <div className="mt-4">
                        <div className="flex items-center justify-between text-xs text-gray-400 mb-1">
                          <span>Next run in about {countdowns[workflow.id].timeString}</span>
                          <span>{Math.round(countdowns[workflow.id].progress)}%</span>
                        </div>
                        <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
                          <div 
                            className="h-full bg-gradient-to-r from-green-500 to-blue-500 transition-all duration-1000 ease-linear"
                            style={{ width: `${countdowns[workflow.id].progress}%` }}
                          />
                        </div>
                      </div>
                    )}
                  </div>
                  <div className="flex items-center gap-2 ml-4">
                    {(() => {
                      const isProcessing = activatingWorkflow === workflow.id
                      
                      return (
                        <button
                          onClick={() => handleToggleWorkflow(workflow.id, isActive)}
                          disabled={isProcessing || isRunning}
                          className={`p-2 rounded-lg transition-colors ${
                            isActive
                              ? 'text-green-400 hover:text-green-300 hover:bg-green-600/20'
                              : 'text-gray-400 hover:text-red-300 hover:bg-red-600/20'
                          } ${isProcessing || isRunning ? 'opacity-50 cursor-not-allowed' : ''}`}
                          title={isActive ? 'Deactivate Workflow' : 'Activate Workflow'}
                        >
                          {isActive ? (
                            <PowerOff className="h-4 w-4" />
                          ) : (
                            <Power className="h-4 w-4" />
                          )}
                        </button>
                      )
                    })()}
                    <button 
                      onClick={() => handleEditWorkflow(workflow.id)}
                      className="p-2 text-gray-400 hover:text-gray-300 hover:bg-gray-700 rounded-lg transition-colors" 
                      title="Edit Workflow"
                    >
                      <Edit className="h-4 w-4" />
                    </button>
                    <button 
                      onClick={() => handleDeleteWorkflow(workflow.id, workflow.name)}
                      className="p-2 text-gray-400 hover:text-red-400 hover:bg-red-600/20 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed" 
                      title="Delete Workflow"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() =>
                    setHistoryModal({
                      isOpen: true,
                      workflowId: workflow.id,
                      workflowName: workflow.name,
                    })
                  }
                  className="absolute bottom-4 right-4 z-[5] flex items-center gap-1.5 rounded-lg border border-gray-600 bg-gray-900/90 px-2.5 py-1.5 text-xs font-medium text-gray-300 hover:bg-gray-700 hover:text-white transition-colors"
                  title="Execution history"
                >
                  <History className="h-3.5 w-3.5 shrink-0 text-blue-400" />
                  History
                </button>
              </div>
              )
            })}
          </div>
        ) : (
          <div className="text-center py-12">
            <div className="inline-flex items-center justify-center w-16 h-16 bg-gray-800 rounded-full mb-6">
              <Workflow className="h-8 w-8 text-gray-500" />
            </div>
            <h4 className="text-gray-300 font-medium text-lg mb-3">No workflows yet</h4>
            <p className="text-gray-500 text-base mb-6">Create your first workflow to get started with AI-powered content generation</p>
            <button 
              onClick={navigateToCreateWorkflow}
              className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors"
            >
              <Plus className="h-4 w-4" />
              Create Your First Workflow
            </button>
          </div>
        )}
      </div>

      {/* Help Section - Expandable */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
        <button
          onClick={() => setIsHelpSectionExpanded(!isHelpSectionExpanded)}
          className="w-full flex items-center justify-between p-6 hover:bg-gray-800/50 transition-colors"
        >
          <div className="flex items-center gap-3">
            <Sparkles className="h-5 w-5 text-blue-400" />
            <h3 className="text-lg font-semibold text-gray-200">Learn About AI Workflows</h3>
          </div>
          {isHelpSectionExpanded ? (
            <ChevronUp className="h-5 w-5 text-gray-400" />
          ) : (
            <ChevronDown className="h-5 w-5 text-gray-400" />
          )}
        </button>
        
        {isHelpSectionExpanded && (
          <div className="px-6 pb-6 space-y-6">
            {/* Main Introduction */}
            <div className="bg-gradient-to-br from-blue-600/10 via-purple-600/10 to-pink-600/10 border border-gray-700 rounded-xl p-8">
              <div className="flex items-start gap-4">
                <div className="flex-shrink-0">
                  <div className="w-12 h-12 bg-blue-600/20 rounded-lg flex items-center justify-center">
                    <Sparkles className="h-6 w-6 text-blue-400" />
                  </div>
                </div>
                <div className="flex-1">
                  <h2 className="text-xl font-semibold text-gray-100 mb-3">Automated Content Creation</h2>
                  <p className="text-gray-300 leading-relaxed">
                    AI Workflows are intelligent pipelines that automate your content generation process. 
                    Chain together multiple AI-powered steps to create images, videos, and more—all running automatically on your schedule.
                  </p>
                </div>
              </div>
            </div>

            {/* Features Grid */}
            <div className="grid md:grid-cols-2 gap-4">
              <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-6 hover:bg-gray-800 transition-colors">
                <div className="flex items-start gap-4">
                  <div className="flex-shrink-0">
                    <div className="w-10 h-10 bg-green-600/20 rounded-lg flex items-center justify-center">
                      <Zap className="h-5 w-5 text-green-400" />
                    </div>
                  </div>
                  <div>
                    <h3 className="font-semibold text-gray-200 mb-2">Multi-Step Automation</h3>
                    <p className="text-sm text-gray-400">
                      Connect text generation, image creation, video production, and more in seamless workflows.
                    </p>
                  </div>
                </div>
              </div>

              <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-6 hover:bg-gray-800 transition-colors">
                <div className="flex items-start gap-4">
                  <div className="flex-shrink-0">
                    <div className="w-10 h-10 bg-purple-600/20 rounded-lg flex items-center justify-center">
                      <Repeat className="h-5 w-5 text-purple-400" />
                    </div>
                  </div>
                  <div>
                    <h3 className="font-semibold text-gray-200 mb-2">Scheduled Execution</h3>
                    <p className="text-sm text-gray-400">
                      Set your workflows to run automatically at intervals—hourly, daily, or custom schedules.
                    </p>
                  </div>
                </div>
              </div>

              <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-6 hover:bg-gray-800 transition-colors">
                <div className="flex items-start gap-4">
                  <div className="flex-shrink-0">
                    <div className="w-10 h-10 bg-blue-600/20 rounded-lg flex items-center justify-center">
                      <ImageIcon className="h-5 w-5 text-blue-400" />
                    </div>
                  </div>
                  <div>
                    <h3 className="font-semibold text-gray-200 mb-2">AI-Powered Generation</h3>
                    <p className="text-sm text-gray-400">
                      Leverage advanced AI models to generate high-quality images, videos, and content from simple prompts.
                    </p>
                  </div>
                </div>
              </div>

              <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-6 hover:bg-gray-800 transition-colors">
                <div className="flex items-start gap-4">
                  <div className="flex-shrink-0">
                    <div className="w-10 h-10 bg-pink-600/20 rounded-lg flex items-center justify-center">
                      <PlayCircle className="h-5 w-5 text-pink-400" />
                    </div>
                  </div>
                  <div>
                    <h3 className="font-semibold text-gray-200 mb-2">Hands-Free Operation</h3>
                    <p className="text-sm text-gray-400">
                      Activate once and let workflows run continuously, producing content while you focus on other tasks.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Confirmation Modal */}
      <ConfirmationModal
        isOpen={deleteModal.isOpen}
        onClose={closeDeleteModal}
        onConfirm={confirmDelete}
        title="Delete Workflow"
        message={`Are you sure you want to delete "${deleteModal.workflowName}"? This action cannot be undone.`}
        confirmText="Delete"
        cancelText="Cancel"
        type="danger"
      />

      {/* Output Folder Modal */}
      <OutputFolderModal
        isOpen={showOutputFolderModal}
        onClose={() => setShowOutputFolderModal(false)}
        onFolderSelected={() => setShowOutputFolderModal(false)}
        navigateBackOnClose={true}
      />

      {/* Cancel Confirmation Modal */}
      <ConfirmationModal
        isOpen={cancelConfirmModal.isOpen}
        onClose={() => setCancelConfirmModal({ isOpen: false, workflowId: null })}
        onConfirm={confirmCancelWorkflow}
        title="Cancel Workflow Execution"
        message="Are you sure you want to cancel this workflow execution? The current execution will be stopped."
        confirmText="Cancel Execution"
        cancelText="Keep Running"
        type="danger"
      />

      {/* Error Modal */}
      <ConfirmationModal
        isOpen={errorModal.isOpen}
        onClose={() => setErrorModal({ isOpen: false, message: '' })}
        onConfirm={() => setErrorModal({ isOpen: false, message: '' })}
        title="Error"
        message={errorModal.message}
        confirmText="OK"
        cancelText=""
        type="danger"
      />

      <ErrorModal
        isOpen={executionErrorModal.isOpen}
        onClose={() => setExecutionErrorModal({ isOpen: false, workflowName: '', message: '' })}
        title={executionErrorModal.workflowName ? `Workflow failed: ${executionErrorModal.workflowName}` : 'Workflow failed'}
        message={executionErrorModal.message}
        preserveWhitespace
      />
    </div>
  )
}


