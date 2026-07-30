import { useEffect, useRef } from 'react'
import { useRouter } from 'next/navigation'
import { SubscriptionStatus } from '@/lib/api'
import { getToken } from '@/lib/auth'

interface UseProfileEffectsProps {
  isAuthenticated: boolean
  authLoading: boolean
  user: { id: string; email: string; email_verified: boolean } | null
  refreshSubscriptionStatus: () => void
  setUserInfo: (user: { id: string; email: string; email_verified: boolean } | null) => void
  setIsLoading: (loading: boolean) => void
  setShowReauthConfirm: (show: boolean) => void
}

export function useProfileEffects({
  isAuthenticated,
  authLoading,
  user,
  refreshSubscriptionStatus,
  setUserInfo,
  setIsLoading,
  setShowReauthConfirm,
}: UseProfileEffectsProps) {
  const router = useRouter()
  const hasRefreshedSubscription = useRef(false)
  const redirectTimeoutRef = useRef<NodeJS.Timeout | null>(null)
  // Use ref to track latest auth state for timeout callback
  const isAuthenticatedRef = useRef(isAuthenticated)
  const authLoadingRef = useRef(authLoading)

  // Keep refs in sync with current values
  useEffect(() => {
    isAuthenticatedRef.current = isAuthenticated
    authLoadingRef.current = authLoading
  }, [isAuthenticated, authLoading])

  // Redirect if not authenticated (with a small delay to avoid race conditions after login)
  useEffect(() => {
    // Clear any pending redirect timeout
    if (redirectTimeoutRef.current) {
      clearTimeout(redirectTimeoutRef.current)
      redirectTimeoutRef.current = null
    }

    // Don't redirect if still loading
    if (authLoading) {
      return
    }

    // Only redirect if user is not authenticated
    if (!isAuthenticated) {
      const token = getToken()
      // If there's a token but no user, we might be in the middle of login
      // Give it a moment before redirecting to allow state to update
      if (token) {
        // Token exists but user not loaded yet - wait a bit before redirecting
        // This handles the race condition where token is saved but user state hasn't updated yet
        redirectTimeoutRef.current = setTimeout(() => {
          // Check current state (not closure value) - if still not authenticated, redirect
          // This handles invalid tokens or cases where auth failed
          if (!authLoadingRef.current && !isAuthenticatedRef.current) {
            // Double-check token still exists before redirecting
            const currentToken = getToken()
            if (!currentToken) {
              router.push('/login')
            }
            // If token exists but still not authenticated, might be invalid - redirect anyway
            else if (!isAuthenticatedRef.current) {
              router.push('/login')
            }
          }
        }, 1000) // Increased to match profile page wait time
      } else {
        // No token, definitely not authenticated - redirect immediately
        router.push('/login')
      }
    }

    // Cleanup timeout on unmount or when auth state changes
    return () => {
      if (redirectTimeoutRef.current) {
        clearTimeout(redirectTimeoutRef.current)
        redirectTimeoutRef.current = null
      }
    }
  }, [isAuthenticated, authLoading, router])

  // Refresh subscription status when Profile page is viewed (only once when authenticated)
  useEffect(() => {
    if (isAuthenticated && !hasRefreshedSubscription.current) {
      hasRefreshedSubscription.current = true
      refreshSubscriptionStatus()
    }
    // Reset when authentication status changes to false
    if (!isAuthenticated) {
      hasRefreshedSubscription.current = false
    }
  }, [isAuthenticated, refreshSubscriptionStatus])

  // Refetch subscription when window/tab regains focus (e.g. returning from Stripe checkout or another tab)
  useEffect(() => {
    const onFocus = () => {
      if (isAuthenticated && refreshSubscriptionStatus) {
        refreshSubscriptionStatus()
      }
    }
    window.addEventListener('focus', onFocus)
    return () => window.removeEventListener('focus', onFocus)
  }, [isAuthenticated, refreshSubscriptionStatus])

  // Use user from AuthContext instead of fetching separately to avoid duplicate requests
  useEffect(() => {
    // If there's a token but no user yet, keep loading to wait for auth state to update
    const token = getToken()
    
    if (!isAuthenticated) {
      // If there's a token, wait a bit before giving up (race condition handling)
      if (token) {
        // Don't set loading to false yet - wait for auth state to update
        // The profile page will handle showing loading state
        return
      }
      // No token, definitely not authenticated
      setIsLoading(false)
      setUserInfo(null)
      return
    }

    // User info is already loaded by AuthContext, just use it
    if (user) {
      setUserInfo(user)
      setIsLoading(false)
    } else if (!authLoading && !token) {
      // If auth is done loading, no token, and no user, there's an error
      setIsLoading(false)
    }
    // If authLoading is false but there's a token and no user, keep waiting
    // (This handles the race condition)
  }, [isAuthenticated, user, authLoading, setUserInfo, setIsLoading])

  // Check for Stripe callback and re-authentication callback
  useEffect(() => {
    const urlParams = new URLSearchParams(window.location.search)
    const sessionId = urlParams.get('session_id')
    const cancelled = urlParams.get('cancelled')
    const reauthStatus = urlParams.get('status')
    
    if (sessionId) {
      // Success - refresh subscription status
      setTimeout(() => {
        refreshSubscriptionStatus()
        // Remove query params from URL
        window.history.replaceState({}, '', window.location.pathname)
      }, 1000)
    } else if (cancelled) {
      // Cancelled - just remove query params
      window.history.replaceState({}, '', window.location.pathname)
    } else if (reauthStatus === 'reauth_success') {
      // Re-authentication successful - show confirmation modal
      setShowReauthConfirm(true)
      // Remove query params from URL
      window.history.replaceState({}, '', window.location.pathname)
    }
  }, [refreshSubscriptionStatus, setShowReauthConfirm])
}
