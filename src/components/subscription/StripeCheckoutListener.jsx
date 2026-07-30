import React, { useEffect } from 'react'
import { useAuth } from '../../contexts/AuthContext.jsx'

/**
 * Persistent listener for Stripe checkout events.
 * This component is always mounted to ensure events are received
 * even when modals are closed or pages are navigated.
 * 
 * On successful checkout, polls subscription status until plan is updated
 * (webhook may take a few seconds to process).
 */
export default function StripeCheckoutListener() {
  const { token, fetchSubscriptionStatus } = useAuth()

  useEffect(() => {
    if (!window.electronAPI || !token) return

    /**
     * Poll subscription status repeatedly and refetch into context each attempt.
     * Handles both first purchase (trial -> paid) and upgrades (paid -> paid);
     * webhook may lag, so we keep refetching until we've polled long enough.
     */
    const pollSubscriptionStatus = async (maxAttempts = 10, intervalMs = 2000) => {
      if (!token || !fetchSubscriptionStatus) return

      for (let attempt = 0; attempt < maxAttempts; attempt++) {
        try {
          await fetchSubscriptionStatus()
        } catch (error) {
          console.error('Error polling subscription status:', error)
        }
        if (attempt < maxAttempts - 1) {
          await new Promise((r) => setTimeout(r, intervalMs))
        }
      }
    }

    const handleSuccess = async () => {
      await pollSubscriptionStatus(10, 2000)
    }

    const handleCancelled = () => {}

    const handleClosed = () => {
      if (token) pollSubscriptionStatus(6, 2000)
    }

    window.electronAPI.onStripeCheckoutSuccess(handleSuccess)
    window.electronAPI.onStripeCheckoutCancelled(handleCancelled)
    window.electronAPI.onStripeCheckoutClosed(handleClosed)

    return () => {
      if (window.electronAPI && window.electronAPI.removeStripeListeners) {
        window.electronAPI.removeStripeListeners()
      }
    }
  }, [token, fetchSubscriptionStatus])

  // This component doesn't render anything
  return null
}
