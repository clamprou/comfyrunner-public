// API Types
// All TypeScript interfaces and types used across API functions

export interface LoginCredentials {
  email: string
  password: string
}

export interface RegisterData {
  email: string
  password: string
  name?: string
  terms_accepted?: boolean
  privacy_accepted?: boolean
}

export interface TokenResponse {
  access_token: string
}

export interface MessageResponse {
  message: string
}

export interface UserInfo {
  id: string
  email: string
  email_verified: boolean
}

export interface SubscriptionStatus {
  subscription_plan: string | null
  subscription_status: string | null
  trial_workflows_used: number
  monthly_workflows_used: number
  current_period_start: string | null
  current_period_end: string | null
  last_reset_date: string | null
  can_execute: boolean
  message: string
  usage: {
    type: 'trial' | 'monthly'
    used: number
    limit: number
    remaining: number
  }
  is_subscription_cancelling?: boolean  // True if subscription is active and has cancel_at set
  cancel_at?: string | null  // Actual cancel timestamp from Stripe
}

export interface CheckoutSessionResponse {
  checkout_url: string
  session_id: string
  modified?: boolean
}

export interface PortalSessionResponse {
  portal_url: string
}

export interface AccountDeletionRequest {
  password: string
}

export interface ReauthResponse {
  auth_url: string
  state: string
}

export interface AccountDeletionRequirements {
  requires_password: boolean
  requires_oauth_reauth: boolean
  allowed_methods: string[]
  reauth_valid: boolean
  reauth_expires_at: string | null
}
