/**
 * Feedback API – submit feedback from the desktop app to the backend.
 * Flow: Desktop App → POST /feedback → Backend API → Store in DB → Send notification email to ComfyRunner domain.
 */

import { BASE_API_URL, parseResponseJson, createApiError } from './http.js'

/**
 * Submit feedback.
 * @param {Object} options
 * @param {string} options.message - Feedback message (required)
 * @param {string} [options.email] - Sender email (required when not authenticated)
 * @param {string} [options.token] - JWT token (if logged in; backend will use user email)
 * @returns {Promise<{ message: string }>}
 */
export async function submitFeedback({ message, email, token }) {
  const url = `${BASE_API_URL}/feedback`
  const headers = {
    'Content-Type': 'application/json',
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  const body = { message }
  if (email) {
    body.email = email
  }

  const response = await fetch(url, {
    method: 'POST',
    headers,
    body: JSON.stringify(body),
  })

  if (!response.ok) {
    const errorText = await response.text()
    const errorData = parseResponseJson(errorText)
    const detail = typeof errorData.detail === 'string'
      ? errorData.detail
      : errorData.detail?.[0]?.msg || 'Failed to submit feedback'
    throw createApiError(detail, response, errorData)
  }

  return response.json()
}
