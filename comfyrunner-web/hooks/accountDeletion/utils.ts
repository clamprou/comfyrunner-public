// Helper functions for account deletion error handling

import type { AccountDeletionError, DeletionErrorCode } from './types'

export function parseDeletionError(error: unknown): {
  message: string
  code?: DeletionErrorCode | string
} {
  const err = error as AccountDeletionError
  const errorMessage = err.message || 'Failed to delete account. Please try again.'
  const errorCode = err.code || err.detail

  return {
    message: errorMessage,
    code: errorCode,
  }
}

export function getDeletionErrorMessage(
  errorCode: DeletionErrorCode | string | undefined,
  defaultMessage: string
): string {
  switch (errorCode) {
    case 'REAUTH_REQUIRED':
    case 'REAUTH_EXPIRED':
      return 'Re-authentication expired. Please re-authenticate again.'
    case 'PASSWORD_REQUIRED':
      return 'Password is required for account deletion.'
    case 'INVALID_PASSWORD':
      return 'Incorrect password. Please verify your password and try again.'
    case 'AUTHENTICATION_REQUIRED':
      return 'Authentication required. Please provide your password or complete re-authentication.'
    case 'NO_AUTH_METHOD':
      return 'Unable to determine authentication method. Please contact support.'
    default:
      return defaultMessage
  }
}

export function isReauthError(errorCode: DeletionErrorCode | string | undefined): boolean {
  return errorCode === 'REAUTH_REQUIRED' || errorCode === 'REAUTH_EXPIRED'
}
