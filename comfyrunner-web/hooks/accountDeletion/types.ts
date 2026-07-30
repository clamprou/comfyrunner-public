// Types for account deletion functionality

export interface UseAccountDeletionProps {
  logout: () => void
  setError: (error: string | null) => void
  setSuccessMessage: (message: string) => void
  setShowSuccessModal: (show: boolean) => void
  showReauthConfirm: boolean
  setShowReauthConfirm: (show: boolean) => void
}

export interface AccountDeletionError extends Error {
  code?: string
  detail?: string
  response?: Response
}

export type DeletionErrorCode =
  | 'REAUTH_REQUIRED'
  | 'REAUTH_EXPIRED'
  | 'PASSWORD_REQUIRED'
  | 'INVALID_PASSWORD'
  | 'AUTHENTICATION_REQUIRED'
  | 'NO_AUTH_METHOD'
