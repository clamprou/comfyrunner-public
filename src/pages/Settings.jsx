import React, { useState, useEffect, useRef } from 'react'
import { Settings as SettingsIcon, FolderOpen, CheckCircle, AlertCircle, Server, Bot, Download, Key, Loader2, Trash2, ToggleLeft, Youtube, ChevronDown, ChevronRight } from 'lucide-react'
import { useSettings } from '../hooks/useSettings.js'
import { useAuth } from '../contexts/AuthContext.jsx'
import { ErrorModal, SuccessModal } from '../components/modals/index.js'
import { WORKFLOW_BASE_URL } from '../config/workflowServer.js'
import { normalizeLlmProvider } from '../utils/llmProvider.js'
import { BASE_API_URL } from '../config/api.js'

function maskApiKeyLocal(key) {
  if (!key || typeof key !== 'string') return ''
  const trimmed = key.trim()
  if (!trimmed) return ''
  if (trimmed.length <= 8) return `${trimmed.slice(0, 2)}...${trimmed.slice(-2)}`
  return `${trimmed.slice(0, 7)}...${trimmed.slice(-4)}`
}

export default function Settings() {
  const { settings, setComfyUIPath, setAIWorkflowsOutputFolder, getComfyUIPath, getAIWorkflowsOutputFolder } = useSettings()
  const { isAuthenticated, token } = useAuth()
  const [isSelectingFolder, setIsSelectingFolder] = useState(false)
  const [isSelectingOutputFolder, setIsSelectingOutputFolder] = useState(false)
  const [comfyuiServerUrl, setComfyuiServerUrl] = useState('http://127.0.0.1:8188')
  const [errorModal, setErrorModal] = useState({ isOpen: false, title: '', message: '' })
  const [successModal, setSuccessModal] = useState({ isOpen: false, title: '', message: '' })
  const [appVersion, setAppVersion] = useState(null)
  const [updateStatus, setUpdateStatus] = useState('idle') // idle | checking | available | downloaded | not-available | error
  const [updateVersion, setUpdateVersion] = useState(null)
  const [updateError, setUpdateError] = useState(null)

  // LLM Configuration state
  const [llmProvider, setLlmProvider] = useState('platform') // 'platform' | 'openai' | 'custom'
  const [llmApiKey, setLlmApiKey] = useState('')
  const [llmBaseUrl, setLlmBaseUrl] = useState('')
  const [llmModel, setLlmModel] = useState('')
  const [llmConfig, setLlmConfig] = useState(null) // existing config from server
  const [llmLoading, setLlmLoading] = useState(false)
  const [llmSaving, setLlmSaving] = useState(false)
  const [llmTesting, setLlmTesting] = useState(false)
  const [llmApiKeyEditing, setLlmApiKeyEditing] = useState(false) // true when user clicked "Change" to enter a new key
  const [savedLlmProvider, setSavedLlmProvider] = useState('platform')
  const llmApiKeyInputRef = useRef(null)
  const [youtubeStatus, setYoutubeStatus] = useState({ connected: false })
  const [youtubeLoading, setYoutubeLoading] = useState(false)
  const [youtubeConnecting, setYoutubeConnecting] = useState(false)
  const [youtubeAutoUploadPrivacy, setYoutubeAutoUploadPrivacy] = useState('private')
  const [youtubePrivacySaving, setYoutubePrivacySaving] = useState(false)
  const youtubePollRef = useRef(null)
  const [expandedSections, setExpandedSections] = useState({
    comfyui: false,
    outputFolder: false,
    llm: false,
    youtube: false,
    updates: false,
  })

  useEffect(() => {
    // Sync settings from backend preferences
    const syncFromBackend = async () => {
      try {
        const backendPrefs = await fetch(`${WORKFLOW_BASE_URL}/preferences`).then(r => r.json())
        
        // Sync ComfyUI server URL
        const localPrefs = JSON.parse(localStorage.getItem('userPreferences') || '{}')
        let needsBackendSync = false
        
        if (backendPrefs.comfyUiServer) {
          setComfyuiServerUrl(backendPrefs.comfyUiServer)
          // Also save to localStorage for backward compatibility
          localPrefs.comfyUiServer = backendPrefs.comfyUiServer
          localStorage.setItem('userPreferences', JSON.stringify(localPrefs))
        } else if (localPrefs.comfyUiServer) {
          // Backend doesn't have it but localStorage does - sync to backend
          setComfyuiServerUrl(localPrefs.comfyUiServer)
          backendPrefs.comfyUiServer = localPrefs.comfyUiServer
          needsBackendSync = true
        }
        
        // Sync ComfyUI path
        const currentPath = getComfyUIPath()
        if (backendPrefs.comfyuiPath) {
          // Backend has it - sync to frontend if different
          if (currentPath !== backendPrefs.comfyuiPath) {
            setComfyUIPath(backendPrefs.comfyuiPath, {
              isValid: true,
              message: 'Synced from backend'
            })
          }
        } else if (currentPath) {
          // Frontend has it but backend doesn't - sync to backend
          backendPrefs.comfyuiPath = currentPath
          needsBackendSync = true
        }
        
        // Sync to backend if needed
        if (needsBackendSync) {
          await fetch(`${WORKFLOW_BASE_URL}/preferences`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(backendPrefs)
          })
        }
        
        // Sync output folder
        if (backendPrefs.aiWorkflowsOutputFolder) {
          const currentFolder = getAIWorkflowsOutputFolder()
          if (currentFolder !== backendPrefs.aiWorkflowsOutputFolder) {
            setAIWorkflowsOutputFolder(backendPrefs.aiWorkflowsOutputFolder)
          }
        }

        if (backendPrefs.youtubeAutoUploadPrivacy === 'public' || backendPrefs.youtubeAutoUploadPrivacy === 'private') {
          setYoutubeAutoUploadPrivacy(backendPrefs.youtubeAutoUploadPrivacy)
        }
      } catch (error) {
        console.error('Error syncing settings from backend:', error)
      }
    }
    syncFromBackend()
  }, [getComfyUIPath, getAIWorkflowsOutputFolder, setComfyUIPath, setAIWorkflowsOutputFolder])

  // Electron: app version and update listeners
  useEffect(() => {
    if (!window.electronAPI?.getVersion) return
    window.electronAPI.getVersion().then(setAppVersion)
  }, [])

  useEffect(() => {
    const loadYouTubeStatus = async () => {
      if (!isAuthenticated || !token) {
        setYoutubeStatus({ connected: false })
        return
      }
      setYoutubeLoading(true)
      try {
        const res = await fetch(`${BASE_API_URL}/api/youtube/status`, {
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json',
          },
        })
        if (res.ok) {
          const data = await res.json()
          setYoutubeStatus(data)
        } else {
          setYoutubeStatus({ connected: false })
        }
      } catch (error) {
        console.error('Error loading YouTube status:', error)
        setYoutubeStatus({ connected: false })
      } finally {
        setYoutubeLoading(false)
      }
    }

    loadYouTubeStatus()
    return () => {
      if (youtubePollRef.current) clearInterval(youtubePollRef.current)
    }
  }, [isAuthenticated, token])

  const handleConnectYouTube = async () => {
    if (!token) return
    setYoutubeConnecting(true)
    try {
      const connectRes = await fetch(`${BASE_API_URL}/auth/youtube/connect`, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
      })
      const connectData = await connectRes.json()
      if (!connectRes.ok || !connectData.auth_url || !connectData.state) {
        throw new Error(connectData.detail || 'Failed to start YouTube OAuth flow')
      }

      if (window.electronAPI?.openExternal) {
        await window.electronAPI.openExternal(connectData.auth_url)
      } else {
        window.open(connectData.auth_url, '_blank')
      }

      youtubePollRef.current = setInterval(async () => {
        try {
          const statusRes = await fetch(`${BASE_API_URL}/auth/youtube/status/${connectData.state}`)
          const statusData = await statusRes.json()
          if (statusData.status === 'success') {
            clearInterval(youtubePollRef.current)
            youtubePollRef.current = null
            setSuccessModal({
              isOpen: true,
              title: 'YouTube Connected',
              message: 'Your YouTube account is connected and ready for automatic uploads.',
            })
            const refreshRes = await fetch(`${BASE_API_URL}/api/youtube/status`, {
              headers: { 'Authorization': `Bearer ${token}` },
            })
            const refreshData = await refreshRes.json()
            setYoutubeStatus(refreshData)
            setYoutubeConnecting(false)
          } else if (statusData.status === 'error') {
            clearInterval(youtubePollRef.current)
            youtubePollRef.current = null
            setErrorModal({
              isOpen: true,
              title: 'YouTube Connection Failed',
              message: statusData.message || 'OAuth connection failed.',
            })
            setYoutubeConnecting(false)
          }
        } catch (pollErr) {
          clearInterval(youtubePollRef.current)
          youtubePollRef.current = null
          setErrorModal({
            isOpen: true,
            title: 'YouTube Connection Failed',
            message: String(pollErr),
          })
          setYoutubeConnecting(false)
        }
      }, 2000)
      setTimeout(() => {
        if (youtubePollRef.current) {
          clearInterval(youtubePollRef.current)
          youtubePollRef.current = null
          setYoutubeConnecting(false)
        }
      }, 5 * 60 * 1000)
    } catch (error) {
      setYoutubeConnecting(false)
      setErrorModal({
        isOpen: true,
        title: 'YouTube Connection Failed',
        message: String(error?.message || error),
      })
    }
  }

  const handleDisconnectYouTube = async () => {
    if (!token) return
    setYoutubeLoading(true)
    try {
      const res = await fetch(`${BASE_API_URL}/api/youtube/disconnect`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
      })
      if (!res.ok) throw new Error('Failed to disconnect YouTube account')
      setYoutubeStatus({ connected: false })
      setSuccessModal({
        isOpen: true,
        title: 'YouTube Disconnected',
        message: 'Automatic YouTube uploads have been disconnected.',
      })
    } catch (error) {
      setErrorModal({
        isOpen: true,
        title: 'Disconnect Failed',
        message: String(error?.message || error),
      })
    } finally {
      setYoutubeLoading(false)
    }
  }

  const handleYoutubeAutoUploadPrivacyChange = async (value) => {
    const v = value === 'public' ? 'public' : 'private'
    setYoutubeAutoUploadPrivacy(v)
    setYoutubePrivacySaving(true)
    try {
      const prefs = await fetch(`${WORKFLOW_BASE_URL}/preferences`).then((r) => r.json())
      const res = await fetch(`${WORKFLOW_BASE_URL}/preferences`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...prefs, youtubeAutoUploadPrivacy: v }),
      })
      if (!res.ok) {
        throw new Error(`Failed to save preferences (${res.status})`)
      }
    } catch (error) {
      setErrorModal({
        isOpen: true,
        title: 'Could not save visibility',
        message: String(error?.message || error),
      })
    } finally {
      setYoutubePrivacySaving(false)
    }
  }

  useEffect(() => {
    if (!window.electronAPI) return
    const api = window.electronAPI
    api.onUpdateChecking?.(() => {
      setUpdateStatus('checking')
      setUpdateError(null)
    })
    api.onUpdateAvailable?.((version) => {
      setUpdateStatus('available')
      setUpdateVersion(version)
      setUpdateError(null)
    })
    api.onUpdateNotAvailable?.(() => {
      setUpdateStatus('not-available')
      setUpdateVersion(null)
      setUpdateError(null)
    })
    api.onUpdateDownloaded?.((version) => {
      setUpdateStatus('downloaded')
      setUpdateVersion(version)
      setUpdateError(null)
    })
    api.onUpdateError?.((message) => {
      setUpdateStatus('error')
      setUpdateError(message)
    })
  }, [])

  // Load LLM config from local workflow-server preferences
  useEffect(() => {
    const loadLlmFromPrefs = async () => {
      setLlmLoading(true)
      try {
        const prefs = await fetch(`${WORKFLOW_BASE_URL}/preferences`).then(r => r.json())
        const provider = normalizeLlmProvider(prefs.llmProvider)
        const baseUrl = prefs.llmBaseUrl || ''
        const model = prefs.llmModel || ''
        const storedKey = prefs.llmApiKey || ''

        setLlmProvider(provider)
        setSavedLlmProvider(provider)
        setLlmBaseUrl(baseUrl)
        setLlmModel(model)
        setLlmApiKey('')
        setLlmApiKeyEditing(false)

        if (storedKey) {
          setLlmConfig({
            provider,
            api_key_masked: maskApiKeyLocal(storedKey),
            base_url: baseUrl || null,
            model: model || null,
            is_active: provider !== 'platform',
          })
        } else {
          setLlmConfig(null)
        }
      } catch (err) {
        console.error('Error loading LLM preferences:', err)
      } finally {
        setLlmLoading(false)
      }
    }
    loadLlmFromPrefs()
  }, [])

  const handleSaveLlmConfig = async () => {
    setLlmSaving(true)
    try {
      // Load current preferences to preserve existing values like stored API key
      const prefs = await fetch(`${WORKFLOW_BASE_URL}/preferences`).then(r => r.json())
      const storedKey = prefs.llmApiKey || ''

      if (llmProvider === 'platform') {
        prefs.llmProvider = 'platform'
        prefs.llmBaseUrl = null
        prefs.llmModel = null
        // keep storedKey as-is; user can switch back later without retyping key
        prefs.llmApiKey = storedKey || null

        await fetch(`${WORKFLOW_BASE_URL}/preferences`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(prefs),
        })

        setLlmProvider('platform')
        setSavedLlmProvider('platform')
        setLlmBaseUrl('')
        setLlmModel('')
        if (storedKey) {
          setLlmConfig({
            provider: 'platform',
            api_key_masked: maskApiKeyLocal(storedKey),
            base_url: null,
            model: null,
            is_active: false,
          })
        } else {
          setLlmConfig(null)
        }
        setLlmApiKey('')
        setLlmApiKeyEditing(false)
        setSuccessModal({
          isOpen: true,
          title: 'Switched to Platform AI',
          message: 'Prompt generation will now use the platform AI. Your subscription limits apply.',
        })
        setLlmSaving(false)
        return
      }

      const effectiveKey = llmApiKey || storedKey

      if (llmProvider === 'openai' && !effectiveKey) {
        setErrorModal({ isOpen: true, title: 'API Key Required', message: 'Please enter your OpenAI API key.' })
        setLlmSaving(false)
        return
      }

      if (llmProvider === 'custom' && !llmBaseUrl) {
        setErrorModal({ isOpen: true, title: 'Base URL Required', message: 'Please enter the base URL for your custom LLM endpoint.' })
        setLlmSaving(false)
        return
      }

      prefs.llmProvider = llmProvider
      prefs.llmBaseUrl = llmProvider === 'custom' ? (llmBaseUrl || null) : null
      prefs.llmModel = llmModel || null
      prefs.llmApiKey = effectiveKey || null

      const res = await fetch(`${WORKFLOW_BASE_URL}/preferences`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(prefs),
      })

      if (!res.ok) {
        setErrorModal({
          isOpen: true,
          title: 'Error Saving Config',
          message: `Failed to save preferences (${res.status})`,
        })
        setLlmSaving(false)
        return
      }

      const finalKey = effectiveKey || ''
      setLlmConfig({
        provider: llmProvider,
        api_key_masked: finalKey ? maskApiKeyLocal(finalKey) : '(no key)',
        base_url: prefs.llmBaseUrl || null,
        model: prefs.llmModel || null,
        is_active: true,
      })
      setSavedLlmProvider(llmProvider)
      setLlmApiKey('')
      setLlmApiKeyEditing(false)
      setSuccessModal({
        isOpen: true,
        title: 'LLM Config Saved',
        message: `Your ${llmProvider === 'openai' ? 'OpenAI' : 'custom LLM'} configuration has been saved for this device.`,
      })
    } catch (err) {
      const message = err && typeof err.message === 'string' ? err.message : String(err)
      setErrorModal({ isOpen: true, title: 'Error', message: `Failed to save: ${message}` })
    } finally {
      setLlmSaving(false)
    }
  }

  const handleDeleteLlmConfig = async () => {
    setLlmSaving(true)
    try {
      const prefs = await fetch(`${WORKFLOW_BASE_URL}/preferences`).then(r => r.json())
      prefs.llmProvider = 'platform'
      prefs.llmBaseUrl = null
      prefs.llmModel = null
      prefs.llmApiKey = null

      const res = await fetch(`${WORKFLOW_BASE_URL}/preferences`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(prefs),
      })
      if (!res.ok) {
        setErrorModal({
          isOpen: true,
          title: 'Error',
          message: `Failed to delete LLM configuration (${res.status})`,
        })
      } else {
        setLlmConfig(null)
        setLlmProvider('platform')
        setSavedLlmProvider('platform')
        setLlmApiKey('')
        setLlmBaseUrl('')
        setLlmModel('')
        setLlmApiKeyEditing(false)
        setSuccessModal({ isOpen: true, title: 'Config Deleted', message: 'Your LLM configuration has been removed. Using platform AI now.' })
      }
    } catch (err) {
      setErrorModal({ isOpen: true, title: 'Error', message: `Failed to delete: ${err.message}` })
    } finally {
      setLlmSaving(false)
    }
  }

  const handleTestLlmConnection = async () => {
    // For custom and OpenAI models, testing is handled by the local workflow-server
    if (llmProvider === 'platform') {
      setErrorModal({
        isOpen: true,
        title: 'Platform AI',
        message: 'Platform AI uses the ComfyRunner cloud backend. There is no separate connection test; just run a workflow to verify.',
      })
      return
    }

    if (llmProvider === 'custom' && !llmBaseUrl.trim()) {
      setErrorModal({
        isOpen: true,
        title: 'Base URL Required',
        message: 'Please enter the Base URL for your custom LLM endpoint before testing.',
      })
      return
    }

    setLlmTesting(true)
    try {
      const res = await fetch(`${WORKFLOW_BASE_URL}/llm/test-connection`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          provider: llmProvider,
          base_url: llmProvider === 'custom' ? llmBaseUrl || null : null,
          api_key: llmProvider === 'openai' ? (llmApiKey || null) : (llmProvider === 'custom' ? (llmApiKey || null) : null),
          model: llmModel || null,
        }),
      })

      const text = await res.text()
      let data = null
      try {
        data = text ? JSON.parse(text) : null
      } catch {
        data = null
      }

      if (res.ok) {
        setSuccessModal({
          isOpen: true,
          title: 'Connection Successful',
          message: 'Your LLM endpoint is reachable and responded correctly.',
        })
      } else {
        const detail = data && data.detail
        const msg =
          detail != null
            ? (Array.isArray(detail)
                ? detail.map((d) => d.msg || d.message || JSON.stringify(d)).join(' ')
                : String(detail))
            : `HTTP ${res.status} while testing the LLM endpoint.`
        setErrorModal({
          isOpen: true,
          title: 'Connection Failed',
          message: msg,
        })
      }
    } catch (err) {
      const message = err && typeof err.message === 'string' ? err.message : String(err)
      setErrorModal({
        isOpen: true,
        title: 'Connection Failed',
        message: `Could not reach the workflow-server: ${message}`,
      })
    } finally {
      setLlmTesting(false)
    }
  }

  const handleComfyuiServerUrlChange = async (url) => {
    setComfyuiServerUrl(url)
    // Save to localStorage
    const prefs = JSON.parse(localStorage.getItem('userPreferences') || '{}')
    prefs.comfyUiServer = url
    localStorage.setItem('userPreferences', JSON.stringify(prefs))
    
    // Sync to backend preferences
    try {
      const backendPrefs = await fetch(`${WORKFLOW_BASE_URL}/preferences`).then(r => r.json())
      backendPrefs.comfyUiServer = url
      await fetch(`${WORKFLOW_BASE_URL}/preferences`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(backendPrefs)
      })
    } catch (error) {
      console.error('Error syncing ComfyUI server URL to backend:', error)
    }
  }

  const handleSelectComfyUIFolder = async () => {
    setIsSelectingFolder(true)
    
    try {
      // Use Electron's dialog if available (for desktop app)
      if (window.electronAPI && window.electronAPI.selectFolder) {
        const result = await window.electronAPI.selectFolder()
        if (result && !result.canceled && result.filePaths && result.filePaths.length > 0) {
          const selectedPath = result.filePaths[0]
          
          // Validate the selected folder
          const validationResult = await window.electronAPI.validateComfyUIFolder(selectedPath)
          
          // Only set the path if validation passes
          if (validationResult.isValid) {
            setComfyUIPath(selectedPath, validationResult)
            
            // Sync to backend preferences
            try {
              const prefs = await fetch(`${WORKFLOW_BASE_URL}/preferences`).then(r => r.json())
              prefs.comfyuiPath = selectedPath
              await fetch(`${WORKFLOW_BASE_URL}/preferences`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(prefs)
              })
            } catch (error) {
              console.error('Error syncing ComfyUI path to backend:', error)
            }
          } else {
            // Show styled error modal for invalid folder
            setErrorModal({
              isOpen: true,
              title: 'Invalid ComfyUI Folder',
              message: validationResult.message
            })
          }
        }
      } else {
        // Fallback for web version - use input with directory attribute
        const input = document.createElement('input')
        input.type = 'file'
        input.webkitdirectory = true
        input.directory = true
        
        input.onchange = async (event) => {
          const files = event.target.files
          if (files && files.length > 0) {
            // Get the directory path from the first file
            const path = files[0].webkitRelativePath.split('/')[0]
            // For web version, we can't validate the folder structure
            // So we'll just set it and let the user know validation isn't available
            setComfyUIPath(path, {
              isValid: true,
              message: 'Folder selected (validation not available in web version)'
            })
            
            // Sync to backend preferences
            try {
              const prefs = await fetch(`${WORKFLOW_BASE_URL}/preferences`).then(r => r.json())
              prefs.comfyuiPath = path
              await fetch(`${WORKFLOW_BASE_URL}/preferences`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(prefs)
              })
            } catch (error) {
              console.error('Error syncing ComfyUI path to backend:', error)
            }
          }
        }
        
        input.click()
      }
    } catch (error) {
      console.error('Error selecting ComfyUI folder:', error)
    } finally {
      setIsSelectingFolder(false)
    }
  }

  const getComfyUIStatus = () => {
    if (settings.comfyuiPath && settings.comfyuiValidation && settings.comfyuiValidation.isValid) {
      return {
        status: 'connected',
        icon: CheckCircle,
        color: 'text-green-400',
        bgColor: 'bg-green-600/20',
        borderColor: 'border-green-600/30',
        message: 'ComfyUI folder configured and validated'
      }
    } else if (settings.comfyuiPath) {
      return {
        status: 'configured_but_invalid',
        icon: AlertCircle,
        color: 'text-red-400',
        bgColor: 'bg-red-600/20',
        borderColor: 'border-red-600/30',
        message: 'ComfyUI folder configured but validation failed'
      }
    } else {
      return {
        status: 'not_configured',
        icon: AlertCircle,
        color: 'text-yellow-400',
        bgColor: 'bg-yellow-600/20',
        borderColor: 'border-yellow-600/30',
        message: 'ComfyUI folder not configured'
      }
    }
  }

  const handleSelectOutputFolder = async () => {
    setIsSelectingOutputFolder(true)
    
    try {
      // Use Electron's dialog if available (for desktop app)
      if (window.electronAPI && window.electronAPI.selectFolder) {
        const result = await window.electronAPI.selectFolder()
        if (result && !result.canceled && result.filePaths && result.filePaths.length > 0) {
          const selectedPath = result.filePaths[0]
          setAIWorkflowsOutputFolder(selectedPath)
          
          // Sync to backend preferences
          try {
            const prefs = await fetch(`${WORKFLOW_BASE_URL}/preferences`).then(r => r.json())
            prefs.aiWorkflowsOutputFolder = selectedPath
            await fetch(`${WORKFLOW_BASE_URL}/preferences`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify(prefs)
            })
          } catch (error) {
            console.error('Error syncing output folder to backend:', error)
          }
        }
      } else {
        // Fallback for web version - use input with directory attribute
        const input = document.createElement('input')
        input.type = 'file'
        input.webkitdirectory = true
        input.directory = true
        
        input.onchange = async (event) => {
          const files = event.target.files
          if (files && files.length > 0) {
            // Get the directory path from the first file
            const path = files[0].webkitRelativePath.split('/')[0]
            setAIWorkflowsOutputFolder(path)
            
            // Sync to backend preferences
            try {
              const prefs = await fetch(`${WORKFLOW_BASE_URL}/preferences`).then(r => r.json())
              prefs.aiWorkflowsOutputFolder = path
              await fetch(`${WORKFLOW_BASE_URL}/preferences`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(prefs)
              })
            } catch (error) {
              console.error('Error syncing output folder to backend:', error)
            }
          }
        }
        
        input.click()
      }
    } catch (error) {
      console.error('Error selecting output folder:', error)
      setErrorModal({
        isOpen: true,
        title: 'Error Selecting Folder',
        message: `Failed to select output folder: ${error.message}`
      })
    } finally {
      setIsSelectingOutputFolder(false)
    }
  }

  const getOutputFolderStatus = () => {
    if (settings.aiWorkflowsOutputFolder) {
      return {
        status: 'configured',
        icon: CheckCircle,
        color: 'text-green-400',
        bgColor: 'bg-green-600/20',
        borderColor: 'border-green-600/30',
        message: 'AI Workflows output folder configured'
      }
    } else {
      return {
        status: 'not_configured',
        icon: AlertCircle,
        color: 'text-yellow-400',
        bgColor: 'bg-yellow-600/20',
        borderColor: 'border-yellow-600/30',
        message: 'AI Workflows output folder not configured'
      }
    }
  }

  const comfyuiStatus = getComfyUIStatus()
  const StatusIcon = comfyuiStatus.icon
  const outputFolderStatus = getOutputFolderStatus()
  const OutputFolderStatusIcon = outputFolderStatus.icon
  const toggleSection = (sectionKey) => {
    setExpandedSections(prev => ({ ...prev, [sectionKey]: !prev[sectionKey] }))
  }

  return (
    <div className="p-6 max-w-4xl mx-auto">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-blue-600/20 rounded-lg">
            <SettingsIcon className="h-6 w-6 text-blue-400" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-gray-100">Settings</h1>
            <p className="text-gray-400">Configure your application preferences and integrations</p>
          </div>
        </div>
      </div>

      {/* ComfyUI Configuration Section */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 mb-6">
        <button
          type="button"
          onClick={() => toggleSection('comfyui')}
          className="w-full flex items-center justify-between mb-2 text-left"
        >
          <div className="flex items-center gap-3">
            <div className="p-2 bg-purple-600/20 rounded-lg">
              <Server className="h-5 w-5 text-purple-400" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-gray-200">ComfyUI Integration</h2>
              <p className="text-sm text-gray-400">Configure ComfyUI folder for background processing</p>
            </div>
          </div>
          {expandedSections.comfyui ? <ChevronDown className="h-5 w-5 text-gray-400" /> : <ChevronRight className="h-5 w-5 text-gray-400" />}
        </button>

        {expandedSections.comfyui && <div className="space-y-4">
          {/* Status Display */}
          <div className={`flex items-center gap-3 p-4 rounded-lg border ${comfyuiStatus.bgColor} ${comfyuiStatus.borderColor}`}>
            <StatusIcon className={`h-5 w-5 ${comfyuiStatus.color}`} />
            <div className="flex-1">
              <p className={`text-sm font-medium ${comfyuiStatus.color}`}>
                {comfyuiStatus.message}
              </p>
              {settings.comfyuiPath && (
                <p className="text-xs text-gray-400 mt-1 font-mono">
                  {settings.comfyuiPath}
                </p>
              )}
            </div>
          </div>

          {/* ComfyUI Server URL */}
          <div className="space-y-2">
            <label className="block text-sm font-medium text-gray-300">
              ComfyUI Server URL
            </label>
            <div className="flex items-center gap-3">
              <input
                type="url"
                value={comfyuiServerUrl}
                onChange={(e) => handleComfyuiServerUrlChange(e.target.value)}
                placeholder="http://127.0.0.1:8188"
                className="flex-1 px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-purple-600 focus:border-transparent"
              />
              <button
                onClick={() => handleComfyuiServerUrlChange('http://127.0.0.1:8188')}
                className="px-3 py-2 text-gray-400 hover:text-gray-300 hover:bg-gray-700 rounded-lg font-medium transition-colors"
              >
                Reset
              </button>
            </div>
            <p className="text-xs text-gray-400">
              The URL where your ComfyUI server is running. Default is localhost:8188.
            </p>
          </div>

          {/* Folder Selection Button */}
          <div className="flex items-center gap-3">
            <button
              onClick={handleSelectComfyUIFolder}
              disabled={isSelectingFolder}
              className="flex items-center gap-2 px-4 py-2 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-700 disabled:text-gray-500 text-white rounded-lg font-medium transition-colors"
            >
              <FolderOpen className="h-4 w-4" />
              {isSelectingFolder ? 'Selecting...' : settings.comfyuiPath ? 'Change ComfyUI Folder' : 'Select ComfyUI Folder'}
            </button>
            
            {settings.comfyuiPath && (
              <button
                onClick={async () => {
                  setComfyUIPath(null, null)
                  // Sync to backend preferences
                  try {
                    const prefs = await fetch(`${WORKFLOW_BASE_URL}/preferences`).then(r => r.json())
                    prefs.comfyuiPath = null
                    await fetch(`${WORKFLOW_BASE_URL}/preferences`, {
                      method: 'POST',
                      headers: { 'Content-Type': 'application/json' },
                      body: JSON.stringify(prefs)
                    })
                  } catch (error) {
                    console.error('Error syncing ComfyUI path to backend:', error)
                  }
                }}
                className="px-3 py-2 text-gray-400 hover:text-red-400 hover:bg-red-600/20 rounded-lg font-medium transition-colors"
              >
                Clear
              </button>
            )}
          </div>

          {/* Help Text */}
          <div className="bg-gray-800 border border-gray-700 rounded-lg p-4">
            <h4 className="text-sm font-medium text-gray-300 mb-2">How to set up ComfyUI:</h4>
            <ol className="text-xs text-gray-400 space-y-1 list-decimal list-inside">
              <li>Download and install ComfyUI on your system</li>
              <li>Click "Select ComfyUI Folder" and choose the parent directory containing the ComfyUI folder</li>
              <li>The folder will be automatically validated for the ComfyUI subfolder and main.py file</li>
              <li>Only valid ComfyUI installations will be accepted</li>
              <li>The application will use this path to start ComfyUI in the background when needed</li>
            </ol>
          </div>
        </div>}
      </div>

      {/* AI Workflows Output Folder Configuration Section */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 mb-6">
        <button
          type="button"
          onClick={() => toggleSection('outputFolder')}
          className="w-full flex items-center justify-between mb-2 text-left"
        >
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-600/20 rounded-lg">
              <Bot className="h-5 w-5 text-blue-400" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-gray-200">AI Workflows Output Folder</h2>
              <p className="text-sm text-gray-400">Configure where generated videos from AI Workflows will be saved</p>
            </div>
          </div>
          {expandedSections.outputFolder ? <ChevronDown className="h-5 w-5 text-gray-400" /> : <ChevronRight className="h-5 w-5 text-gray-400" />}
        </button>

        {expandedSections.outputFolder && <div className="space-y-4">
          {/* Status Display */}
          <div className={`flex items-center gap-3 p-4 rounded-lg border ${outputFolderStatus.bgColor} ${outputFolderStatus.borderColor}`}>
            <OutputFolderStatusIcon className={`h-5 w-5 ${outputFolderStatus.color}`} />
            <div className="flex-1">
              <p className={`text-sm font-medium ${outputFolderStatus.color}`}>
                {outputFolderStatus.message}
              </p>
              {settings.aiWorkflowsOutputFolder && (
                <p className="text-xs text-gray-400 mt-1 font-mono">
                  {settings.aiWorkflowsOutputFolder}
                </p>
              )}
            </div>
          </div>

          {/* Folder Selection Button */}
          <div className="flex items-center gap-3">
            <button
              onClick={handleSelectOutputFolder}
              disabled={isSelectingOutputFolder}
              className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-700 disabled:text-gray-500 text-white rounded-lg font-medium transition-colors"
            >
              <FolderOpen className="h-4 w-4" />
              {isSelectingOutputFolder ? 'Selecting...' : settings.aiWorkflowsOutputFolder ? 'Change Output Folder' : 'Select Output Folder'}
            </button>
            
            {settings.aiWorkflowsOutputFolder && (
              <button
                onClick={async () => {
                  setAIWorkflowsOutputFolder(null)
                  // Sync to backend preferences
                  try {
                    const prefs = await fetch(`${WORKFLOW_BASE_URL}/preferences`).then(r => r.json())
                    prefs.aiWorkflowsOutputFolder = null
                    await fetch(`${WORKFLOW_BASE_URL}/preferences`, {
                      method: 'POST',
                      headers: { 'Content-Type': 'application/json' },
                      body: JSON.stringify(prefs)
                    })
                  } catch (error) {
                    console.error('Error syncing output folder to backend:', error)
                  }
                }}
                className="px-3 py-2 text-gray-400 hover:text-red-400 hover:bg-red-600/20 rounded-lg font-medium transition-colors"
              >
                Clear
              </button>
            )}
          </div>

          {/* Help Text */}
          <div className="bg-gray-800 border border-gray-700 rounded-lg p-4">
            <h4 className="text-sm font-medium text-gray-300 mb-2">About AI Workflows Output Folder:</h4>
            <ul className="text-xs text-gray-400 space-y-1 list-disc list-inside">
              <li>All videos generated by AI Workflows will be saved to this folder</li>
              <li>You must configure this folder before using AI Workflows</li>
              <li>The folder will be created automatically if it doesn't exist</li>
              <li>Make sure you have write permissions for the selected folder</li>
            </ul>
          </div>
        </div>}
      </div>

      {/* AI Prompt Generation (LLM Configuration) */}
      {isAuthenticated && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 mb-6">
          <button
            type="button"
            onClick={() => toggleSection('llm')}
            className="w-full flex items-center justify-between mb-2 text-left"
          >
            <div className="flex items-center gap-3">
              <div className="p-2 bg-amber-600/20 rounded-lg">
                <Key className="h-5 w-5 text-amber-400" />
              </div>
              <div>
                <h2 className="text-lg font-semibold text-gray-200">AI Prompt Generation</h2>
                <p className="text-sm text-gray-400">Choose how prompts are generated for your AI Workflows</p>
              </div>
            </div>
            {expandedSections.llm ? <ChevronDown className="h-5 w-5 text-gray-400" /> : <ChevronRight className="h-5 w-5 text-gray-400" />}
          </button>

          {expandedSections.llm && (
          llmLoading ? (
            <div className="flex items-center gap-2 text-gray-400 py-4">
              <Loader2 className="h-4 w-4 animate-spin" />
              <span className="text-sm">Loading configuration...</span>
            </div>
          ) : (
            <div className="space-y-5">
              {/* Provider Selection */}
              <div className="space-y-3">
                <label className="block text-sm font-medium text-gray-300">Provider</label>
                <div className="grid grid-cols-1 gap-3">
                  {/* Platform AI option */}
                  <button
                    type="button"
                    onClick={() => setLlmProvider('platform')}
                    className={`flex items-start gap-3 p-4 rounded-lg border text-left transition-colors ${
                      llmProvider === 'platform'
                        ? 'border-blue-500 bg-blue-600/10'
                        : 'border-gray-700 bg-gray-800 hover:border-gray-600'
                    }`}
                  >
                    <div className={`mt-0.5 w-4 h-4 rounded-full border-2 flex items-center justify-center ${
                      llmProvider === 'platform' ? 'border-blue-500' : 'border-gray-600'
                    }`}>
                      {llmProvider === 'platform' && <div className="w-2 h-2 rounded-full bg-blue-500" />}
                    </div>
                    <div>
                      <p className="text-sm font-medium text-gray-200">Platform AI (Default)</p>
                      <p className="text-xs text-gray-400 mt-1">Use ComfyRunner's AI. Requires a subscription or trial credits.</p>
                    </div>
                  </button>

                  {/* Own OpenAI Key option */}
                  <button
                    type="button"
                    onClick={() => setLlmProvider('openai')}
                    className={`flex items-start gap-3 p-4 rounded-lg border text-left transition-colors ${
                      llmProvider === 'openai'
                        ? 'border-amber-500 bg-amber-600/10'
                        : 'border-gray-700 bg-gray-800 hover:border-gray-600'
                    }`}
                  >
                    <div className={`mt-0.5 w-4 h-4 rounded-full border-2 flex items-center justify-center ${
                      llmProvider === 'openai' ? 'border-amber-500' : 'border-gray-600'
                    }`}>
                      {llmProvider === 'openai' && <div className="w-2 h-2 rounded-full bg-amber-500" />}
                    </div>
                    <div>
                      <p className="text-sm font-medium text-gray-200">OpenAI Models</p>
                      <p className="text-xs text-gray-400 mt-1">Use your own ChatGPT API key. You pay OpenAI directly — no subscription needed.</p>
                    </div>
                  </button>

                  {/* Custom LLM Endpoint option */}
                  <button
                    type="button"
                    onClick={() => setLlmProvider('custom')}
                    className={`flex items-start gap-3 p-4 rounded-lg border text-left transition-colors ${
                      llmProvider === 'custom'
                        ? 'border-emerald-500 bg-emerald-600/10'
                        : 'border-gray-700 bg-gray-800 hover:border-gray-600'
                    }`}
                  >
                    <div className={`mt-0.5 w-4 h-4 rounded-full border-2 flex items-center justify-center ${
                      llmProvider === 'custom' ? 'border-emerald-500' : 'border-gray-600'
                    }`}>
                      {llmProvider === 'custom' && <div className="w-2 h-2 rounded-full bg-emerald-500" />}
                    </div>
                    <div>
                      <p className="text-sm font-medium text-gray-200">Custom LLM Endpoint</p>
                      <p className="text-xs text-gray-400 mt-1">Use any OpenAI-compatible API (e.g. local LLM, Ollama, LM Studio, Together AI). No subscription needed.</p>
                    </div>
                  </button>
                </div>
              </div>

              {/* Configuration fields (shown for openai and custom) */}
              {(llmProvider === 'openai' || llmProvider === 'custom') && (() => {
                const hasConfigForThisProvider = llmConfig && llmConfig.provider === llmProvider
                const apiKeyStatus = !llmConfig
                  ? 'No key saved'
                  : llmConfig.is_active
                    ? 'Active'
                    : 'Saved, inactive'
                const isShowingMaskedKey = hasConfigForThisProvider && llmApiKey === '' && !llmApiKeyEditing
                const apiKeyDisplayValue = llmApiKey !== '' ? llmApiKey : (isShowingMaskedKey ? (llmConfig?.api_key_masked ?? '') : '')

                return (
                <div className="space-y-4 pt-2">
                  {/* API Key */}
                  <div className="space-y-2">
                    <label className="block text-sm font-medium text-gray-300">
                      API Key
                      <span className={`ml-2 text-xs font-normal ${apiKeyStatus === 'Active' ? 'text-green-400' : 'text-gray-500'}`}>
                        — {apiKeyStatus}
                      </span>
                    </label>
                    <div className="flex items-center gap-2">
                      <input
                        ref={llmApiKeyInputRef}
                        type={isShowingMaskedKey ? 'text' : 'password'}
                        value={apiKeyDisplayValue}
                        readOnly={isShowingMaskedKey}
                        onChange={(e) => setLlmApiKey(e.target.value)}
                        onFocus={() => isShowingMaskedKey && setLlmApiKey('')}
                        placeholder={llmProvider === 'openai' ? 'sk-proj-...' : 'Your API key'}
                        className="flex-1 px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-amber-600 focus:border-transparent read-only:opacity-90 read-only:cursor-default"
                      />
                      {isShowingMaskedKey && (
                        <button
                          type="button"
                          onClick={() => { setLlmApiKeyEditing(true); setLlmApiKey(''); setTimeout(() => llmApiKeyInputRef.current?.focus(), 0) }}
                          className="px-3 py-2 text-amber-400 hover:text-amber-300 hover:bg-amber-600/10 rounded-lg text-sm font-medium whitespace-nowrap"
                        >
                          Change
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Base URL (custom only) */}
                  {llmProvider === 'custom' && (
                    <div className="space-y-2">
                      <label className="block text-sm font-medium text-gray-300">
                        Base URL
                        {hasConfigForThisProvider && (
                          <span className={`ml-2 text-xs font-normal ${llmConfig?.is_active ? 'text-green-400' : 'text-gray-500'}`}>
                            — {llmConfig?.is_active ? 'Active' : 'Saved, inactive'}
                          </span>
                        )}
                      </label>
                      <input
                        type="url"
                        value={llmBaseUrl}
                        onChange={(e) => setLlmBaseUrl(e.target.value)}
                        placeholder="http://localhost:11434/v1"
                        className="w-full px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-emerald-600 focus:border-transparent"
                      />
                      <p className="text-xs text-gray-400">Must be an OpenAI-compatible endpoint (e.g. Ollama, LM Studio, Together AI).</p>
                    </div>
                  )}

                  {/* Model override */}
                  <div className="space-y-2">
                    <label className="block text-sm font-medium text-gray-300">Model (optional)</label>
                    <input
                      type="text"
                      value={llmModel}
                      onChange={(e) => setLlmModel(e.target.value)}
                      placeholder={llmProvider === 'openai' ? 'gpt-4o-mini (default)' : 'e.g. llama3, mistral, etc.'}
                      className="w-full px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-amber-600 focus:border-transparent"
                    />
                    <p className="text-xs text-gray-400">Override the model used for prompt generation. Leave empty to use the default.</p>
                  </div>

                  {/* Action buttons */}
                  <div className="flex items-center gap-3 pt-2">
                    <button
                      onClick={handleSaveLlmConfig}
                      disabled={llmSaving}
                      className="flex items-center gap-2 px-4 py-2 bg-amber-600 hover:bg-amber-700 disabled:bg-gray-700 disabled:text-gray-500 text-white rounded-lg font-medium transition-colors"
                    >
                      {llmSaving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Key className="h-4 w-4" />}
                      {llmSaving ? 'Saving...' : 'Save & Activate'}
                    </button>

                    {llmConfig && (
                      <>
                        <button
                          onClick={handleTestLlmConnection}
                          disabled={llmTesting}
                          className="flex items-center gap-2 px-4 py-2 bg-gray-700 hover:bg-gray-600 disabled:bg-gray-800 disabled:text-gray-500 text-white rounded-lg font-medium transition-colors"
                        >
                          {llmTesting ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle className="h-4 w-4" />}
                          {llmTesting ? 'Testing...' : 'Test Connection'}
                        </button>
                        <button
                          onClick={handleDeleteLlmConfig}
                          disabled={llmSaving}
                          className="flex items-center gap-2 px-3 py-2 text-red-400 hover:text-red-300 hover:bg-red-600/20 rounded-lg font-medium transition-colors"
                        >
                          <Trash2 className="h-4 w-4" />
                          Delete
                        </button>
                      </>
                    )}
                  </div>
                </div>
                )
              })()}

              {/* Switch back to platform */}
              {llmProvider === 'platform' && savedLlmProvider !== 'platform' && (
                <div className="pt-2">
                  <button
                    onClick={handleSaveLlmConfig}
                    disabled={llmSaving}
                    className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-700 disabled:text-gray-500 text-white rounded-lg font-medium transition-colors"
                  >
                    {llmSaving ? <Loader2 className="h-4 w-4 animate-spin" /> : <ToggleLeft className="h-4 w-4" />}
                    {llmSaving ? 'Switching...' : 'Switch to Platform AI'}
                  </button>
                </div>
              )}

              {/* Info box */}
              <div className="bg-gray-800 border border-gray-700 rounded-lg p-4">
                <h4 className="text-sm font-medium text-gray-300 mb-2">About AI Prompt Generation:</h4>
                <ul className="text-xs text-gray-400 space-y-1 list-disc list-inside">
                  <li><strong>Platform AI</strong> uses ComfyRunner's built-in AI and counts against your subscription limits (5 free trials, then subscription required)</li>
                  <li><strong>Your OpenAI API Key</strong> lets you use your own ChatGPT account — you pay OpenAI directly and have unlimited prompt generations</li>
                  <li><strong>Custom LLM Endpoint</strong> lets you use any OpenAI-compatible API (local models, cloud providers) — completely free and unlimited</li>
                  <li>Your API key is stored securely on the server and never exposed to the browser</li>
                </ul>
              </div>
            </div>
          )
          )}
        </div>
      )}

      {isAuthenticated && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 mb-6">
          <button
            type="button"
            onClick={() => toggleSection('youtube')}
            className="w-full flex items-center justify-between mb-2 text-left"
          >
            <div className="flex items-center gap-3">
              <div className="p-2 bg-red-600/20 rounded-lg">
                <Youtube className="h-5 w-5 text-red-400" />
              </div>
              <div>
                <h2 className="text-lg font-semibold text-gray-200">YouTube Auto Upload</h2>
                <p className="text-sm text-gray-400">Connect your YouTube account for automatic workflow uploads</p>
              </div>
            </div>
            {expandedSections.youtube ? <ChevronDown className="h-5 w-5 text-gray-400" /> : <ChevronRight className="h-5 w-5 text-gray-400" />}
          </button>

          {expandedSections.youtube && <div className="space-y-4">
            <div className={`flex items-center gap-3 p-4 rounded-lg border ${youtubeStatus.connected ? 'bg-green-600/20 border-green-600/30' : 'bg-yellow-600/20 border-yellow-600/30'}`}>
              <CheckCircle className={`h-5 w-5 ${youtubeStatus.connected ? 'text-green-400' : 'text-yellow-400'}`} />
              <div className="flex-1">
                <p className={`text-sm font-medium ${youtubeStatus.connected ? 'text-green-400' : 'text-yellow-400'}`}>
                  {youtubeStatus.connected ? 'YouTube account connected' : 'YouTube account not connected'}
                </p>
                {youtubeStatus.connected && youtubeStatus.channel_title && (
                  <p className="text-xs text-gray-400 mt-1">{youtubeStatus.channel_title}</p>
                )}
              </div>
            </div>

            <div className="flex items-center gap-3">
              {!youtubeStatus.connected ? (
                <button
                  onClick={handleConnectYouTube}
                  disabled={youtubeConnecting}
                  className="flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-700 disabled:bg-gray-700 disabled:text-gray-500 text-white rounded-lg font-medium transition-colors"
                >
                  {youtubeConnecting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Youtube className="h-4 w-4" />}
                  {youtubeConnecting ? 'Connecting...' : 'Connect YouTube'}
                </button>
              ) : (
                <button
                  onClick={handleDisconnectYouTube}
                  disabled={youtubeLoading}
                  className="flex items-center gap-2 px-4 py-2 bg-gray-700 hover:bg-gray-600 disabled:bg-gray-800 disabled:text-gray-500 text-white rounded-lg font-medium transition-colors"
                >
                  {youtubeLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Youtube className="h-4 w-4" />}
                  Disconnect
                </button>
              )}
            </div>

            <div className="border border-gray-700 rounded-lg p-4 bg-gray-800/40">
              <label htmlFor="youtube-auto-upload-privacy" className="block text-sm font-medium text-gray-300 mb-1">
                Auto-upload visibility
              </label>
              <p className="text-xs text-gray-500 mb-3">
                Applies to workflow runs that upload to YouTube (not videos saved locally).
              </p>
              <div className="flex items-center gap-3 flex-wrap">
                <select
                  id="youtube-auto-upload-privacy"
                  value={youtubeAutoUploadPrivacy}
                  disabled={youtubePrivacySaving}
                  onChange={(e) => handleYoutubeAutoUploadPrivacyChange(e.target.value)}
                  className="bg-gray-900 border border-gray-600 text-gray-200 text-sm rounded-lg px-3 py-2 min-w-[220px] focus:outline-none focus:ring-2 focus:ring-red-500/40 focus:border-red-500 disabled:opacity-50"
                >
                  <option value="private">Private</option>
                  <option value="public">Public</option>
                </select>
                {youtubePrivacySaving && <Loader2 className="h-4 w-4 animate-spin text-gray-400 shrink-0" aria-hidden />}
              </div>
            </div>
          </div>}
        </div>
      )}

      {/* App updates (Electron only) */}
      {window.electronAPI?.checkForUpdates && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 mb-6">
          <button
            type="button"
            onClick={() => toggleSection('updates')}
            className="w-full flex items-center justify-between mb-2 text-left"
          >
            <div className="flex items-center gap-3">
              <div className="p-2 bg-green-600/20 rounded-lg">
                <Download className="h-5 w-5 text-green-400" />
              </div>
              <div>
                <h2 className="text-lg font-semibold text-gray-200">App updates</h2>
                <p className="text-sm text-gray-400">
                  {appVersion ? `Current version: v${appVersion}` : 'Check for new versions'}
                </p>
              </div>
            </div>
            {expandedSections.updates ? <ChevronDown className="h-5 w-5 text-gray-400" /> : <ChevronRight className="h-5 w-5 text-gray-400" />}
          </button>
          {expandedSections.updates && (
            <>
              <div className="flex items-center gap-3 flex-wrap">
                <button
                  onClick={async () => {
                    setUpdateStatus('checking')
                    setUpdateError(null)
                    await window.electronAPI.checkForUpdates()
                  }}
                  disabled={updateStatus === 'checking'}
                  className="flex items-center gap-2 px-4 py-2 bg-green-600 hover:bg-green-700 disabled:bg-gray-700 disabled:text-gray-500 text-white rounded-lg font-medium transition-colors"
                >
                  <Download className="h-4 w-4" />
                  {updateStatus === 'checking' ? 'Checking...' : 'Check for updates'}
                </button>
                {updateStatus === 'available' && updateVersion && (
                  <span className="text-sm text-green-400">Update v{updateVersion} available. Downloading...</span>
                )}
                {updateStatus === 'downloaded' && updateVersion && (
                  <span className="text-sm text-green-400">Update v{updateVersion} downloaded. Close the app to install.</span>
                )}
                {updateStatus === 'not-available' && (
                  <span className="text-sm text-gray-400">You’re on the latest version.</span>
                )}
                {updateStatus === 'error' && updateError && (
                  <span className="text-sm text-red-400" title={updateError}>Update check failed.</span>
                )}
              </div>
              {window.electronAPI?.openLogFolder && (
                <div className="mt-4 pt-4 border-t border-gray-700">
                  <p className="text-xs text-gray-400 mb-2">
                    Logs (e.g. app-updater.log, workflow-server.log) are written to the app data folder. If an update fails, open the folder and check app-updater.log for details.
                  </p>
                  <button
                    type="button"
                    onClick={() => window.electronAPI.openLogFolder()}
                    className="text-sm text-green-400 hover:text-green-300 underline"
                  >
                    Open log folder
                  </button>
                </div>
              )}
            </>
          )}
        </div>
      )}

      {/* Error Modal */}
      <ErrorModal
        isOpen={errorModal.isOpen}
        onClose={() => setErrorModal({ isOpen: false, title: '', message: '' })}
        title={errorModal.title}
        message={errorModal.message}
      />

      {/* Success Modal */}
      <SuccessModal
        isOpen={successModal.isOpen}
        onClose={() => setSuccessModal({ isOpen: false, title: '', message: '' })}
        title={successModal.title}
        message={successModal.message}
      />

    </div>
  )
}


