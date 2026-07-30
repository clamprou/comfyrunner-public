// API Module - Re-exports all API functions and types for backward compatibility
// This allows existing imports from '@/lib/api' to continue working

// Export all types
export type {
  LoginCredentials,
  RegisterData,
  TokenResponse,
  MessageResponse,
  UserInfo,
  SubscriptionStatus,
  CheckoutSessionResponse,
  PortalSessionResponse,
  AccountDeletionRequest,
  ReauthResponse,
  AccountDeletionRequirements,
} from './types'

// Export auth functions
export {
  login,
  register,
  initiateGoogleOAuth,
  getUserInfo,
} from './auth'

// Export subscription functions
export {
  getSubscriptionStatus,
  createCheckoutSession,
  createPortalSession,
} from './subscription'

// Export account functions
export {
  getAccountDeletionRequirements,
  initiateGoogleReauth,
  checkReauthStatus,
  deleteAccount,
} from './account'
