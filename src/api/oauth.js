/**
 * OAuth API functions
 * Handles Google OAuth flow for desktop app
 */

import { BASE_API_URL, DEBUG_API, debugLog, parseResponseJson, createApiError } from './http.js'

/**
 * Initiate Google OAuth flow
 * Gets the OAuth URL from backend and opens it in external browser
 * @returns {Promise<{auth_url: string, state: string}>}
 */
export async function initiateGoogleOAuth() {
  // Pass client_type=desktop to distinguish from web app
  const requestUrl = `${BASE_API_URL}/auth/google/login?client_type=desktop`
  
  const response = await fetch(requestUrl, {
    method: 'GET',
    headers: {
      'Content-Type': 'application/json',
    },
  })

  const responseText = await response.text()
  const errorData = parseResponseJson(responseText)

  if (!response.ok) {
    const errorMessage = errorData.detail || errorData.message || `OAuth initiation failed: ${response.status}`
    throw createApiError(errorMessage, response, errorData)
  }

  const data = JSON.parse(responseText)
  return { auth_url: data.auth_url, state: data.state }
}

/**
 * Check Google OAuth status by polling the backend
 * @param {string} state - The OAuth state token
 * @returns {Promise<{status: 'pending' | 'success' | 'error', token?: string, message?: string}>}
 */
export async function checkGoogleOAuthStatus(state) {
  const requestUrl = `${BASE_API_URL}/auth/google/status/${state}`
  
  const response = await fetch(requestUrl, {
    method: 'GET',
    headers: {
      'Content-Type': 'application/json',
    },
  })

  const responseText = await response.text()
  const errorData = parseResponseJson(responseText)

  if (!response.ok) {
    const errorMessage = errorData.detail || errorData.message || `OAuth status check failed: ${response.status}`
    throw createApiError(errorMessage, response, errorData)
  }

  const data = JSON.parse(responseText)
  return data
}

/**
 * Handle Google OAuth callback
 * Extracts token from callback URL parameters
 * @param {string} callbackUrl - The callback URL with token parameter
 * @returns {Promise<{token: string}>}
 */
export async function handleGoogleOAuthCallback(callbackUrl) {
  if (DEBUG_API) debugLog('handleGoogleOAuthCallback called with URL:', callbackUrl)
  
  try {
    const url = new URL(callbackUrl)
    const status = url.searchParams.get('status')
    const token = url.searchParams.get('token')
    const message = url.searchParams.get('message')
    
    if (DEBUG_API) debugLog('Parsed URL params - status:', status, 'token:', token ? 'present' : 'missing', 'message:', message)
    
    if (status === 'error') {
      const error = new Error(message || 'Google OAuth error')
      throw error
    }
    
    if (status === 'success' && token) {
      if (DEBUG_API) debugLog('Successfully extracted token from callback URL')
      return { token }
    }
    
    throw new Error('Invalid OAuth callback: missing token or status')
  } catch (error) {
    if (error instanceof TypeError) {
      if (DEBUG_API) debugLog('TypeError parsing URL, trying manual parsing (might be custom protocol)')
      // URL parsing error - might be custom protocol
      // Try to parse manually
      const match = callbackUrl.match(/[?&]status=([^&]+)/)
      const status = match ? decodeURIComponent(match[1]) : null
      
      const tokenMatch = callbackUrl.match(/[?&]token=([^&]+)/)
      const token = tokenMatch ? decodeURIComponent(tokenMatch[1]) : null
      
      const messageMatch = callbackUrl.match(/[?&]message=([^&]+)/)
      const message = messageMatch ? decodeURIComponent(messageMatch[1]) : null
      
      if (DEBUG_API) debugLog('Manually parsed - status:', status, 'token:', token ? 'present' : 'missing', 'message:', message)
      
      if (status === 'error') {
        throw new Error(message || 'Google OAuth error')
      }
      
      if (status === 'success' && token) {
        if (DEBUG_API) debugLog('Successfully extracted token from manual parsing')
        return { token }
      }
      
      throw new Error('Invalid OAuth callback: missing token or status')
    }
    console.error('Error in handleGoogleOAuthCallback:', error)
    throw error
  }
}
