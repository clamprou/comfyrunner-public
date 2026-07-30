/**
 * HTTP utilities for API communication
 * Centralized debug logging and error handling
 */

import { BASE_API_URL } from '../config/api.js'

// Debug mode - enabled in development or when explicitly set
export const DEBUG_API = import.meta.env.DEV || import.meta.env.VITE_DEBUG_API === 'true'

/**
 * Debug logger - only logs when DEBUG_API is enabled
 * @param {...any} args - Arguments to log
 */
export const debugLog = (...args) => {
  if (DEBUG_API) console.log(...args)
}

/**
 * Parse response text as JSON, with fallback for non-JSON responses
 * @param {string} responseText - Raw response text
 * @returns {Object} Parsed data or error object
 */
export const parseResponseJson = (responseText) => {
  try {
    return JSON.parse(responseText)
  } catch (e) {
    return { detail: responseText, raw: responseText }
  }
}

/**
 * Create a standardized API error with additional context
 * @param {string} message - Error message
 * @param {Response} response - Fetch response object
 * @param {Object} responseBody - Parsed response body
 * @param {Object} [requestData] - Optional request data for debugging
 * @returns {Error} Enhanced error object
 */
export const createApiError = (message, response, responseBody, requestData = null) => {
  const error = new Error(message)
  error.status = response.status
  error.statusText = response.statusText
  error.responseBody = responseBody
  if (requestData) {
    error.requestBody = requestData.body
    error.requestUrl = requestData.url
  }
  return error
}

/**
 * Redact sensitive fields from an object for logging
 * @param {Object} data - Object to redact
 * @param {string[]} [fields=['password']] - Fields to redact
 * @returns {Object} Object with redacted fields
 */
export const redactSensitiveData = (data, fields = ['password']) => {
  if (!data || typeof data !== 'object') return data
  
  const redacted = { ...data }
  for (const field of fields) {
    if (field in redacted) {
      redacted[field] = '[REDACTED]'
    }
  }
  return redacted
}

// Re-export BASE_API_URL for convenience
export { BASE_API_URL }
