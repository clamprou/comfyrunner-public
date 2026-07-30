// Main account deletion hook - orchestrates OAuth and password deletion flows

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { deleteAccount, getAccountDeletionRequirements } from '@/lib/api'
import { useOAuthReauth } from './useOAuthReauth'
import { usePasswordDeletion } from './usePasswordDeletion'
import type { UseAccountDeletionProps } from './accountDeletion/types'

export function useAccountDeletion({
  logout,
  setError,
  setSuccessMessage,
  setShowSuccessModal,
  showReauthConfirm,
  setShowReauthConfirm,
}: UseAccountDeletionProps) {
  const router = useRouter()
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const [isOAuthUser, setIsOAuthUser] = useState(false)

  // OAuth re-authentication hook
  const { isReauthing, handleOAuthReauth } = useOAuthReauth({
    onReauthSuccess: () => {
      setShowReauthConfirm(true)
    },
    onReauthError: (error) => {
      setDeleteError(error)
    },
  })

  // Handler for when reauth is required during password deletion
  const handleReauthRequired = async () => {
    setIsOAuthUser(true)
    setShowReauthConfirm(false)
    await handleOAuthReauth()
  }

  // Password deletion hook
  const {
    isDeleting,
    deletePassword,
    setDeletePassword,
    handleDeleteAccount: handlePasswordDelete,
  } = usePasswordDeletion({
    onDeleteSuccess: () => {
      setShowDeleteConfirm(false)
      setShowReauthConfirm(false)
      setDeletePassword('')
      setSuccessMessage('Your account has been successfully deleted. You will be logged out shortly.')
      setShowSuccessModal(true)
      // Logout and redirect after a short delay
      setTimeout(() => {
        logout()
        router.push('/login')
      }, 3000)
    },
    onDeleteError: (error) => {
      setDeleteError(error)
    },
    onReauthRequired: handleReauthRequired,
  })

  const handleDeleteClick = async () => {
    setDeleteError(null)

    try {
      console.log('Fetching account deletion requirements...')
      // Get deletion requirements from backend
      const requirements = await getAccountDeletionRequirements()
      console.log('Received requirements:', requirements)

      if (requirements.requires_password && !requirements.requires_oauth_reauth) {
        // Password-only user - show password input modal
        setIsOAuthUser(false)
        setShowDeleteConfirm(true)
      } else if (requirements.requires_oauth_reauth) {
        // OAuth user needs re-authentication
        setIsOAuthUser(true)
        await handleOAuthReauth()
      } else if (requirements.reauth_valid) {
        // OAuth user already re-authenticated - show confirmation
        setIsOAuthUser(true)
        setShowReauthConfirm(true)
      } else if (requirements.allowed_methods.length > 0) {
        // User has multiple methods - prefer password if available
        if (requirements.allowed_methods.includes('password')) {
          setIsOAuthUser(false)
          setShowDeleteConfirm(true)
        } else {
          setIsOAuthUser(true)
          await handleOAuthReauth()
        }
      } else {
        setDeleteError('Unable to determine authentication method. Please contact support.')
      }
    } catch (err) {
      console.error('Error getting deletion requirements:', err)
      const errorMessage = err instanceof Error ? err.message : 'Failed to get deletion requirements'
      setDeleteError(errorMessage)
      setShowDeleteConfirm(true)
    }
  }

  const handleDeleteAccount = async () => {
    if (isOAuthUser) {
      // OAuth user - delete without password
      try {
        await deleteAccount(undefined)
        setShowDeleteConfirm(false)
        setShowReauthConfirm(false)
        setSuccessMessage('Your account has been successfully deleted. You will be logged out shortly.')
        setShowSuccessModal(true)
        // Logout and redirect after a short delay
        setTimeout(() => {
          logout()
          router.push('/login')
        }, 3000)
      } catch (err) {
        const errorMessage = err instanceof Error ? err.message : 'Failed to delete account. Please try again.'
        setDeleteError(errorMessage)
      }
    } else {
      // Password user - use password deletion hook
      await handlePasswordDelete(deletePassword)
    }
  }

  return {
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
  }
}
