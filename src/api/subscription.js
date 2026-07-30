/**
 * Subscription API functions
 * Handles subscription status, execution tracking, and Stripe integration
 */

import { BASE_API_URL, parseResponseJson, createApiError } from './http.js'

/**
 * Get subscription status for the current user
 * @param {string} token - JWT token
 * @returns {Promise<Object>} Subscription status information
 */
export async function getSubscriptionStatus(token) {
  const requestUrl = `${BASE_API_URL}/api/subscription/status`
  
  const response = await fetch(requestUrl, {
    method: 'GET',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
  })

  if (!response.ok) {
    const errorText = await response.text()
    const errorData = parseResponseJson(errorText)
    throw createApiError(errorData.detail || 'Failed to get subscription status', response, errorData)
  }

  return await response.json()
}

/**
 * Check if user can execute a workflow
 * @param {string} token - JWT token
 * @returns {Promise<{can_execute: boolean, message: string}>}
 */
export async function checkExecutionEligibility(token) {
  const requestUrl = `${BASE_API_URL}/api/subscription/check-execution`
  
  const response = await fetch(requestUrl, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
  })

  if (!response.ok) {
    const errorText = await response.text()
    const errorData = parseResponseJson(errorText)
    throw createApiError(errorData.detail || 'Failed to check execution eligibility', response, errorData)
  }

  return await response.json()
}

/**
 * Increment execution count after successful workflow execution
 * @param {string} token - JWT token
 * @returns {Promise<Object>} Updated subscription status
 */
export async function incrementExecutionCount(token) {
  const requestUrl = `${BASE_API_URL}/api/subscription/increment-execution`
  
  const response = await fetch(requestUrl, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
  })

  if (!response.ok) {
    const errorText = await response.text()
    const errorData = parseResponseJson(errorText)
    throw createApiError(errorData.detail || 'Failed to increment execution count', response, errorData)
  }

  return await response.json()
}

/**
 * Create Stripe checkout session for subscription
 * @param {string} token - JWT token
 * @param {string} plan - Subscription plan ('basic', 'plus', or 'pro')
 * @param {string} [client_type='desktop'] - Client type for redirect handling
 * @returns {Promise<{checkout_url: string, session_id: string}>}
 */
export async function createCheckoutSession(token, plan, client_type = 'desktop') {
  const requestUrl = `${BASE_API_URL}/api/subscription/create-checkout`
  
  const response = await fetch(requestUrl, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ plan, client_type }),
  })

  if (!response.ok) {
    const errorText = await response.text()
    const errorData = parseResponseJson(errorText)
    throw createApiError(errorData.detail || 'Failed to create checkout session', response, errorData)
  }

  return await response.json()
}

/**
 * Create Stripe Customer Portal session for subscription management
 * @param {string} token - JWT token
 * @param {string} returnUrl - URL to redirect to after portal session
 * @returns {Promise<{portal_url: string}>}
 */
export async function createPortalSession(token, returnUrl) {
  const requestUrl = `${BASE_API_URL}/api/subscription/create-portal-session`
  
  const response = await fetch(requestUrl, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ return_url: returnUrl }),
  })

  if (!response.ok) {
    const errorText = await response.text()
    const errorData = parseResponseJson(errorText)
    throw createApiError(errorData.detail || 'Failed to create portal session', response, errorData)
  }

  return await response.json()
}
