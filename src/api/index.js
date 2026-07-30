/**
 * API Layer - Main Entry Point
 * 
 * This module re-exports all API functions organized by domain:
 * - auth: Authentication (login only - registration is on web app)
 * - oauth: Google OAuth flow
 * - subscription: Subscription management and Stripe integration
 * - http: HTTP utilities (debug logging, error handling)
 */

// Auth API (login only - registration/email confirmation handled by web app)
export { login } from './auth.js'

// OAuth API
export { 
  initiateGoogleOAuth, 
  checkGoogleOAuthStatus, 
  handleGoogleOAuthCallback 
} from './oauth.js'

// Subscription API
export { 
  getSubscriptionStatus, 
  checkExecutionEligibility, 
  incrementExecutionCount, 
  createCheckoutSession, 
  createPortalSession 
} from './subscription.js'

// Feedback API
export { submitFeedback } from './feedback.js'

// HTTP Utilities
export { 
  DEBUG_API, 
  debugLog, 
  parseResponseJson, 
  createApiError, 
  redactSensitiveData,
  BASE_API_URL 
} from './http.js'
