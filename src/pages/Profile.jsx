import React, { useState, useEffect } from 'react'
import { useAuth } from '../contexts/AuthContext.jsx'
import { createPortalSession, createCheckoutSession } from '../api/index.js'
import { SuccessModal, StripeCheckoutModal } from '../components/modals/index.js'
import { SubscriptionInfo, UserInfoCard } from '../components/profile/index.js'
import { useUserProfile } from '../hooks/index.js'

export default function Profile() {
  const { token, logout, subscriptionStatus, fetchSubscriptionStatus } = useAuth()
  const { userInfo, isLoading, error } = useUserProfile(token, logout)
  const [showSuccessModal, setShowSuccessModal] = useState(false)
  const [successMessage, setSuccessMessage] = useState('')
  const [isCreatingCheckout, setIsCreatingCheckout] = useState(false)
  const [showCheckoutModal, setShowCheckoutModal] = useState(false)
  const [checkoutUrl, setCheckoutUrl] = useState(null)
  const [actionError, setActionError] = useState(null)

  // Web app URL for subscription management
  const WEB_APP_URL = import.meta.env.VITE_WEB_APP_URL || 
    (import.meta.env.DEV ? 'http://localhost:3000' : 'https://comfyrunner.com')

  // Refresh subscription status when Profile page is viewed
  useEffect(() => {
    if (token) {
      fetchSubscriptionStatus()
    }
    // Only run when token changes
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])

  // Refetch subscription when window regains focus (e.g. returning from Stripe checkout)
  useEffect(() => {
    const onFocus = () => {
      if (token && fetchSubscriptionStatus) fetchSubscriptionStatus()
    }
    window.addEventListener('focus', onFocus)
    return () => window.removeEventListener('focus', onFocus)
  }, [token, fetchSubscriptionStatus])

  // Note: Stripe checkout event listeners are now handled by StripeCheckoutListener component
  
  // Check for Stripe callback - only run once on mount
  useEffect(() => {
    const urlParams = new URLSearchParams(window.location.search)
    const sessionId = urlParams.get('session_id')
    const cancelled = urlParams.get('cancelled')
    
    if (sessionId) {
      // Success - refresh subscription status
      setTimeout(() => {
        if (token) {
          fetchSubscriptionStatus()
        }
        // Remove query params from URL
        window.history.replaceState({}, '', window.location.pathname)
      }, 1000)
    } else if (cancelled) {
      // Cancelled - just remove query params
      window.history.replaceState({}, '', window.location.pathname)
    }
    // Only run once on mount
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])


  const [isCreatingPortal, setIsCreatingPortal] = useState(false)

  const handleUpgradeClick = async (plan) => {
    if (!token) return

    setIsCreatingCheckout(true)
    setActionError(null)
    try {
      const result = await createCheckoutSession(token, plan)

      // Check if subscription was modified (plan change) or new subscription created
      if (result.modified) {
        // Plan change - subscription was modified with proration
        // No checkout needed, show success message
        const planNames = { basic: 'Basic', plus: 'Plus', pro: 'Pro' }
        const planName = planNames[plan] || plan
        const currentPlan = subscriptionStatus?.subscription_plan
        const planOrder = { basic: 1, plus: 2, pro: 3 }
        const isUpgrade = !currentPlan || (planOrder[plan] > (planOrder[currentPlan] || 0))

        setSuccessMessage(
          `Your subscription has been successfully ${isUpgrade ? 'upgraded' : 'changed'} to ${planName}! ` +
            (isUpgrade
              ? `The prorated amount has been charged to your payment method. `
              : `Your billing has been prorated; you'll see a credit on your next invoice. `) +
            `You now have access to all ${planName} features.`
        )
        setShowSuccessModal(true)

        // Refresh subscription status to show updated plan
        if (fetchSubscriptionStatus) {
          await fetchSubscriptionStatus()
        }
      } else {
        // New subscription - open Stripe checkout
        setCheckoutUrl(result.checkout_url)
        setShowCheckoutModal(true)
      }
    } catch (err) {
      setActionError(err.message || 'Failed to create checkout session')
    } finally {
      setIsCreatingCheckout(false)
    }
  }

  const handleCheckoutSuccess = () => {
    // Refresh subscription status
    if (fetchSubscriptionStatus) {
      fetchSubscriptionStatus()
    }
    setShowCheckoutModal(false)
    setCheckoutUrl(null)
  }

  const handleCheckoutCancel = () => {
    setShowCheckoutModal(false)
    setCheckoutUrl(null)
  }

  const handleManageSubscription = async () => {
    setIsCreatingPortal(true)
    setActionError(null)
    try {
      const returnUrl = `${WEB_APP_URL}/profile`
      const result = await createPortalSession(token, returnUrl)

      if (window.electronAPI && window.electronAPI.openExternal) {
        window.electronAPI.openExternal(result.portal_url)
      } else {
        window.open(result.portal_url, '_blank')
      }
    } catch (err) {
      setActionError(err.message || 'Failed to open subscription management portal')
    } finally {
      setIsCreatingPortal(false)
    }
  }



  const handleLogout = () => {
    logout()
    // Navigation will be handled by ProtectedRoute showing login form
  }

  return (
    <div className="h-full p-6 bg-gray-950">
      {/* Stripe Checkout Modal */}
      <StripeCheckoutModal
        isOpen={showCheckoutModal}
        onClose={handleCheckoutCancel}
        checkoutUrl={checkoutUrl}
        onSuccess={handleCheckoutSuccess}
        onCancel={handleCheckoutCancel}
      />

      {/* Success Modal */}
      <SuccessModal
        isOpen={showSuccessModal}
        onClose={async () => {
          await fetchSubscriptionStatus?.()
          setShowSuccessModal(false)
          setSuccessMessage('')
        }}
        title={
          successMessage.includes('upgraded') ? 'Subscription Upgraded' :
          successMessage.includes('changed') ? 'Subscription Changed' :
          'Success'
        }
        message={successMessage}
        buttonText="OK"
      />

      <div className="max-w-2xl mx-auto">
        <div className="mb-6">
          <h1 className="text-2xl font-semibold text-gray-200 mb-2">Profile</h1>
          <p className="text-sm text-gray-400">Manage your account settings</p>
        </div>

        {isLoading ? (
          <div className="flex items-center justify-center py-12">
            <div className="text-gray-400">Loading...</div>
          </div>
        ) : error && !userInfo ? (
          <div className="p-4 bg-red-900/20 border border-red-600/30 rounded-lg">
            <p className="text-sm text-red-300">{error}</p>
          </div>
        ) : userInfo ? (
          <div className="space-y-6">
            {actionError && (
              <div className="p-4 bg-red-900/20 border border-red-600/30 rounded-lg flex items-center justify-between gap-3">
                <p className="text-sm text-red-300">{actionError}</p>
                <button
                  type="button"
                  onClick={() => setActionError(null)}
                  className="text-xs text-red-400 hover:text-red-300 whitespace-nowrap"
                >
                  Dismiss
                </button>
              </div>
            )}
            {/* User Info Card */}
            <UserInfoCard
              userInfo={userInfo}
              webAppUrl={WEB_APP_URL}
              onLogout={handleLogout}
            />

            {/* Subscription Section */}
            <SubscriptionInfo
              subscriptionStatus={subscriptionStatus}
              isCreatingCheckout={isCreatingCheckout}
              isCreatingPortal={isCreatingPortal}
              onUpgrade={handleUpgradeClick}
              onManageSubscription={handleManageSubscription}
            />
          </div>
        ) : null}
      </div>
    </div>
  )
}

