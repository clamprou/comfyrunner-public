import { useState } from 'react'
import { createCheckoutSession, createPortalSession, SubscriptionStatus } from '@/lib/api'
import { isPlanBigger } from '@/utils/planUtils'

interface UseSubscriptionManagementProps {
  subscriptionStatus: SubscriptionStatus | null
  refreshSubscriptionStatus: () => Promise<void>
  setError: (error: string | null) => void
  setSuccessMessage: (message: string) => void
  setShowSuccessModal: (show: boolean) => void
}

export function useSubscriptionManagement({
  subscriptionStatus,
  refreshSubscriptionStatus,
  setError,
  setSuccessMessage,
  setShowSuccessModal,
}: UseSubscriptionManagementProps) {
  const [isCreatingCheckout, setIsCreatingCheckout] = useState(false)
  const [isCreatingPortal, setIsCreatingPortal] = useState(false)
  const [showUpgradeConfirm, setShowUpgradeConfirm] = useState(false)
  const [pendingUpgradePlan, setPendingUpgradePlan] = useState<'basic' | 'plus' | 'pro' | null>(null)

  const handleUpgradeClick = (plan: 'basic' | 'plus' | 'pro') => {
    setPendingUpgradePlan(plan)
    
    // Only show confirmation if user already has a plan (upgrading from existing plan)
    // If user has no plan (trial), skip confirmation and go directly to checkout
    const currentPlan = subscriptionStatus?.subscription_plan
    const hasExistingPlan = currentPlan && currentPlan !== 'trial'
    
    if (hasExistingPlan) {
      // User has a plan, show confirmation modal
      setShowUpgradeConfirm(true)
    } else {
      // User has no plan (trial), skip confirmation and proceed directly
      handleUpgradeConfirm(plan)
    }
  }

  const handleUpgradeConfirm = async (planOverride: 'basic' | 'plus' | 'pro' | null = null) => {
    const planToUse = planOverride || pendingUpgradePlan
    if (!planToUse) return
    
    setShowUpgradeConfirm(false)
    setIsCreatingCheckout(true)
    setError(null)
    try {
      const result = await createCheckoutSession(planToUse)
      
      // Check if subscription was modified (plan change) or new subscription created
      if (result.modified) {
        // Plan change - subscription was modified with proration
        // No checkout needed, show success message
        const planNames = { basic: 'Basic', plus: 'Plus', pro: 'Pro' }
        const planName = planNames[planToUse] || planToUse
        const currentPlan = subscriptionStatus?.subscription_plan
        const planOrder = { basic: 1, plus: 2, pro: 3 }
        const isUpgrade = !currentPlan || (planOrder[planToUse] > (planOrder[currentPlan as keyof typeof planOrder] || 0))
        
        setSuccessMessage(
          `Your subscription has been successfully ${isUpgrade ? 'upgraded' : 'changed'} to ${planName}! ` +
          (isUpgrade
            ? `The prorated amount has been charged to your payment method. `
            : `Your billing has been prorated; you'll see a credit on your next invoice. `) +
          `You now have access to all ${planName} features.`
        )
        setShowSuccessModal(true)
        
        // Refresh subscription status to show updated plan
        await refreshSubscriptionStatus()
        setPendingUpgradePlan(null)
      } else {
        // New subscription - redirect to Stripe checkout
        window.location.href = result.checkout_url
      }
      setIsCreatingCheckout(false)
      setPendingUpgradePlan(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create checkout session')
      setIsCreatingCheckout(false)
      setPendingUpgradePlan(null)
    }
  }

  const handleManageSubscription = async () => {
    setIsCreatingPortal(true)
    setError(null)
    try {
      const webAppUrl = typeof window !== 'undefined' 
        ? window.location.origin 
        : process.env.NEXT_PUBLIC_WEB_APP_URL || 'http://localhost:3000'
      const returnUrl = `${webAppUrl}/profile`
      
      const result = await createPortalSession(returnUrl)
      // Redirect to Stripe Customer Portal where users can manage all subscription actions
      // Stripe will handle: cancellation, undo cancellation, payment method updates, and invoices
      // Reset loading state before redirect (in case redirect fails or is blocked)
      setIsCreatingPortal(false)
      window.location.href = result.portal_url
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to open subscription management portal. You will be redirected to Stripe to manage your subscription.')
      setIsCreatingPortal(false)
    }
  }

  return {
    isCreatingCheckout,
    isCreatingPortal,
    showUpgradeConfirm,
    pendingUpgradePlan,
    setShowUpgradeConfirm,
    setPendingUpgradePlan,
    handleUpgradeClick,
    handleUpgradeConfirm,
    handleManageSubscription,
  }
}
