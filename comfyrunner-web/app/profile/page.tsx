'use client'

import { useState, useEffect, useRef } from 'react'
import { useRouter } from 'next/navigation'
import { useAuth } from '@/contexts/AuthContext'
import { getToken } from '@/lib/auth'
import AccountInfoCard from '@/components/profile/AccountInfoCard'
import SubscriptionSection from '@/components/profile/SubscriptionSection'
import { useProfileEffects } from '@/hooks/useProfileEffects'
import { useSubscriptionManagement } from '@/hooks/useSubscriptionManagement'
import { useAccountDeletion } from '@/hooks/useAccountDeletion'
import ProfileModals from './components/ProfileModals'
import DangerZone from './components/DangerZone'
import LoadingState from './components/LoadingState'
import ErrorDisplay from './components/ErrorDisplay'

export default function ProfilePage() {
  const router = useRouter()
  const { user, isAuthenticated, isLoading: authLoading, subscriptionStatus, refreshSubscriptionStatus, logout } = useAuth()
  const [userInfo, setUserInfo] = useState<{ id: string; email: string; email_verified: boolean } | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [showSuccessModal, setShowSuccessModal] = useState(false)
  const [successMessage, setSuccessMessage] = useState('')
  const [showReauthConfirm, setShowReauthConfirm] = useState(false)
  const [waitingForAuth, setWaitingForAuth] = useState(false)
  const waitTimeoutRef = useRef<NodeJS.Timeout | null>(null)
  // Use refs to track latest auth state for timeout callback
  const isAuthenticatedRef = useRef(isAuthenticated)
  const userRef = useRef(user)
  const authLoadingRef = useRef(authLoading)

  // Keep refs in sync with current values
  useEffect(() => {
    isAuthenticatedRef.current = isAuthenticated
    userRef.current = user
    authLoadingRef.current = authLoading
  }, [isAuthenticated, user, authLoading])

  // Custom hooks for separated concerns
  useProfileEffects({
    isAuthenticated,
    authLoading,
    user,
    refreshSubscriptionStatus,
    setUserInfo,
    setIsLoading,
    setShowReauthConfirm,
  })

  // Handle race condition: if there's a token but user hasn't loaded yet, wait a bit
  useEffect(() => {
    // Clear any pending timeout
    if (waitTimeoutRef.current) {
      clearTimeout(waitTimeoutRef.current)
      waitTimeoutRef.current = null
    }

    // If auth is loading, keep waiting
    if (authLoading) {
      setWaitingForAuth(true)
      return
    }

    // If authenticated and user exists, we're good - stop waiting immediately
    if (isAuthenticated && user) {
      setWaitingForAuth(false)
      // Clear any pending timeout since we're authenticated now
      if (waitTimeoutRef.current) {
        clearTimeout(waitTimeoutRef.current)
        waitTimeoutRef.current = null
      }
      return
    }

    // If not authenticated but there's a token, we might be in the middle of login
    // Wait a bit before giving up - this handles the race condition
    if (!isAuthenticated || !user) {
      const token = getToken()
      if (token) {
        // Token exists but user not loaded yet - wait longer to allow state to update
        setWaitingForAuth(true)
        waitTimeoutRef.current = setTimeout(() => {
          // After timeout, check current state (not closure values)
          // If still not authenticated, stop waiting - useProfileEffects will handle redirect
          const currentToken = getToken()
          if (!currentToken || (!isAuthenticatedRef.current && !userRef.current)) {
            setWaitingForAuth(false)
          } else if (isAuthenticatedRef.current && userRef.current) {
            // Auth succeeded! Stop waiting
            setWaitingForAuth(false)
          }
        }, 1000) // Increased to 1 second to give more time for state updates
      } else {
        // No token, definitely not authenticated - but still wait a tiny bit
        // to avoid flickering if token was just removed
        setWaitingForAuth(true)
        waitTimeoutRef.current = setTimeout(() => {
          setWaitingForAuth(false)
        }, 100)
      }
    }

    // Cleanup timeout on unmount or when auth state changes
    return () => {
      if (waitTimeoutRef.current) {
        clearTimeout(waitTimeoutRef.current)
        waitTimeoutRef.current = null
      }
    }
  }, [isAuthenticated, authLoading, user])

  const {
    isCreatingCheckout,
    isCreatingPortal,
    showUpgradeConfirm,
    pendingUpgradePlan,
    setShowUpgradeConfirm,
    setPendingUpgradePlan,
    handleUpgradeClick,
    handleUpgradeConfirm,
    handleManageSubscription,
  } = useSubscriptionManagement({
    subscriptionStatus,
    refreshSubscriptionStatus,
    setError,
    setSuccessMessage,
    setShowSuccessModal,
  })

  const {
    showDeleteConfirm,
    deletePassword,
    isDeleting,
    deleteError,
    isOAuthUser,
    isReauthing,
    setShowDeleteConfirm,
    setDeletePassword,
    setDeleteError,
    handleDeleteClick,
    handleDeleteAccount,
  } = useAccountDeletion({
    logout,
    setError,
    setSuccessMessage,
    setShowSuccessModal,
    showReauthConfirm,
    setShowReauthConfirm,
  })

  // Determine which deletion modal to show
  const showDeletionModal = showReauthConfirm || showDeleteConfirm

  const handleLogout = () => {
    logout()
    router.push('/')
  }

  const handleCloseUpgradeConfirm = () => {
    setShowUpgradeConfirm(false)
    setPendingUpgradePlan(null)
  }

  const handleCloseSuccessModal = async () => {
    setShowSuccessModal(false)
    setSuccessMessage('')
    // Refresh subscription status when closing success modal to ensure UI shows updated plan
    await refreshSubscriptionStatus()
  }

  const handleCloseDeletionModal = () => {
    if (showReauthConfirm) {
      setShowReauthConfirm(false)
      setDeleteError(null)
    }
    if (showDeleteConfirm) {
      setShowDeleteConfirm(false)
      setDeletePassword('')
      setDeleteError(null)
    }
  }

  const handlePasswordChange = (password: string) => {
    setDeletePassword(password)
    setDeleteError(null)
  }

  // Show loading state while checking authentication or waiting for auth to settle
  // Always show loading if we're waiting for auth to settle - never return null
  // This prevents Next.js from doing any unwanted navigation
  if (authLoading || isLoading || waitingForAuth) {
    return <LoadingState />
  }

  // Only check authentication after we've stopped waiting
  // If still not authenticated after waiting, useProfileEffects will handle redirect
  // But we still show loading to prevent any navigation issues
  if (!isAuthenticated || !user) {
    // Keep showing loading instead of returning null
    // The redirect will be handled by useProfileEffects
    return <LoadingState />
  }

  return (
    <div className="min-h-screen py-20 bg-[#0a0a0a]">
      <div className="container mx-auto px-4 sm:px-6 lg:px-8">
        <div className="max-w-4xl mx-auto">
          <ProfileModals
            showUpgradeConfirm={showUpgradeConfirm}
            pendingUpgradePlan={pendingUpgradePlan}
            subscriptionStatus={subscriptionStatus}
            onCloseUpgradeConfirm={handleCloseUpgradeConfirm}
            onConfirmUpgrade={handleUpgradeConfirm}
            showSuccessModal={showSuccessModal}
            successMessage={successMessage}
            onCloseSuccessModal={handleCloseSuccessModal}
            showDeletionModal={showDeletionModal}
            isOAuthUser={isOAuthUser}
            deletePassword={deletePassword}
            deleteError={deleteError}
            isDeleting={isDeleting}
            isReauthing={isReauthing}
            showReauthConfirm={showReauthConfirm}
            showDeleteConfirm={showDeleteConfirm}
            onCloseDeletionModal={handleCloseDeletionModal}
            onPasswordChange={handlePasswordChange}
            onDeleteAccount={handleDeleteAccount}
            setShowReauthConfirm={setShowReauthConfirm}
            setShowDeleteConfirm={setShowDeleteConfirm}
            setDeletePassword={setDeletePassword}
            setDeleteError={setDeleteError}
          />

          <div className="mb-6">
            <h1 className="text-3xl md:text-4xl font-bold mb-2">Profile</h1>
            <p className="text-gray-400">Manage your account settings</p>
          </div>

          <ErrorDisplay error={error} />

          {userInfo && (
            <div className="space-y-6">
              <AccountInfoCard userInfo={userInfo} onLogout={handleLogout} />

              <SubscriptionSection
                subscriptionStatus={subscriptionStatus}
                isCreatingCheckout={isCreatingCheckout}
                isCreatingPortal={isCreatingPortal}
                onUpgradeClick={handleUpgradeClick}
                onManageSubscription={handleManageSubscription}
              />
            </div>
          )}

          <DangerZone
            onDeleteClick={handleDeleteClick}
            isReauthing={isReauthing}
          />
        </div>
      </div>
    </div>
  )
}
