// Authentication API functions
// Use Next.js API routes as proxy to avoid CORS issues
// The API route at /api/auth/* proxies requests to the backend

import type { LoginCredentials, RegisterData, TokenResponse, MessageResponse, UserInfo } from './types'

const API_BASE_URL = '/api/auth'

export async function login(credentials: LoginCredentials): Promise<TokenResponse> {
  const response = await fetch(`${API_BASE_URL}/login`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(credentials),
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Login failed' }))
    throw new Error(error.detail || 'Login failed')
  }

  return response.json()
}

export async function register(data: RegisterData): Promise<MessageResponse> {
  const response = await fetch(`${API_BASE_URL}/register`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      email: data.email,
      password: data.password,
      terms_accepted: data.terms_accepted ?? false,
      privacy_accepted: data.privacy_accepted ?? false,
    }),
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Registration failed' }))
    throw new Error(error.detail || 'Registration failed')
  }

  return response.json()
}

export async function initiateGoogleOAuth(): Promise<{ auth_url: string; state: string }> {
  // Get the web app base URL for OAuth redirect
  const webAppUrl = typeof window !== 'undefined' 
    ? window.location.origin 
    : process.env.NEXT_PUBLIC_WEB_APP_URL || 'http://localhost:3000'
  const redirectUri = `${webAppUrl}/auth/google/callback`
  
  // Pass client_type=web to distinguish from desktop app
  const response = await fetch(`${API_BASE_URL}/google/login?redirect_uri=${encodeURIComponent(redirectUri)}&client_type=web`, {
    method: 'GET',
    headers: {
      'Content-Type': 'application/json',
    },
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'OAuth initiation failed' }))
    throw new Error(error.detail || 'OAuth initiation failed')
  }

  return response.json()
}

export async function getUserInfo(): Promise<UserInfo> {
  const token = typeof window !== 'undefined' 
    ? localStorage.getItem('authToken')
    : null

  if (!token) {
    throw new Error('No authentication token')
  }

  const response = await fetch(`${API_BASE_URL}/me`, {
    method: 'GET',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Failed to get user info' }))
    throw new Error(error.detail || 'Failed to get user info')
  }

  return response.json()
}
