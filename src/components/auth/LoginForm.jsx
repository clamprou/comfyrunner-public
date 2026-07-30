import React, { useState, useEffect } from 'react'
import { useAuth } from '../../contexts/AuthContext.jsx'
import { AlertCircle, Loader2, LogIn } from 'lucide-react'
import { initiateGoogleOAuth, checkGoogleOAuthStatus } from '../../api/index.js'

// Web app URL - can be configured via environment variable
// Default to http://localhost:3000 for local development, or use production URL
// Force http:// for localhost URLs to avoid SSL errors
let WEB_APP_URL = import.meta.env.VITE_WEB_APP_URL || 
  (import.meta.env.DEV ? 'http://localhost:3000' : 'https://comfyrunner.com')

// Ensure localhost URLs always use http:// (not https://)
if (WEB_APP_URL.includes('localhost') && WEB_APP_URL.startsWith('https://')) {
  WEB_APP_URL = WEB_APP_URL.replace('https://', 'http://')
}

export default function LoginForm({ onSuccess }) {
  const { login, loginWithGoogle, isAuthenticated } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)
  const [isLoading, setIsLoading] = useState(false)
  const [isGoogleLoading, setIsGoogleLoading] = useState(false)

  // Clear Google loading state when authentication succeeds
  useEffect(() => {
    if (isAuthenticated) {
      setIsGoogleLoading(false)
      if (onSuccess) {
        onSuccess()
      }
    }
  }, [isAuthenticated, onSuccess])
  
  // Also clear loading state when component mounts if already authenticated
  useEffect(() => {
    if (isAuthenticated) {
      setIsGoogleLoading(false)
    }
  }, [])

  // Listen for OAuth callback events (use capture phase to catch events early)
  useEffect(() => {
    const handleOAuthCallback = (event) => {
      console.log('LoginForm received OAuth callback event:', event.detail)
      if (event.detail && event.detail.type === 'google-oauth-success') {
        console.log('OAuth success, clearing loading state')
        setIsGoogleLoading(false)
      } else if (event.detail && event.detail.type === 'google-oauth-error') {
        console.log('OAuth error, clearing loading state')
        setIsGoogleLoading(false)
        setError(event.detail.message || 'Google sign-in failed')
      }
    }

    // Use capture phase to ensure we catch the event
    window.addEventListener('google-oauth-callback', handleOAuthCallback, true)
    return () => {
      window.removeEventListener('google-oauth-callback', handleOAuthCallback, true)
    }
  }, [])

  // Clear loading state if we navigate away from login (e.g., to OAuth callback page)
  useEffect(() => {
    const checkLocation = () => {
      if (window.location.pathname === '/google-oauth-callback') {
        setIsGoogleLoading(false)
      }
    }
    
    checkLocation()
    const interval = setInterval(checkLocation, 500)
    return () => clearInterval(interval)
  }, [])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setIsLoading(true)

    try {
      // Server expects email and password for login
      const result = await login({
        email,
        password,
      })

      if (result.success) {
        if (onSuccess) {
          onSuccess()
        }
      } else {
        setError(result.error || 'Authentication failed')
      }
    } catch (err) {
      console.error('Authentication error:', err)
      
      // Build detailed error message
      let errorMessage = err.message || 'An unexpected error occurred'
      
      if (err.status) {
        errorMessage += ` (Status: ${err.status} ${err.statusText || ''})`
      }
      
      if (err.responseBody) {
        // Format validation errors from FastAPI
        if (Array.isArray(err.responseBody.detail)) {
          const validationErrors = err.responseBody.detail.map(e => {
            if (e.loc && e.msg) {
              return `${e.loc.join('.')}: ${e.msg}`
            }
            return e.msg || JSON.stringify(e)
          }).join('\n')
          errorMessage += `\n\nValidation Errors:\n${validationErrors}`
        } else if (err.responseBody.detail) {
          errorMessage += `\n\nDetails: ${typeof err.responseBody.detail === 'string' ? err.responseBody.detail : JSON.stringify(err.responseBody.detail, null, 2)}`
        }
        
        // Add full response body for debugging
        errorMessage += `\n\nFull Response:\n${JSON.stringify(err.responseBody, null, 2)}`
      }
      
      if (err.requestBody) {
        errorMessage += `\n\nRequest Body:\n${JSON.stringify(err.requestBody, null, 2)}`
      }
      
      if (err.requestUrl) {
        errorMessage += `\n\nRequest URL: ${err.requestUrl}`
      }
      
      setError(errorMessage)
    } finally {
      setIsLoading(false)
    }
  }

  const handleGoogleSignIn = async () => {
    setError(null)
    setIsGoogleLoading(true)

    try {
      // Initiate Google OAuth with client_type=desktop
      const result = await initiateGoogleOAuth()
      
      // Open Google OAuth URL in external browser
      if (window.electronAPI && window.electronAPI.openExternal) {
        await window.electronAPI.openExternal(result.auth_url)
      } else {
        window.open(result.auth_url, '_blank')
      }
      
      // Start polling for OAuth completion
      startPollingForOAuth(result.state)
    } catch (err) {
      setError(err.message || 'Failed to initiate Google sign-in')
      setIsGoogleLoading(false)
    }
  }

  const startPollingForOAuth = (state) => {
    const pollInterval = setInterval(async () => {
      try {
        const status = await checkGoogleOAuthStatus(state)
        
        if (status.status === 'success' && status.token) {
          clearInterval(pollInterval)
          setIsGoogleLoading(false)
          
          // Use the token to login - create a callback URL with the token
          // loginWithGoogle expects a callback URL, so we'll construct one
          const callbackUrl = `comfyrunner://auth?status=success&token=${status.token}`
          const loginResult = await loginWithGoogle(callbackUrl)
          if (loginResult.success) {
            if (onSuccess) {
              onSuccess()
            }
          } else {
            setError(loginResult.error || 'Authentication failed')
          }
        } else if (status.status === 'error') {
          clearInterval(pollInterval)
          setIsGoogleLoading(false)
          setError(status.message || 'Google sign-in failed')
        }
        // If pending, continue polling
      } catch (err) {
        console.error('OAuth polling error:', err)
        clearInterval(pollInterval)
        setIsGoogleLoading(false)
        setError('Failed to check OAuth status')
      }
    }, 2000) // Poll every 2 seconds
    
    // Stop polling after 5 minutes
    setTimeout(() => {
      clearInterval(pollInterval)
      setIsGoogleLoading(false)
    }, 5 * 60 * 1000)
  }

  return (
    <div className="w-full max-w-md mx-auto p-6 bg-gray-900 border border-gray-800 rounded-xl">
      <div className="mb-6">
        <h2 className="text-2xl font-semibold text-gray-200 mb-2">
          Sign In
        </h2>
        <p className="text-sm text-gray-400">
          Sign in to your account to continue
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label htmlFor="email" className="block text-sm font-medium text-gray-300 mb-1">
            Email
          </label>
          <input
            id="email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            className="w-full px-4 py-2 bg-gray-800 border border-gray-700 rounded-lg text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:border-transparent"
            placeholder="email@example.com"
          />
        </div>

        <div>
          <label htmlFor="password" className="block text-sm font-medium text-gray-300 mb-1">
            Password
          </label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            className="w-full px-4 py-2 bg-gray-800 border border-gray-700 rounded-lg text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:border-transparent"
            placeholder="••••••••"
          />
        </div>

        {error && (
          <div className="p-4 bg-red-900/20 border border-red-600/30 rounded-lg">
            <div className="flex items-start gap-2 mb-2">
              <AlertCircle className="h-5 w-5 text-red-400 flex-shrink-0 mt-0.5" />
              <p className="text-sm font-semibold text-red-300">Authentication Error</p>
            </div>
            <pre className="text-xs text-red-200 whitespace-pre-wrap break-words overflow-auto max-h-96 bg-gray-900/50 p-3 rounded border border-gray-700">
              {error}
            </pre>
          </div>
        )}

        <button
          type="submit"
          disabled={isLoading}
          className="w-full flex items-center justify-center gap-2 px-4 py-2 bg-blue-700 hover:bg-blue-600 disabled:bg-gray-700 disabled:text-gray-500 disabled:cursor-not-allowed text-gray-200 rounded-lg transition-colors font-medium"
        >
          {isLoading ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Signing In...
            </>
          ) : (
            <>
              <LogIn className="h-4 w-4" />
              Sign In
            </>
          )}
        </button>

        <div className="relative my-6">
          <div className="absolute inset-0 flex items-center">
            <div className="w-full border-t border-gray-700"></div>
          </div>
          <div className="relative flex justify-center text-sm">
            <span className="px-2 bg-gray-900 text-gray-400">Or continue with</span>
          </div>
        </div>

        <button
          type="button"
          onClick={handleGoogleSignIn}
          disabled={isGoogleLoading || isLoading}
          className="w-full flex items-center justify-center gap-3 px-4 py-2.5 bg-gray-800 hover:bg-gray-700 text-white rounded-lg transition-colors font-medium border border-gray-700 disabled:bg-gray-800 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isGoogleLoading ? (
            <>
              <Loader2 className="h-5 w-5 animate-spin" />
              <span>Connecting...</span>
            </>
          ) : (
            <>
              <svg className="w-5 h-5" viewBox="0 0 24 24">
                <path
                  fill="currentColor"
                  d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                />
                <path
                  fill="currentColor"
                  d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                />
                <path
                  fill="currentColor"
                  d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
                />
                <path
                  fill="currentColor"
                  d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
                />
              </svg>
              <span>Continue with Google</span>
            </>
          )}
        </button>
        
        <p className="mt-3 text-xs text-center text-gray-400">
          By continuing, you agree to our{' '}
          <a 
            href={`${WEB_APP_URL}/terms`} 
            target="_blank" 
            rel="noopener noreferrer"
            className="text-blue-400 hover:text-blue-300 underline"
          >
            Terms of Service
          </a>
          {' '}and{' '}
          <a 
            href={`${WEB_APP_URL}/privacy`} 
            target="_blank" 
            rel="noopener noreferrer"
            className="text-blue-400 hover:text-blue-300 underline"
          >
            Privacy Policy
          </a>
          .
        </p>

        <div className="text-center">
          <p className="text-sm text-gray-400">
            Need an account?{' '}
            <button
              type="button"
              onClick={async () => {
                const signupUrl = `${WEB_APP_URL}/signup`
                if (window.electronAPI && window.electronAPI.openExternal) {
                  await window.electronAPI.openExternal(signupUrl)
                } else {
                  window.open(signupUrl, '_blank')
                }
              }}
              className="text-blue-400 hover:text-blue-300 transition-colors underline"
            >
              Sign up on our website
            </button>
          </p>
        </div>
      </form>
    </div>
  )
}
