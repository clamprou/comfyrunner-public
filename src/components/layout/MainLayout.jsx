/**
 * MainLayout
 *
 * Shell layout for the authenticated app: TopBar, Sidebar, and Outlet for
 * nested routes. Holds ComfyUI connection state and modal.
 */

import React, { useState, useEffect } from 'react'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import { ImageIcon, Film, Type, Settings as SettingsIcon, Bot, MessageCircle } from 'lucide-react'
import { TopBar, Sidebar, UpdateNotification } from './index.js'
import { ComfyUIConnectionModal, FeedbackModal } from '../modals/index.js'
import { StripeCheckoutListener } from '../subscription/index.js'
import { useComfyUI, useSettings } from '../../hooks/index.js'
import { ROUTES, ROUTE_PATHS } from '../../constants/routes.js'

const SIDEBAR_ITEMS = [
  { key: ROUTES.AI_COMPOSER, label: 'AI Workflows', icon: Bot, group: 'ai' },
  { key: ROUTES.TEXT_TO_IMAGE, label: 'Text to Image', icon: ImageIcon, group: 'manual' },
  { key: ROUTES.IMAGE_TO_VIDEO, label: 'Image to Video', icon: Film, group: 'manual' },
  { key: ROUTES.TEXT_TO_VIDEO, label: 'Text to Video', icon: Type, group: 'manual' },
  { key: ROUTES.SETTINGS, label: 'Settings', icon: SettingsIcon, group: 'settings' },
]

export default function MainLayout() {
  const [collapsed, setCollapsed] = useState(false)
  const [feedbackModalOpen, setFeedbackModalOpen] = useState(false)
  const location = useLocation()
  const navigate = useNavigate()
  const prevPathRef = React.useRef(location.pathname)

  const {
    isComfyUIConnected,
    showConnectionModal,
    checkConnection,
    markConnectionSuccess,
  } = useComfyUI()
  const { getComfyUIPath } = useSettings()

  const currentPath = location.pathname || '/'
  const isOnSettings = currentPath === ROUTE_PATHS[ROUTES.SETTINGS]
  const comfyuiPath = getComfyUIPath()
  const comfyuiFolderNotSet = !comfyuiPath || (typeof comfyuiPath === 'string' && !comfyuiPath.trim())
  // Show modal when: ComfyUI folder not set OR (folder set but server not connected), and not on Settings
  const shouldShowModal = !isOnSettings && (comfyuiFolderNotSet || !isComfyUIConnected)

  useEffect(() => {
    const prev = prevPathRef.current
    prevPathRef.current = currentPath
    // Only run connection check when folder is set and user left Settings
    if (comfyuiPath && prev === ROUTE_PATHS[ROUTES.SETTINGS] && currentPath !== ROUTE_PATHS[ROUTES.SETTINGS] && !isComfyUIConnected) {
      checkConnection()
    }
  }, [currentPath, isComfyUIConnected, checkConnection, comfyuiPath])

  const handleOpenSettings = () => {
    navigate(ROUTE_PATHS[ROUTES.SETTINGS])
  }

  return (
    <>
      <StripeCheckoutListener />
      <div className="app-shell flex flex-col bg-gray-950">
        <ComfyUIConnectionModal
          isOpen={shouldShowModal}
          folderNotSet={comfyuiFolderNotSet}
          onConnectionSuccess={markConnectionSuccess}
          onOpenSettings={handleOpenSettings}
        />
        <div className="flex flex-col h-screen">
          <TopBar />
          {window.electronAPI?.quitAndInstall && <UpdateNotification />}
          <div className={`flex flex-1 overflow-hidden min-h-0 ${shouldShowModal ? 'pointer-events-none opacity-50' : ''}`}>
            <Sidebar
              items={SIDEBAR_ITEMS}
              collapsed={collapsed}
              onToggleCollapse={() => setCollapsed((c) => !c)}
              disableNavExceptSettings={shouldShowModal}
            />
            <div className="flex-1 overflow-auto min-h-0 relative">
              <Outlet />
              <button
                type="button"
                onClick={() => setFeedbackModalOpen(true)}
                className="fixed bottom-4 right-4 flex items-center gap-1.5 text-xs text-gray-500 hover:text-gray-400 transition-colors"
              >
                <MessageCircle className="h-3.5 w-3.5 shrink-0" aria-hidden />
                <span>Send feedback</span>
              </button>
            </div>
          </div>
        </div>
        <FeedbackModal isOpen={feedbackModalOpen} onClose={() => setFeedbackModalOpen(false)} />
      </div>
    </>
  )
}
