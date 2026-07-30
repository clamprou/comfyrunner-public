// OAuth re-authentication hook for account deletion

import { useState } from 'react'
import { initiateGoogleReauth, checkReauthStatus } from '@/lib/api'

interface UseOAuthReauthProps {
  onReauthSuccess: () => void
  onReauthError: (error: string) => void
}

export function useOAuthReauth({ onReauthSuccess, onReauthError }: UseOAuthReauthProps) {
  const [isReauthing, setIsReauthing] = useState(false)
  const [reauthState, setReauthState] = useState<string | null>(null)

  const handleOAuthReauth = async () => {
    setIsReauthing(true)

    try {
      const reauthResponse = await initiateGoogleReauth()
      setReauthState(reauthResponse.state)

      // Open Google OAuth in new window
      const authWindow = window.open(
        reauthResponse.auth_url,
        'Google Re-authentication',
        'width=500,height=600,scrollbars=yes,resizable=yes'
      )

      // Poll for re-authentication completion
      const pollInterval = setInterval(async () => {
        try {
          const status = await checkReauthStatus(reauthResponse.state)

          if (status.status === 'success' || status.status === 'reauth_success') {
            clearInterval(pollInterval)
            if (authWindow) authWindow.close()
            setIsReauthing(false)
            onReauthSuccess()
          } else if (status.status === 'error') {
            clearInterval(pollInterval)
            if (authWindow) authWindow.close()
            setIsReauthing(false)
            onReauthError(status.message || 'Re-authentication failed')
          }
        } catch (err) {
          // Continue polling on error
        }
      }, 2000)

      // Timeout after 5 minutes
      setTimeout(() => {
        clearInterval(pollInterval)
        if (authWindow) authWindow.close()
        setIsReauthing(false)
        onReauthError('Re-authentication timed out. Please try again.')
      }, 5 * 60 * 1000)
    } catch (err) {
      setIsReauthing(false)
      onReauthError(err instanceof Error ? err.message : 'Failed to initiate re-authentication')
    }
  }

  return {
    isReauthing,
    reauthState,
    handleOAuthReauth,
  }
}
