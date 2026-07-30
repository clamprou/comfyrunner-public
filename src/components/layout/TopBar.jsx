import React, { useState, useEffect } from 'react'
import { Minus, X, User, Zap, Crown, Square } from 'lucide-react'
import { useAuth } from '../../contexts/AuthContext.jsx'

// Custom restore icon - two overlapping squares (like standard restore button)
// The back square is hidden where it overlaps with the front square
// Back square is at top right, front square is at bottom left
const RestoreIcon = ({ size = 16 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 16 16"
    fill="none"
    stroke="currentColor"
    strokeWidth="1.5"
    strokeLinecap="square"
    strokeLinejoin="miter"
  >
    {/* Back square - top right (x=5, y=2, width=9, height=9, extends to x=14, y=11) */}
    {/* Front square - bottom left (x=2, y=5, width=9, height=9, extends to x=11, y=14) */}
    {/* Overlap area: x=5 to 11, y=5 to 11 */}
    {/* Top edge (complete, from x=5 to x=14) */}
    <line x1="5" y1="2" x2="14" y2="2" />
    {/* Right edge (complete, from y=2 to y=11) */}
    <line x1="14" y1="2" x2="14" y2="11" />
    {/* Bottom edge (visible part from x=14 to x=11, rest hidden by overlap) */}
    <line x1="14" y1="11" x2="11" y2="11" />
    {/* Left edge (visible part from y=2 to y=5, rest hidden by overlap) */}
    <line x1="5" y1="2" x2="5" y2="5" />
    {/* Front square - bottom left (complete, drawn on top) */}
    <rect x="2" y="5" width="9" height="9" />
  </svg>
)

export default function TopBar() {
  const { subscriptionStatus, isAuthenticated } = useAuth()
  const [isMaximized, setIsMaximized] = useState(false)
  const [appVersion, setAppVersion] = useState(
    typeof import.meta.env.VITE_APP_VERSION === 'string' ? import.meta.env.VITE_APP_VERSION : null
  )

  // App version: from Electron when available, else from build-time env
  useEffect(() => {
    if (window.electronAPI?.getVersion) {
      window.electronAPI.getVersion().then(setAppVersion).catch(() => {})
    }
  }, [])

  // Check window state on mount and when window state changes
  useEffect(() => {
    const checkMaximized = async () => {
      if (window.electronAPI && window.electronAPI.isMaximized) {
        const maximized = await window.electronAPI.isMaximized()
        setIsMaximized(maximized)
      }
    }
    
    checkMaximized()
    
    // Check periodically for window state changes
    const interval = setInterval(checkMaximized, 500)
    
    return () => clearInterval(interval)
  }, [])

  const handleMinimizeClick = () => {
    if (window.electronAPI && window.electronAPI.minimizeWindow) {
      window.electronAPI.minimizeWindow()
    }
  }

  const handleRestoreClick = async () => {
    if (window.electronAPI && window.electronAPI.restoreWindow) {
      await window.electronAPI.restoreWindow()
      // Update state after a short delay
      setTimeout(async () => {
        if (window.electronAPI && window.electronAPI.isMaximized) {
          const maximized = await window.electronAPI.isMaximized()
          setIsMaximized(maximized)
        }
      }, 100)
    }
  }

  const handleCloseClick = () => {
    if (window.electronAPI && window.electronAPI.closeWindow) {
      window.electronAPI.closeWindow()
    }
  }

  // Plan display (trial, basic, plus, pro) – text + icon only, no button styling
  const getPlanInfo = () => {
    if (!isAuthenticated || !subscriptionStatus) {
      return { plan: 'Trial', icon: User, textColor: 'text-gray-400', iconColor: 'text-gray-500' }
    }

    const plan = subscriptionStatus.subscription_plan
    if (!plan || plan === 'trial') {
      return { plan: 'Trial', icon: User, textColor: 'text-gray-400', iconColor: 'text-gray-500' }
    }

    switch (plan) {
      case 'basic':
        return { plan: 'Basic', icon: Zap, textColor: 'text-blue-400', iconColor: 'text-blue-400' }
      case 'plus':
        return { plan: 'Plus', icon: Crown, textColor: 'text-purple-400', iconColor: 'text-purple-400' }
      case 'pro':
        return { plan: 'Pro', icon: Crown, textColor: 'text-yellow-400', iconColor: 'text-yellow-400' }
      default:
        return { plan: 'Trial', icon: User, textColor: 'text-gray-400', iconColor: 'text-gray-500' }
    }
  }

  const planInfo = getPlanInfo()
  const PlanIcon = planInfo.icon

  return (
    <div 
      className="flex items-center justify-between h-12 bg-gray-900 border-b border-gray-700 px-4 shadow-lg"
      style={{ 
        WebkitAppRegion: 'drag',
        appRegion: 'drag'
      }}
    >
      {/* Left side - Logo/App Name */}
      <div className="flex items-center gap-2">
        <img
          src="./comfyrunner.png"
          alt="ComfyRunner"
          className="h-8 w-8 object-contain flex-shrink-0"
        />
        <div className="flex items-baseline gap-2">
          <h1 className="text-lg font-semibold text-white">ComfyRunner</h1>
          {appVersion && (
            <span className="text-xs text-gray-500 font-normal" title={`Version ${appVersion}`}>
              v{appVersion}
            </span>
          )}
        </div>
      </div>

      {/* Right side - Controls */}
      <div className="flex items-center space-x-2">
        {/* Current plan – text + icon only, like pricing page */}
        {isAuthenticated && (
          <div
            className={`flex items-center gap-1.5 text-sm font-medium ${planInfo.textColor}`}
            style={{ WebkitAppRegion: 'no-drag', appRegion: 'no-drag' }}
            title={planInfo.plan}
          >
            <PlanIcon size={14} className={planInfo.iconColor} />
            <span>{planInfo.plan}</span>
          </div>
        )}

        {/* Separator */}
        <div className="w-px h-6 bg-gray-600 mx-2" />

        {/* Window Controls */}
        <button
          onClick={handleMinimizeClick}
          className="p-2 rounded-md hover:bg-gray-700 text-gray-300 hover:text-white transition-colors duration-200"
          style={{ WebkitAppRegion: 'no-drag', appRegion: 'no-drag' }}
          title="Minimize"
        >
          <Minus size={16} />
        </button>

        <button
          onClick={handleRestoreClick}
          className="p-2 rounded-md hover:bg-gray-700 text-gray-300 hover:text-white transition-colors duration-200"
          style={{ WebkitAppRegion: 'no-drag', appRegion: 'no-drag' }}
          title={isMaximized ? 'Restore' : 'Maximize'}
        >
          {isMaximized ? <RestoreIcon size={12} /> : <Square size={12} />}
        </button>

        <button
          onClick={handleCloseClick}
          className="p-2 rounded-md hover:bg-red-600 text-gray-300 hover:text-white transition-colors duration-200"
          style={{ WebkitAppRegion: 'no-drag', appRegion: 'no-drag' }}
          title="Close"
        >
          <X size={16} />
        </button>
      </div>
    </div>
  )
}
