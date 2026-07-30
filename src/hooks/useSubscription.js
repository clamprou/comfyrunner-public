/**
 * useSubscription
 *
 * Subscription data and actions. Wraps useAuth and exposes subscription-specific
 * values and helpers.
 */

import { useAuth } from '../contexts/AuthContext.jsx'

export function useSubscription() {
  const { token, subscriptionStatus, fetchSubscriptionStatus } = useAuth()

  const canExecute = subscriptionStatus?.can_execute ?? false
  const plan = subscriptionStatus?.subscription_plan ?? null
  const usage = subscriptionStatus?.usage ?? null

  return {
    token,
    subscriptionStatus,
    fetchSubscriptionStatus,
    canExecute,
    plan,
    usage,
  }
}
