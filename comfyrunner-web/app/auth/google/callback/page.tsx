'use client'

import { useEffect, useState, Suspense } from 'react'
import Link from 'next/link'
import { useRouter, useSearchParams } from 'next/navigation'
import { useAuth } from '@/contexts/AuthContext'

function GoogleCallbackContent() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const { login, isAuthenticated, user, isLoading: authLoading } = useAuth()
  const [status, setStatus] = useState<'loading' | 'success' | 'error'>('loading')
  const [message, setMessage] = useState('')
  const [loginCompleted, setLoginCompleted] = useState(false)

  useEffect(() => {
    const token = searchParams.get('token')
    const error = searchParams.get('error')
    const statusParam = searchParams.get('status')

    if (error || statusParam === 'error') {
      setStatus('error')
      // Prefer message from server (e.g. deletion cooldown) so frontend displays it
      setMessage(searchParams.get('message') || error || 'Authentication failed')
    } else if (token || statusParam === 'success') {
      if (token) {
        // Use auth context to login (this will update the user state)
        login(token)
          .then(() => {
            setStatus('success')
            setMessage('Successfully signed in!')
            setLoginCompleted(true)
            // Don't redirect immediately - wait for auth state to update (see useEffect below)
          })
          .catch((err) => {
            setStatus('error')
            setMessage(err instanceof Error ? err.message : 'Failed to complete login')
          })
      } else {
        setStatus('error')
        setMessage('No authentication token received')
      }
    } else {
      setStatus('error')
      setMessage('Invalid callback parameters')
    }
  }, [searchParams, router, login])

  // Wait for authentication state to update before redirecting
  // This prevents race conditions when navigating to protected pages immediately after login
  useEffect(() => {
    if (loginCompleted && !authLoading && isAuthenticated && user) {
      // Auth state has fully updated, safe to redirect
      const redirectTimer = setTimeout(() => {
          router.push('/')
        }, 200) // Small delay to ensure state is fully propagated
      return () => clearTimeout(redirectTimer)
    }
  }, [loginCompleted, authLoading, isAuthenticated, user, router])

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#0a0a0a]">
      <div className="text-center">
        {status === 'loading' && (
          <>
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4"></div>
            <p className="text-gray-400">Completing authentication...</p>
          </>
        )}
        {status === 'success' && (
          <>
            <div className="w-12 h-12 bg-green-500 rounded-full flex items-center justify-center mx-auto mb-4">
              <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
            </div>
            <p className="text-green-400 font-semibold mb-2">Success!</p>
            <p className="text-gray-400 text-sm">{message}</p>
            <p className="text-gray-500 text-xs mt-4">Redirecting...</p>
          </>
        )}
        {status === 'error' && (
          <>
            <div className="w-12 h-12 bg-red-500 rounded-full flex items-center justify-center mx-auto mb-4">
              <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </div>
            <p className="text-red-400 font-semibold mb-2">Sign-in error</p>
            <p className="text-gray-400 text-sm max-w-md mx-auto break-words">
              {message.includes('contact support') ? (
                <>
                  {message.split('contact support')[0]}
                  <Link href="/contact" className="text-blue-400 hover:text-blue-300 underline">
                    contact support
                  </Link>
                  {message.split('contact support')[1]}
                </>
              ) : (
                message
              )}
            </p>
          </>
        )}
      </div>
    </div>
  )
}

export default function GoogleCallbackPage() {
  return (
    <Suspense fallback={
      <div className="min-h-screen flex items-center justify-center bg-[#0a0a0a]">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4"></div>
          <p className="text-gray-400">Loading...</p>
        </div>
      </div>
    }>
      <GoogleCallbackContent />
    </Suspense>
  )
}
