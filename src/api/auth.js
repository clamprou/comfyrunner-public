/**
 * Authentication API functions
 * Handles login for the Electron desktop app
 * 
 * Note: Registration and email confirmation are handled by the web app only.
 * Users must register at the web app and can then log in here.
 */

import { BASE_API_URL, DEBUG_API, debugLog, parseResponseJson, createApiError, redactSensitiveData } from './http.js'

/**
 * Login user and get JWT token
 * @param {Object} credentials - { email/username, password }
 * @returns {Promise<{token: string}>}
 */
export async function login(credentials) {
  const requestBody = JSON.stringify(credentials)
  const requestUrl = `${BASE_API_URL}/auth/login`
  
  const safeCredentialsForLog = redactSensitiveData(credentials)

  if (DEBUG_API) {
    debugLog('Login Request:', {
      url: requestUrl,
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: safeCredentialsForLog
    })
  }

  const response = await fetch(requestUrl, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: requestBody,
  })

  const responseText = await response.text()
  const errorData = parseResponseJson(responseText)

  if (DEBUG_API) {
    debugLog('Login Response:', {
      status: response.status,
      statusText: response.statusText,
      headers: Object.fromEntries(response.headers.entries()),
      body: errorData
    })
  }

  if (!response.ok) {
    const errorMessage = errorData.detail || errorData.message || `Login failed: ${response.status}`
    throw createApiError(errorMessage, response, errorData, { body: safeCredentialsForLog, url: requestUrl })
  }

  const data = JSON.parse(responseText)
  return { token: data.access_token || data.token }
}
