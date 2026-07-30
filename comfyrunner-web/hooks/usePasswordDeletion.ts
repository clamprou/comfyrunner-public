// Password-based account deletion hook

import { useState } from 'react'
import { deleteAccount } from '@/lib/api'
import { parseDeletionError, getDeletionErrorMessage, isReauthError } from './accountDeletion/utils'
import type { AccountDeletionError } from './accountDeletion/types'

interface UsePasswordDeletionProps {
  onDeleteSuccess: () => void
  onDeleteError: (error: string) => void
  onReauthRequired: () => Promise<void>
}

export function usePasswordDeletion({
  onDeleteSuccess,
  onDeleteError,
  onReauthRequired,
}: UsePasswordDeletionProps) {
  const [isDeleting, setIsDeleting] = useState(false)
  const [deletePassword, setDeletePassword] = useState('')

  const handleDeleteAccount = async (password: string) => {
    if (!password) {
      onDeleteError('Please enter your password to confirm account deletion')
      return
    }

    setIsDeleting(true)

    try {
      await deleteAccount(password)
      setDeletePassword('')
      onDeleteSuccess()
    } catch (err) {
      const { message, code } = parseDeletionError(err)

      // Handle structured error codes
      if (isReauthError(code)) {
        // Re-authentication expired or required - restart OAuth flow
        onDeleteError('Re-authentication expired. Please re-authenticate again.')
        await onReauthRequired()
      } else {
        const errorMessage = getDeletionErrorMessage(code, message)
        onDeleteError(errorMessage)
      }
    } finally {
      setIsDeleting(false)
    }
  }

  return {
    isDeleting,
    deletePassword,
    setDeletePassword,
    handleDeleteAccount,
  }
}
