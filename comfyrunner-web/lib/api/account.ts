// Account management API functions

import type { AccountDeletionRequirements, ReauthResponse, MessageResponse } from './types'

const API_BASE_URL = '/api/auth'

export async function getAccountDeletionRequirements(): Promise<AccountDeletionRequirements> {
  const token = typeof window !== 'undefined' 
    ? localStorage.getItem('authToken')
    : null
  
  if (!token) {
    throw new Error('Not authenticated')
  }

  const url = `${API_BASE_URL}/account/delete/requirements`
  console.log('Fetching account deletion requirements from:', url)
  
  const response = await fetch(url, {
    method: 'GET',
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  })

  console.log('Response status:', response.status)

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Failed to get deletion requirements' }))
    console.error('Error response:', error)
    throw new Error(error.detail || 'Failed to get deletion requirements')
  }

  const data = await response.json()
  console.log('Requirements data:', data)
  return data
}

export async function initiateGoogleReauth(): Promise<ReauthResponse> {
  const token = typeof window !== 'undefined' 
    ? localStorage.getItem('authToken')
    : null
  
  if (!token) {
    throw new Error('Not authenticated')
  }

  const webAppUrl = typeof window !== 'undefined' 
    ? window.location.origin 
    : process.env.NEXT_PUBLIC_WEB_APP_URL || 'http://localhost:3000'
  const redirect_uri = `${webAppUrl}/profile`

  const response = await fetch(`${API_BASE_URL}/google/reauth?redirect_uri=${encodeURIComponent(redirect_uri)}`, {
    method: 'GET',
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Failed to initiate re-authentication' }))
    throw new Error(error.detail || 'Failed to initiate re-authentication')
  }

  return response.json()
}

export async function checkReauthStatus(state: string): Promise<{ status: string; message?: string }> {
  const response = await fetch(`${API_BASE_URL}/google/status/${state}`, {
    method: 'GET',
  })

  if (!response.ok) {
    throw new Error('Failed to check re-authentication status')
  }

  return response.json()
}

export async function deleteAccount(password?: string): Promise<MessageResponse> {
  const token = typeof window !== 'undefined' 
    ? localStorage.getItem('authToken')
    : null
  
  if (!token) {
    throw new Error('Not authenticated')
  }

  const response = await fetch(`${API_BASE_URL}/account`, {
    method: 'DELETE',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify({ password: password || null }),
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Account deletion failed' }))
    const errorCode = response.headers.get('X-Error-Code') || error.detail
    const errorObj = new Error(error.detail || 'Account deletion failed') as any
    errorObj.code = errorCode
    errorObj.response = response
    throw errorObj
  }

  return response.json()
}
