// Subscription API functions

import type { SubscriptionStatus, CheckoutSessionResponse, PortalSessionResponse } from './types'

const SUBSCRIPTION_API_BASE_URL = '/api/subscription'

export async function getSubscriptionStatus(): Promise<SubscriptionStatus> {
  const token = typeof window !== 'undefined' 
    ? localStorage.getItem('authToken')
    : null

  if (!token) {
    throw new Error('No authentication token')
  }

  const response = await fetch(`${SUBSCRIPTION_API_BASE_URL}/status`, {
    method: 'GET',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Failed to get subscription status' }))
    throw new Error(error.detail || 'Failed to get subscription status')
  }

  return response.json()
}

export async function createCheckoutSession(plan: 'basic' | 'plus' | 'pro'): Promise<CheckoutSessionResponse> {
  const token = typeof window !== 'undefined' 
    ? localStorage.getItem('authToken')
    : null

  if (!token) {
    throw new Error('No authentication token')
  }

  const response = await fetch(`${SUBSCRIPTION_API_BASE_URL}/create-checkout`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ plan, client_type: 'web' }),
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Failed to create checkout session' }))
    throw new Error(error.detail || 'Failed to create checkout session')
  }

  return response.json()
}

export async function createPortalSession(returnUrl?: string): Promise<PortalSessionResponse> {
  const token = typeof window !== 'undefined' 
    ? localStorage.getItem('authToken')
    : null

  if (!token) {
    throw new Error('No authentication token')
  }

  const webAppUrl = typeof window !== 'undefined' 
    ? window.location.origin 
    : process.env.NEXT_PUBLIC_WEB_APP_URL || 'http://localhost:3000'
  const return_url = returnUrl || `${webAppUrl}/profile`

  const response = await fetch(`${SUBSCRIPTION_API_BASE_URL}/create-portal-session`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ return_url: return_url }),
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Failed to create portal session' }))
    throw new Error(error.detail || 'Failed to create portal session')
  }

  return response.json()
}
